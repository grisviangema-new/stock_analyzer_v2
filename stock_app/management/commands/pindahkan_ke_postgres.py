"""
Memindahkan data dari SQLite lama (db.sqlite3) ke PostgreSQL, KECUALI data laporan keuangan.

Persiapan (sekali): PostgreSQL terpasang, database kosong dibuat, `.env` berisi DB_ENGINE=postgresql,
`pip install "psycopg[binary]"`, lalu `python manage.py migrate` (membuat semua tabel di PostgreSQL).

Pemakaian:
    python manage.py pindahkan_ke_postgres --uji       # simulasi: hanya menghitung, tidak menulis
    python manage.py pindahkan_ke_postgres             # pindahkan (satu transaksi: gagal = tidak ada yang berubah)
    python manage.py pindahkan_ke_postgres --kosongkan # hapus dulu isi tabel tujuan yang akan diisi

Tidak dipindahkan (tabelnya tetap dibuat tetapi kosong; impor ulang dari file seperti biasa):
  LaporanKeuangan, LaporanLabaRugi, Neraca, LaporanArusKas, LaporanKeuanganBreakdown, RingkasanKeuangan,
  seluruh laporan spesifik (perbankan, asuransi, ...) dan laporan sektoral, serta tabel yang menggantung
  pada laporan (Valuasi, ProyeksiLabaRugi, relasi laporan_terdampak pada Kejadian).
  Kolom `laporan_keuangan` pada NilaiKPI dikosongkan (opsional, bukan data wajib).
Tidak dipindahkan juga: sesi login, log admin, tipe konten, dan izin (dibuat ulang oleh Django).
"""
from django.apps import apps
from django.core.management.base import BaseCommand, CommandError
from django.core.management.color import no_style
from django.db import connections, transaction, models

SUMBER, TUJUAN = 'sqlite_lama', 'default'

# Model laporan keuangan (nama kelas). Turunan LaporanSpesifikBase/LaporanSektoralBase ikut dikecualikan otomatis.
NAMA_LAPORAN = {
    'LaporanKeuangan', 'LaporanLabaRugi', 'Neraca', 'LaporanArusKas',
    'LaporanKeuanganBreakdown', 'RingkasanKeuangan',
}
# Dibuat ulang oleh Django / tidak perlu dipindahkan.
LABEL_DILEWATI = {
    'contenttypes.contenttype', 'auth.permission', 'sessions.session', 'admin.logentry',
}
BATCH = 1000


def _model_laporan(m, basis_laporan):
    if m.__name__ in NAMA_LAPORAN:
        return True
    return any(b is not m and issubclass(m, b) for b in basis_laporan)


