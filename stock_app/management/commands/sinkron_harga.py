"""Ambil harga pasar saham (Yahoo Finance) dan simpan MINGGUAN untuk tahun berjalan, AKHIR TAHUN untuk tahun-tahun lalu.

Letakkan di: stock_app/management/commands/sinkron_harga.py

Pemakaian (dari folder yang berisi manage.py):
  python manage.py sinkron_harga                         # semua emiten aktif; yang belum punya harga diisi 5 tahun ke belakang
  python manage.py sinkron_harga --emiten BBCA,BMRI      # hanya beberapa emiten
  python manage.py sinkron_harga --riwayat-tahun 10      # riwayat akhir-tahun lebih panjang untuk emiten baru
  python manage.py sinkron_harga --jika-usang-hari 3     # lewati emiten yang harganya sudah diperbarui < 3 hari lalu
  python manage.py sinkron_harga --pangkas-saja          # tanpa internet: hanya merapikan harga lama yang sudah ada
  python manage.py sinkron_harga --kering                # uji saja, tidak menyimpan/menghapus apa pun

Catatan: harga harian lama di database (mis. input manual) pada tahun-tahun sebelumnya ikut dipangkas menjadi
satu baris per tahun (penutupan terakhir). Cadangkan db.sqlite3 dulu bila ragu.
"""
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import date, timedelta

from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone

from ...harga_sumber import (
    GalatSumber, ambil_harga_yahoo, jendela_minggu, pilih_penghapusan_tahun_lalu, ringkas_harga, tentukan_rentang,
)
from ...models import HargaSaham, ProfilPerusahaan


def _unduh(kode, dari, sampai):
    """Dijalankan di thread: unduh dengan 1x ulang bila gagal sementara. Mengembalikan (kode, baris, galat)."""
    for percobaan in (1, 2):
        try:
            return kode, ambil_harga_yahoo(kode, dari, sampai), None
        except GalatSumber as e:
            pesan = str(e)
            if percobaan == 1 and ('429' in pesan or 'HTTP 5' in pesan or 'Tidak bisa terhubung' in pesan):
                time.sleep(2.5)
                continue
            return kode, None, pesan
        except Exception as e:  # tak terduga
            return kode, None, f"{type(e).__name__}: {e}"
    return kode, None, "gagal"


