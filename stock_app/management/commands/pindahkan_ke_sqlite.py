"""
Memindahkan SELURUH data dari PostgreSQL lama ke database SQLite (database utama aplikasi sekarang).

Persiapan (sekali):
  * `.env` masih berisi pengaturan PostgreSQL lama (DB_ENGINE=postgresql, DB_NAME, DB_USER, DB_PASSWORD, DB_HOST, DB_PORT)
  * `pip install "psycopg[binary]"` dan layanan PostgreSQL menyala.

Pemakaian:
    python manage.py pindahkan_ke_sqlite --uji        # simulasi: hanya menghitung baris, tidak menulis
    python manage.py pindahkan_ke_sqlite              # salin (gagal bila tabel SQLite sudah berisi data)
    python manage.py pindahkan_ke_sqlite --kosongkan  # kosongkan dulu tabel SQLite yang akan diisi

Sebelum menulis, file SQLite dicadangkan otomatis ke folder backup database. Semua penyalinan berada
dalam satu transaksi: bila gagal, SQLite tidak berubah. Setelah selesai, hapus/ubah baris DB_ENGINE di .env.
Tidak disalin: tipe konten, izin, sesi login, log admin (dibuat ulang oleh Django).
"""
from django.apps import apps
from django.core.management import call_command
from django.core.management.base import BaseCommand, CommandError
from django.db import connections, transaction

SUMBER, TUJUAN = 'postgres_lama', 'default'
LABEL_DILEWATI = {'contenttypes.contenttype', 'auth.permission', 'sessions.session', 'admin.logentry'}
BATCH = 500


class Command(BaseCommand):
    help = "Pindahkan seluruh data PostgreSQL lama -> SQLite."

    def add_arguments(self, parser):
        parser.add_argument('--uji', action='store_true', help="Simulasi: hitung saja, tanpa menulis.")
        parser.add_argument('--kosongkan', action='store_true', help="Hapus isi tabel SQLite yang akan diisi sebelum menyalin.")

    def handle(self, *args, uji=False, kosongkan=False, **opt):
        from django.conf import settings
        if SUMBER not in connections.settings and getattr(settings, 'POSTGRES_LAMA', None):
            connections.settings[SUMBER] = connections.configure_settings({'default': dict(settings.POSTGRES_LAMA)})['default']
        if SUMBER not in connections.settings:
            raise CommandError("Sumber PostgreSQL tidak terkonfigurasi. Isi DB_ENGINE=postgresql (dan DB_NAME, DB_USER, "
                               "DB_PASSWORD, DB_HOST, DB_PORT) di file .env.")
        try:
            connections[SUMBER].ensure_connection()
        except Exception as e:
            raise CommandError(f"Tidak bisa terhubung ke PostgreSQL: {e}. Pastikan layanannya menyala dan "
                               "paket psycopg terpasang (pip install \"psycopg[binary]\").")

        call_command('migrate', interactive=False, verbosity=0)   # tabel SQLite siap
        semua = [m for m in apps.get_models(include_auto_created=True) if not m._meta.proxy and m._meta.managed]
        dilewati = {m for m in semua if m._meta.label_lower in LABEL_DILEWATI}
        berubah = True
        while berubah:   # model dengan FK wajib ke tabel yang dilewati (mis. izin grup) ikut dilewati
            berubah = False
            for m in semua:
                if m not in dilewati and any(f.is_relation and not f.null and f.related_model in dilewati
                                             for f in m._meta.concrete_fields):
                    dilewati.add(m)
                    berubah = True
        sasaran = [m for m in semua if m not in dilewati]
        self.stdout.write(f"Disalin: {len(sasaran)} tabel.")

        if not uji:
            self._cek_tujuan(sasaran, kosongkan)
            call_command('backup_database', catatan='sebelum-pindah-dari-postgres', stdout=self.stdout)

        simpan = self._matikan_auto_now(sasaran)
        try:
            hasil = self._salin(sasaran, uji, kosongkan)
        finally:
            for f, (a, b) in simpan.items():
                f.auto_now, f.auto_now_add = a, b
        self._tampilkan(hasil, uji)

    def _cek_tujuan(self, sasaran, kosongkan):
        isi = [m._meta.db_table for m in sasaran if m._base_manager.using(TUJUAN).exists()]
        if isi and not kosongkan:
            raise CommandError("Tabel SQLite sudah berisi data: " + ', '.join(isi[:8])
                               + (" ..." if len(isi) > 8 else "") + ". Pakai --kosongkan untuk menimpa (cadangan dibuat otomatis).")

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

    def _salin(self, sasaran, uji, kosongkan):
        hasil = []
        with transaction.atomic(using=TUJUAN):
            if kosongkan and not uji:
                for m in reversed(sasaran):
                    m._base_manager.using(TUJUAN).all()._raw_delete(TUJUAN)
            for m in sasaran:
                n_asal = m._base_manager.using(SUMBER).count()
                n_masuk = 0
                if not uji and n_asal:
                    batch = []
                    for obj in m._base_manager.using(SUMBER).order_by('pk').iterator(chunk_size=BATCH):
                        batch.append(obj)
                        if len(batch) >= BATCH:
                            m._base_manager.using(TUJUAN).bulk_create(batch, batch_size=BATCH)
                            n_masuk += len(batch)
                            batch = []
                    if batch:
                        m._base_manager.using(TUJUAN).bulk_create(batch, batch_size=BATCH)
                        n_masuk += len(batch)
                hasil.append((m._meta.db_table, n_asal, n_masuk))
            if not uji:
                connections[TUJUAN].check_constraints()
        return hasil

    def _tampilkan(self, hasil, uji):
        self.stdout.write(f"\n{'tabel':55} {'Postgres':>9} {'SQLite':>9}")
        beda = 0
        for nama, a, b in hasil:
            if a == 0 and b == 0:
                continue
            tanda = '  <-- TIDAK SAMA' if not uji and a != b else ''
            beda += bool(tanda)
            self.stdout.write(f"{nama:55} {a:>9} {(b if not uji else '-'):>9}{tanda}")
        self.stdout.write(f"Total baris: {sum(a for _, a, _ in hasil)} (tabel kosong tidak ditampilkan).")
        if uji:
            self.stdout.write(self.style.WARNING("Mode uji: tidak ada yang ditulis."))
        elif beda:
            raise CommandError("Jumlah baris tidak sama pada beberapa tabel.")
        else:
            self.stdout.write(self.style.SUCCESS("Selesai. Semua data sudah di SQLite. Hapus baris DB_ENGINE=postgresql di .env "
                                                 "bila PostgreSQL tidak dipakai lagi."))