class Command(BaseCommand):
    help = "Pindahkan data SQLite -> PostgreSQL kecuali data laporan keuangan."

    def add_arguments(self, parser):
        parser.add_argument('--uji', action='store_true', help="Simulasi: hitung saja, tanpa menulis.")
        parser.add_argument('--kosongkan', action='store_true', help="Hapus isi tabel tujuan yang akan diisi sebelum menyalin.")

    # ------------------------------------------------------------------
    def handle(self, *args, uji=False, kosongkan=False, **opt):
        if 'postgresql' not in connections[TUJUAN].settings_dict['ENGINE']:
            raise CommandError("DB 'default' belum PostgreSQL. Isi DB_ENGINE=postgresql di file .env dulu.")
        if SUMBER not in connections.databases:
            raise CommandError("Sumber 'sqlite_lama' tidak terkonfigurasi (cek settings.py).")

        from stock_app import models as m_app
        basis = [b for b in (getattr(m_app, 'LaporanSpesifikBase', None), getattr(m_app, 'LaporanSektoralBase', None)) if b]

        semua = [m for m in apps.get_models(include_auto_created=True) if not m._meta.proxy]
        dikecualikan = {m for m in semua if _model_laporan(m, basis)}
        dilewati = {m for m in semua if m._meta.label_lower in LABEL_DILEWATI}
        # Model yang punya FK wajib (tidak null) ke model laporan ikut tidak dipindahkan.
        berubah = True
        while berubah:
            berubah = False
            for m in semua:
                if m in dikecualikan or m in dilewati:
                    continue
                for f in m._meta.concrete_fields:
                    if not f.is_relation or f.null:
                        continue
                    if f.related_model in dikecualikan:
                        dikecualikan.add(m)
                        berubah = True
                        break
                    if f.related_model in dilewati:   # mis. izin grup: ID izin dibuat ulang, jadi tidak bisa disalin
                        dilewati.add(m)
                        berubah = True
                        break
        dikosongkan_fk = {}   # model -> [nama field FK nullable ke laporan yang diisi None]
        for m in semua:
            if m in dikecualikan or m in dilewati:
                continue
            fk = [f.name for f in m._meta.concrete_fields if f.is_relation and f.related_model in dikecualikan]
            if fk:
                dikosongkan_fk[m] = fk
        sasaran = [m for m in semua if m not in dikecualikan and m not in dilewati]

        self.stdout.write(f"Dipindahkan: {len(sasaran)} tabel. Dikecualikan (laporan keuangan & turunannya): {len(dikecualikan)} tabel.")
        for m in sorted(dikecualikan, key=lambda x: x._meta.db_table):
            self.stdout.write(f"  - lewati {m._meta.db_table}")
        for m, fk in dikosongkan_fk.items():
            self.stdout.write(f"  * {m._meta.db_table}: kolom {', '.join(fk)} dikosongkan (None)")

        if not uji:
            self._cek_tujuan(sasaran, kosongkan)

        flag_auto = self._matikan_auto_now(sasaran)
        try:
            laporan = self._salin(sasaran, dikosongkan_fk, uji, kosongkan)
        finally:
            for f, (a, b) in flag_auto.items():
                f.auto_now, f.auto_now_add = a, b

        self._tampilkan(laporan, uji)

    # ------------------------------------------------------------------
    def _cek_tujuan(self, sasaran, kosongkan):
        tidak_kosong = []
        for m in sasaran:
            try:
                ada = m._base_manager.using(TUJUAN).exists()
            except Exception as e:
                raise CommandError(f"Tabel {m._meta.db_table} belum ada di PostgreSQL ({e}). Jalankan `python manage.py migrate` dulu.")
            if ada:
                tidak_kosong.append(m._meta.db_table)
        if tidak_kosong and not kosongkan:
            raise CommandError("Tabel tujuan sudah berisi data: " + ', '.join(tidak_kosong[:8])
                               + ". Pakai --kosongkan bila ingin menimpa.")

    @staticmethod
    def _matikan_auto_now(sasaran):
        """auto_now/auto_now_add menimpa created_at/updated_at saat bulk_create; matikan sementara agar nilai asli terbawa."""
        simpan = {}
        for m in sasaran:
            for f in m._meta.concrete_fields:
                if getattr(f, 'auto_now', False) or getattr(f, 'auto_now_add', False):
                    simpan[f] = (f.auto_now, f.auto_now_add)
                    f.auto_now = f.auto_now_add = False
        return simpan

    @staticmethod
    def _bersih(nilai):
        # PostgreSQL menolak karakter NUL di teks; SQLite membolehkannya.
        return nilai.replace('\x00', '') if isinstance(nilai, str) and '\x00' in nilai else nilai

    def _salin(self, sasaran, dikosongkan_fk, uji, kosongkan):
        hasil = []
        tujuan = connections[TUJUAN]
        konteks = transaction.atomic(using=TUJUAN)
        with konteks:
            if kosongkan and not uji:
                for m in reversed(sasaran):
                    m._base_manager.using(TUJUAN).all()._raw_delete(TUJUAN)
            for m in sasaran:
                nama = m._meta.db_table
                try:
                    n_asal = m._base_manager.using(SUMBER).count()
                except Exception as e:
                    raise CommandError(f"Gagal membaca {nama} dari SQLite: {e}")
                n_masuk = 0
                if not uji and n_asal:
                    kosong = dikosongkan_fk.get(m, [])
                    batch = []
                    for obj in m._base_manager.using(SUMBER).order_by('pk').iterator(chunk_size=BATCH):
                        for f in m._meta.concrete_fields:
                            if f.attname in [k + '_id' for k in kosong] or f.name in kosong:
                                setattr(obj, f.attname, None)
                            else:
                                v = getattr(obj, f.attname)
                                b = self._bersih(v)
                                if b is not v:
                                    setattr(obj, f.attname, b)
                        batch.append(obj)
                        if len(batch) >= BATCH:
                            n_masuk += self._tulis(m, batch)
                            batch = []
                    if batch:
                        n_masuk += self._tulis(m, batch)
                hasil.append((nama, n_asal, n_masuk))
            if not uji:
                self._reset_urutan(sasaran, tujuan)
                tujuan.check_constraints()
        return hasil

    def _tulis(self, model, batch):
        try:
            with transaction.atomic(using=TUJUAN):
                model._base_manager.using(TUJUAN).bulk_create(batch)
            return len(batch)
        except Exception as e_batch:
            for obj in batch:   # cari baris penyebab
                try:
                    with transaction.atomic(using=TUJUAN):
                        model._base_manager.using(TUJUAN).bulk_create([obj])
                except Exception as e:
                    raise CommandError(
                        f"Gagal menyalin {model._meta.db_table} (pk={obj.pk}): {e}. "
                        "Tidak ada data yang berubah (transaksi dibatalkan). Perbaiki baris itu di SQLite lalu ulangi.")
            raise CommandError(f"Gagal menyalin {model._meta.db_table}: {e_batch}")

    def _reset_urutan(self, sasaran, tujuan):
        sql = tujuan.ops.sequence_reset_sql(no_style(), sasaran)
        with tujuan.cursor() as c:
            for s in sql:
                c.execute(s)

    def _tampilkan(self, laporan, uji):
        self.stdout.write("")
        self.stdout.write(f"{'tabel':55} {'SQLite':>9} {'Postgres':>9}")
        gagal = 0
        for nama, a, b in laporan:
            if a == 0 and b == 0:
                continue
            tanda = ''
            if not uji and a != b:
                tanda = '  <-- TIDAK SAMA'
                gagal += 1
            self.stdout.write(f"{nama:55} {a:>9} {(b if not uji else '-'):>9}{tanda}")
        self.stdout.write(f"Total baris: {sum(a for _, a, _ in laporan)} (tabel kosong tidak ditampilkan).")
        if uji:
            self.stdout.write(self.style.WARNING("Mode uji: tidak ada yang ditulis."))
        elif gagal:
            raise CommandError("Jumlah baris tidak sama pada beberapa tabel.")
        else:
            self.stdout.write(self.style.SUCCESS("Selesai. Jumlah baris sama di semua tabel; urutan ID sudah disetel."))
            self.stdout.write("Selanjutnya impor ulang laporan keuangan (mulai.ps1 melakukannya otomatis dari 'file import').")
