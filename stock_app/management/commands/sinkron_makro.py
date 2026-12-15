"""Ambil data indikator makro dari API gratis dan simpan MINGGUAN ke database.

Letakkan di: stock_app/management/commands/sinkron_makro.py

Pemakaian (jalankan dari folder yang berisi manage.py):
  python manage.py sinkron_makro --seed --minggu 260    # pertama kali: isi katalog + riwayat ~5 tahun
  python manage.py sinkron_makro                        # rutin mingguan (8 minggu terakhir)
  python manage.py sinkron_makro --indikator UST10Y,USDIDR --minggu 52
  python manage.py sinkron_makro --kering               # uji tanpa menyimpan apa pun

Aturan:
  * Nilai mingguan = pengamatan terakhir dalam minggu itu (Senin-Minggu). Minggu berjalan diperbarui tiap dijalankan.
  * Baris yang Anda isi/ubah manual (sumber MANUAL) tidak ditimpa, kecuali memakai --timpa.
  * Indikator yang belum punya data sama sekali otomatis diambil ~5 tahun ke belakang.
  * Satu indikator gagal tidak menghentikan yang lain; hasilnya tercatat di kolom status indikator.
  * FRED butuh API key gratis: set environment FRED_API_KEY atau FRED_API_KEY di settings.py.
"""
import os
from datetime import timedelta

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone

from ..makro_seed import muat_indikator_makro
from ..makro_sumber import GalatSumber, awal_minggu, ke_mingguan, unduh
from ...models import IndikatorMakro, NilaiMakro

RIWAYAT_AWAL = 260  # minggu (~5 tahun) untuk indikator yang belum punya data sama sekali


class Command(BaseCommand):
    help = "Sinkronkan indikator makro (yield, kurs, komoditas, indeks) dari API gratis ke database, per minggu."

    def add_arguments(self, parser):
        parser.add_argument('--seed', action='store_true', help="Tambahkan katalog indikator bawaan yang belum ada.")
        parser.add_argument('--indikator', default='', help="Kode dipisah koma, mis. UST10Y,USDIDR (default: semua aktif).")
        parser.add_argument('--minggu', type=int, default=8, help="Berapa minggu ke belakang yang diambil (default 8).")
        parser.add_argument('--timpa', action='store_true', help="Timpa juga baris yang diisi manual.")
        parser.add_argument('--kering', action='store_true', help="Uji saja: unduh & hitung, tidak menyimpan.")

    def handle(self, *args, **o):
        if o['minggu'] < 1 or o['minggu'] > 1500:
            raise CommandError("--minggu harus antara 1 dan 1500.")
        if o['seed']:
            dibuat, ada = muat_indikator_makro()
            self.stdout.write(f"Katalog: {dibuat} indikator ditambahkan, {ada} sudah ada.")

        qs = IndikatorMakro.objects.filter(is_aktif=True).exclude(sumber='MANUAL')
        kode = [k.strip().upper() for k in o['indikator'].split(',') if k.strip()]
        if kode:
            qs = qs.filter(kode__in=kode)
        daftar = list(qs)
        if not daftar:
            self.stdout.write(self.style.WARNING(
                "Tidak ada indikator otomatis yang aktif. Jalankan dengan --seed untuk memuat katalog bawaan."))
            return

        api_key = os.environ.get('FRED_API_KEY') or getattr(settings, 'FRED_API_KEY', '') or ''
        hari_ini = timezone.localdate()
        gagal = 0
        for ind in daftar:
            minggu = o['minggu']
            if not NilaiMakro.objects.filter(indikator=ind).exists():
                minggu = max(minggu, RIWAYAT_AWAL)  # indikator baru/kosong: langsung ambil riwayat panjang
            dari = hari_ini - timedelta(weeks=minggu)
            if ind.frekuensi_asli == 'BULANAN':
                dari = min(dari, hari_ini - timedelta(days=450))  # data bulanan jarang: ambil cukup jauh ke belakang
            dari = awal_minggu(dari)
            try:
                mingguan = ke_mingguan(unduh(ind.sumber, ind.kode_sumber, dari, hari_ini, api_key))
                mingguan = {m: v for m, v in mingguan.items() if m >= dari}
                if not mingguan:
                    raise GalatSumber("Sumber tidak mengembalikan data pada rentang ini")
                baru, diubah, dilewati = self._simpan(ind, mingguan, o['timpa'], o['kering'])
                status, pesan = 'OK', f"{len(mingguan)} minggu: {baru} baru, {diubah} diperbarui, {dilewati} dilewati (manual)"
                self.stdout.write(self.style.SUCCESS(f"[OK]    {ind.kode:<14} {pesan}"))
            except GalatSumber as e:
                status, pesan = 'GAGAL', str(e)
            except Exception as e:  # galat tak terduga: catat, lanjut ke indikator berikutnya
                status, pesan = 'GAGAL', f"{type(e).__name__}: {e}"
            if status == 'GAGAL':
                gagal += 1
                self.stdout.write(self.style.ERROR(f"[GAGAL] {ind.kode:<14} {pesan}"))
            if not o['kering']:
                ind.terakhir_sinkron, ind.status_sinkron, ind.pesan_sinkron = timezone.now(), status, pesan[:300]
                ind.save(update_fields=['terakhir_sinkron', 'status_sinkron', 'pesan_sinkron'])

        self.stdout.write(f"\nSelesai: {len(daftar) - gagal} berhasil, {gagal} gagal dari {len(daftar)} indikator."
                          + (" (mode uji: tidak ada yang disimpan)" if o['kering'] else ""))
        if gagal == len(daftar):
            raise CommandError("Semua sinkronisasi gagal. Periksa koneksi internet dan FRED_API_KEY.")

    @transaction.atomic
    def _simpan(self, ind, mingguan, timpa, kering):
        ada = {n.minggu_mulai: n for n in NilaiMakro.objects.filter(indikator=ind, minggu_mulai__in=list(mingguan))}
        baru, ubah, lewat = [], [], 0
        sekarang = timezone.now()
        for minggu, (tgl, nilai) in mingguan.items():
            n = ada.get(minggu)
            if n is None:
                baru.append(NilaiMakro(indikator=ind, minggu_mulai=minggu, tanggal_data=tgl, nilai=nilai, sumber_tipe='AUTO'))
            elif n.sumber_tipe == 'MANUAL' and not timpa:
                lewat += 1
            elif n.nilai != nilai or n.tanggal_data != tgl or n.sumber_tipe != 'AUTO':
                n.tanggal_data, n.nilai, n.sumber_tipe, n.updated_at = tgl, nilai, 'AUTO', sekarang
                ubah.append(n)
        if not kering:
            # bulk_* tidak memanggil save(); minggu_mulai sudah diisi eksplisit di atas.
            NilaiMakro.objects.bulk_create(baru)
            NilaiMakro.objects.bulk_update(ubah, ['tanggal_data', 'nilai', 'sumber_tipe', 'updated_at'])
        return len(baru), len(ubah), lewat
