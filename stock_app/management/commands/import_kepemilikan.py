"""Impor file kepemilikan efek >5% (SID) IDX/KSEI dari '../file import/file data kepemilikan saham'.

  python manage.py import_kepemilikan                  # semua .xlsx di folder itu (urut nama = urut tanggal)
  python manage.py import_kepemilikan --kering         # simulasi: tampilkan perubahan yang AKAN dicatat
  python manage.py import_kepemilikan --file "D:\\unduhan\\peng-2026-11-12-00116-lima-persen.xlsx"

Hanya PERUBAHAN yang dicatat: investor yang jumlah dan persentasenya sama dengan catatan terakhir dilewati; yang baru,
bertambah, berkurang, atau keluar dari daftar >5% dicatat satu baris pada tanggal file. Impor pertama mencatat semua
investor sebagai data awal. Aman diulang (file yang sama tidak mencatat apa pun). Impor harus berurutan tanggal.
"""
import glob
import os
from datetime import date

from django.core.management.base import BaseCommand, CommandError

from stock_app.management.folder_impor import folder_impor
from stock_app.management.impor_pasar import Galat, impor_kepemilikan_dari_path


class Command(BaseCommand):
    help = "Impor kepemilikan saham >5% (SID); hanya perubahan yang dicatat."

    def add_arguments(self, parser):
        parser.add_argument('--folder', help="Folder berisi xlsx (default: <induk proyek>/file import/file data kepemilikan saham).")
        parser.add_argument('--file', help="Satu file xlsx.")
        parser.add_argument('--tanggal', help="Tanggal posisi YYYY-MM-DD (bila tidak terbaca dari file).")
        parser.add_argument('--paksa', action='store_true', help="Izinkan mengimpor file yang lebih lama dari data tersimpan.")
        parser.add_argument('--kering', action='store_true', help="Simulasi: baca & laporkan, tidak menyimpan.")

    def handle(self, *a, **o):
        if o['file']:
            berkas = [o['file']]
        else:
            folder = o['folder'] or folder_impor('file data kepemilikan saham')
            berkas = sorted(p for p in glob.glob(os.path.join(folder, '*.xlsx')) if not os.path.basename(p).startswith('~$'))
            if not berkas:
                self.stdout.write(f"Tidak ada file .xlsx di {folder}.")
                return
        tgl = None
        if o['tanggal']:
            try:
                tgl = date.fromisoformat(o['tanggal'])
            except ValueError:
                raise CommandError("--tanggal harus berformat YYYY-MM-DD.")
        gagal = 0
        for p in berkas:
            try:
                r = impor_kepemilikan_dari_path(p, o['kering'], tgl, o['paksa'])
            except (Galat, ValueError) as e:
                gagal += 1
                self.stderr.write(f"{os.path.basename(p)}: GAGAL - {e}")
                continue
            jenis = ', '.join(f"{k} {v}" for k, v in sorted(r['per_jenis'].items())) or '-'
            self.stdout.write(
                f"{os.path.basename(p)}: posisi {r['tanggal']}, {r['jumlah_investor']} investor -> dicatat {r['dicatat']} ({jenis}), "
                f"tanpa perubahan {r['tanpa_perubahan']}" + (" [SIMULASI]" if o['kering'] else ''))
            for kode, nama, j, a_, b_ in r['contoh']:
                self.stdout.write(f"   {kode:5} {j:6} {nama[:48]:48} {a_ if a_ is not None else '-':>16} -> {b_:>16,}")
            if r['tidak_dikenal']:
                self.stdout.write(f"  Emiten tidak ada di database ({len(r['tidak_dikenal'])}): " + ', '.join(r['tidak_dikenal'][:25])
                                  + (' ...' if len(r['tidak_dikenal']) > 25 else ''))
            for w in r['peringatan']:
                self.stdout.write(self.style.WARNING(f"  ! {w}"))
        if gagal:
            raise CommandError(f"{gagal} file gagal diimpor.")
