"""Impor file Ringkasan Saham harian IDX (semua kolom) dari '../file import/file ringkasan saham'.

  python manage.py import_ringkasan_saham                    # semua .xlsx di folder itu (urut nama = urut tanggal)
  python manage.py import_ringkasan_saham --kering           # simulasi, tidak menyimpan
  python manage.py import_ringkasan_saham --file "D:\\unduhan\\Ringkasan Saham-20261113.xlsx"
  python manage.py import_ringkasan_saham --perbarui-harga   # sekaligus mengisi tabel Harga Saham untuk tanggal itu

Tanggal diambil dari nama file (YYYYMMDD); pakai --tanggal bila nama file tidak memuatnya.
Aman diulang: kunci = emiten + tanggal; baris yang isinya sama dilewati. Emiten yang tidak ada di database dilaporkan.
"""
import glob
import os
from datetime import date

from django.core.management.base import BaseCommand, CommandError

from stock_app.management.folder_impor import folder_impor
from stock_app.management.impor_pasar import impor_ringkasan_dari_path


class Command(BaseCommand):
    help = "Impor Ringkasan Saham harian IDX ke tabel Ringkasan Perdagangan."

    def add_arguments(self, parser):
        parser.add_argument('--folder', help="Folder berisi xlsx (default: <induk proyek>/file import/file ringkasan saham).")
        parser.add_argument('--file', help="Satu file xlsx.")
        parser.add_argument('--tanggal', help="Tanggal data YYYY-MM-DD (bila tidak ada di nama file).")
        parser.add_argument('--perbarui-harga', action='store_true',
                            help="Isi/perbarui juga tabel Harga Saham (OHLC+volume) untuk tanggal itu, hanya emiten yang bertransaksi.")
        parser.add_argument('--kering', action='store_true', help="Simulasi: baca & laporkan, tidak menyimpan.")

    def handle(self, *a, **o):
        if o['file']:
            berkas = [o['file']]
        else:
            folder = o['folder'] or folder_impor('file ringkasan saham')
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
                r = impor_ringkasan_dari_path(p, o['kering'], tgl, o['perbarui_harga'])
            except Exception as e:
                gagal += 1
                self.stderr.write(f"{os.path.basename(p)}: GAGAL - {e}")
                continue
            self.stdout.write(
                f"{os.path.basename(p)}: tanggal {r['tanggal']}, {r['jumlah_baris']} baris -> baru {r['baru']}, diperbarui {r['diperbarui']}, "
                f"sama {r['sama']}" + (f", harga diperbarui {r['harga_diperbarui']}" if o['perbarui_harga'] else '')
                + (" [SIMULASI]" if o['kering'] else ''))
            if r['tidak_dikenal']:
                self.stdout.write(f"  Emiten tidak ada di database ({len(r['tidak_dikenal'])}): " + ', '.join(r['tidak_dikenal'][:25])
                                  + (' ...' if len(r['tidak_dikenal']) > 25 else '') + " (jalankan sync_profiles untuk menambahnya)")
            for w in r['peringatan']:
                self.stdout.write(self.style.WARNING(f"  ! {w}"))
        if gagal:
            raise CommandError(f"{gagal} file gagal diimpor.")
