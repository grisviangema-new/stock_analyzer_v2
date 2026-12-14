"""Impor catatan segmen dari file laporan keuangan IDX (xlsx) ke tabel Breakdown.

  python manage.py import_segmen_idx              # semua file di folder "../file import/file lk excel"
  python manage.py import_segmen_idx --kering     # simulasi: tampilkan hasil baca, tidak menyimpan
  python manage.py import_segmen_idx --folder "D:\\data\\laporan"

Laporan periode yang bersangkutan harus sudah ada (jalankan import_laporan_idx dulu; perintah itu juga memanggil
pembaca segmen ini otomatis untuk file yang diimpornya).

Yang dibaca dari catatan atas laporan keuangan (bila emiten mengungkapkannya): pendapatan per tipe produk/jasa,
domestik vs ekspor, pelanggan > 10%, utang bank per mata uang, serta piutang & utang usaha per mata uang
(dipakai sebagai PROKSI komposisi mata uang pendapatan & biaya). Baris yang Anda isi/ubah manual TIDAK ditimpa:
hanya baris berkatalog "Impor IDX" yang diperbarui.
"""
import os
from decimal import Decimal

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from stock_app.management import idx_laporan as I
from stock_app.management.folder_impor import folder_impor
from stock_app.management import idx_segmen as S
from stock_app.models import LaporanKeuangan, LaporanKeuanganBreakdown


def simpan_segmen(lap, rows):
    """Simpan `rows` (hasil idx_segmen.baca_segmen) untuk satu LaporanKeuangan. Mengembalikan (dibuat, dilewati_manual)."""
    dibuat = dilewati = 0
    with transaction.atomic():
        LaporanKeuanganBreakdown.objects.filter(laporan_keuangan=lap, notes__startswith=S.MARK).delete()
        for r in rows:
            kunci = dict(laporan_keuangan=lap, item_yg_dibreakdown=r['item'], kategori=r['kategori'], nama_item=r['nama'])
            if LaporanKeuanganBreakdown.objects.filter(**kunci).exists():
                dilewati += 1          # baris manual dengan kunci sama: jangan ditimpa
                continue
            LaporanKeuanganBreakdown.objects.create(
                **kunci, nominal=Decimal(str(round(r['nominal'], 2))), kode_mata_uang=r['kode_mu'] if r['kode_mu'] and len(r['kode_mu']) == 3 else None,   # kolom varchar(3); 'LAINNYA' dll = kosong
                negara=(r['negara'] or None) and r['negara'][:100], notes=r['notes'])
            dibuat += 1
    return dibuat, dilewati


class Command(BaseCommand):
    help = "Impor catatan segmen (produk, domestik/ekspor, pelanggan, mata uang) dari file IDX ke Breakdown."

    def add_arguments(self, parser):
        parser.add_argument('--folder', help="Folder berisi file (default: <induk proyek>/file import/file lk excel).")
        parser.add_argument('--kering', action='store_true', help="Simulasi: baca & laporkan, tidak menyimpan.")

    def handle(self, *a, **o):
        folder = o['folder'] or folder_impor('file lk excel', alias=('file laporan keuangan',))
        if not os.path.isdir(folder):
            raise CommandError(f"Folder tidak ditemukan: {folder}")
        berkas = sorted(f for f in os.listdir(folder) if not f.startswith(('~$', '.')) and f.lower().endswith(('.xlsx', '.xlsm')))
        total = 0
        for nama in berkas:
            p = os.path.join(folder, nama)
            try:
                h = I.baca_file(p)
                rows = S.baca_segmen(p)
            except I.FileTidakDikenal as e:
                self.stdout.write(self.style.WARNING(f"[lewati] {nama}: {e}"))
                continue
            except Exception as e:
                self.stdout.write(self.style.ERROR(f"[gagal] {nama}: {type(e).__name__}: {e}"))
                continue
            label = f"{h['kode']} {h['tahun']} {h['periode']}"
            if not rows:
                self.stdout.write(f"[kosong] {nama}: {label} tidak mengungkapkan catatan segmen yang dikenali.")
                continue
            if o['kering']:
                self.stdout.write(self.style.SUCCESS(f"[simulasi] {nama}: {label}: {len(rows)} baris"))
                for r in rows:
                    self.stdout.write(f"    {r['item']:<10} {r['kategori']:<10} {r['nama'][:42]:<42} {r['nominal']:>20,.0f}")
                continue
            lap = LaporanKeuangan.objects.filter(emiten__emiten=h['kode'], tahun=h['tahun'], periode=h['periode']).first()
            if lap is None:
                self.stdout.write(self.style.WARNING(f"[lewati] {nama}: laporan {label} belum ada; jalankan import_laporan_idx dulu."))
                continue
            dibuat, dilewati = simpan_segmen(lap, rows)
            total += dibuat
            self.stdout.write(self.style.SUCCESS(
                f"[ok] {nama}: {label}: {dibuat} baris Breakdown" + (f", {dilewati} dilewati (sudah ada manual)" if dilewati else "")))
        self.stdout.write(f"Selesai: {total} baris Breakdown disimpan." if not o['kering'] else "Selesai (SIMULASI).")