class Command(BaseCommand):
    help = "Sinkron harga saham: mingguan (tahun berjalan) dan penutupan akhir tahun (tahun-tahun lalu)."

    def add_arguments(self, parser):
        parser.add_argument('--emiten', default='', help="Kode dipisah koma, mis. BBCA,BMRI (default: semua emiten aktif).")
        parser.add_argument('--semua', action='store_true', help="Sertakan emiten yang ditandai tidak aktif.")
        parser.add_argument('--riwayat-tahun', type=int, default=5, help="Untuk emiten tanpa data: berapa tahun ke belakang (default 5).")
        parser.add_argument('--jika-usang-hari', type=int, default=0, help="Lewati emiten yang baris terbarunya < N hari lalu (default 0 = selalu).")
        parser.add_argument('--pangkas-saja', action='store_true', help="Tanpa unduh: hanya pangkas harga tahun lalu menjadi satu baris per tahun.")
        parser.add_argument('--tanpa-pangkas', action='store_true', help="Jangan pangkas harga tahun-tahun lalu.")
        parser.add_argument('--kering', action='store_true', help="Uji saja: tidak menyimpan/menghapus.")
        parser.add_argument('--pekerja', type=int, default=4, help="Jumlah unduhan paralel (default 4).")

    def handle(self, *args, **o):
        if not 1 <= o['riwayat_tahun'] <= 30:
            raise CommandError("--riwayat-tahun harus antara 1 dan 30.")
        if not 1 <= o['pekerja'] <= 8:
            raise CommandError("--pekerja harus antara 1 dan 8.")
        hari_ini = timezone.localdate()
        tahun_ini = hari_ini.year

        qs = ProfilPerusahaan.objects.all()
        if not o['semua']:
            qs = qs.filter(is_aktif=True)
        kode = [k.strip().upper() for k in o['emiten'].split(',') if k.strip()]
        if kode:
            qs = qs.filter(emiten__in=kode)
        emiten = list(qs.order_by('emiten'))
        if not emiten:
            self.stdout.write(self.style.WARNING("Tidak ada emiten. Isi dulu Profil emiten di Data Manual."))
            return

        if o['pangkas_saja']:
            dihapus = sum(self._pangkas(e, tahun_ini, o['kering']) for e in emiten)
            self.stdout.write(self.style.SUCCESS(f"Selesai: {dihapus} baris harga lama {'akan dihapus' if o['kering'] else 'dihapus'}."))
            return

        # tentukan rentang unduh tiap emiten
        terbaru = {}
        for e in emiten:
            r = HargaSaham.objects.filter(emiten=e).order_by('-tanggal').values_list('tanggal', flat=True).first()
            terbaru[e.id] = r
        tugas, dilewati = [], 0
        for e in emiten:
            t = terbaru[e.id]
            if t is not None and o['jika_usang_hari'] and (hari_ini - t).days < o['jika_usang_hari']:
                dilewati += 1
                continue
            dari = tentukan_rentang(hari_ini, t is not None)
            if dari is None:
                dari = date(tahun_ini - o['riwayat_tahun'], 1, 1)
            tugas.append((e, dari))
        if not tugas:
            self.stdout.write(f"Semua {len(emiten)} emiten sudah baru (dilewati {dilewati}).")
            return
        self.stdout.write(f"Mengunduh harga {len(tugas)} emiten (dilewati {dilewati} yang sudah baru)…")

        baru = diubah = hapus_dobel = hapus_lama = gagal = 0
        galat_contoh = []
        peta = {e.emiten: e for e, _ in tugas}
        with ThreadPoolExecutor(max_workers=o['pekerja']) as pool:
            hasil = pool.map(lambda x: _unduh(x[0].emiten, x[1], hari_ini), tugas)
            for i, (kd, baris, galat) in enumerate(hasil, 1):
                e = peta[kd]
                if galat:
                    gagal += 1
                    if len(galat_contoh) < 15:
                        galat_contoh.append(f"{kd}: {galat}")
                    continue
                try:
                    b, u, d = self._simpan(e, ringkas_harga(baris, tahun_ini), o['kering'])
                    baru, diubah, hapus_dobel = baru + b, diubah + u, hapus_dobel + d
                    if not o['tanpa_pangkas']:
                        hapus_lama += self._pangkas(e, tahun_ini, o['kering'])
                except Exception as ex:
                    gagal += 1
                    if len(galat_contoh) < 15:
                        galat_contoh.append(f"{kd}: {type(ex).__name__}: {ex}")
                if i % 50 == 0:
                    self.stdout.write(f"  …{i}/{len(tugas)}")

        for g in galat_contoh:
            self.stdout.write(self.style.ERROR(f"[GAGAL] {g}"))
        if gagal > len(galat_contoh):
            self.stdout.write(f"        …dan {gagal - len(galat_contoh)} lainnya.")
        self.stdout.write(self.style.SUCCESS(
            f"\nSelesai: {len(tugas) - gagal} emiten berhasil, {gagal} gagal. Baris: {baru} baru, {diubah} diperbarui, "
            f"{hapus_dobel} duplikat mingguan dihapus, {hapus_lama} harga lama dipangkas."
            + (" (mode uji: tidak ada yang disimpan)" if o['kering'] else "")))
        if gagal == len(tugas):
            raise CommandError("Semua unduhan gagal. Periksa koneksi internet (Yahoo Finance tidak resmi dan bisa memblokir sementara).")

    @transaction.atomic
    def _simpan(self, emiten, baris, kering):
        baru = diubah = dobel = 0
        for b in baris:
            nilai = {k: b[k] for k in ('open', 'high', 'low', 'close', 'volume')}
            if b['jenis'] == 'MINGGUAN':
                awal, akhir = jendela_minggu(b['tanggal'])
                qs = HargaSaham.objects.filter(emiten=emiten, tanggal__gte=awal, tanggal__lte=akhir).exclude(tanggal=b['tanggal'])
                dobel += qs.count()
                if not kering:
                    qs.delete()
            ada = HargaSaham.objects.filter(emiten=emiten, tanggal=b['tanggal']).first()
            if ada is None:
                baru += 1
                if not kering:
                    HargaSaham.objects.create(emiten=emiten, tanggal=b['tanggal'], **nilai)
            elif any(getattr(ada, k) != v for k, v in nilai.items()):
                diubah += 1
                if not kering:
                    for k, v in nilai.items():
                        setattr(ada, k, v)
                    ada.save()
        return baru, diubah, dobel

    @transaction.atomic
    def _pangkas(self, emiten, tahun_ini, kering):
        ada = list(HargaSaham.objects.filter(emiten=emiten, tanggal__lt=date(tahun_ini, 1, 1)).values_list('id', 'tanggal'))
        hapus = pilih_penghapusan_tahun_lalu(ada, tahun_ini)
        if hapus and not kering:
            for i in range(0, len(hapus), 500):  # batas parameter SQLite
                HargaSaham.objects.filter(id__in=hapus[i:i + 500]).delete()
        return len(hapus)
