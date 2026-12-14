"""Cadangkan database SQLite ke satu file (aman walau aplikasi sedang jalan; memakai API backup SQLite).

    python manage.py backup_database                    # -> <folder backup database>/stock_analyzer_YYYYMMDD-HHMMSS.sqlite3
    python manage.py backup_database --tujuan D:\\cadangan\\saham.sqlite3
    python manage.py backup_database --simpan 10        # sisakan 10 cadangan otomatis terbaru (default 20; 0 = simpan semua)

File cadangan ini yang dibawa ke komputer baru lalu dipulihkan dengan `pulihkan_database` (atau menu instal).
"""
import sqlite3
from datetime import datetime
from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import connections

AWALAN = 'stock_analyzer_'


def salin_sqlite(sumber, tujuan):
    """Salin database SQLite secara konsisten (termasuk isi WAL) ke file baru."""
    tujuan = Path(tujuan)
    tujuan.parent.mkdir(parents=True, exist_ok=True)
    asal = sqlite3.connect(str(sumber))
    try:
        ke = sqlite3.connect(str(tujuan))
        try:
            asal.backup(ke)
        finally:
            ke.close()
    finally:
        asal.close()
    return tujuan


class Command(BaseCommand):
    help = "Cadangkan database SQLite ke folder backup database."

    def add_arguments(self, parser):
        parser.add_argument('--tujuan', help="Path file cadangan (default: folder BACKUP_DIR, nama bertanggal).")
        parser.add_argument('--catatan', default='', help="Akhiran nama file, mis. sebelum-impor.")
        parser.add_argument('--simpan', type=int, default=20, help="Jumlah cadangan otomatis yang disimpan (0 = semua).")

    def handle(self, *args, tujuan=None, catatan='', simpan=20, **opt):
        sumber = Path(settings.DATABASES['default']['NAME'])
        if not sumber.exists():
            self.stdout.write("Database belum ada; tidak ada yang dicadangkan.")
            return
        connections['default'].close()
        otomatis = not tujuan
        if otomatis:
            nama = AWALAN + datetime.now().strftime('%Y%m%d-%H%M%S') + (f'-{catatan}' if catatan else '') + '.sqlite3'
            tujuan = Path(settings.BACKUP_DIR) / nama
        try:
            hasil = salin_sqlite(sumber, tujuan)
        except sqlite3.Error as e:
            raise CommandError(f"Gagal mencadangkan: {e}")
        self.stdout.write(self.style.SUCCESS(f"Cadangan database: {hasil} ({hasil.stat().st_size / 1e6:.1f} MB)"))
        if simpan and otomatis:
            lama = sorted(Path(settings.BACKUP_DIR).glob(AWALAN + '*.sqlite3'), key=lambda p: p.stat().st_mtime, reverse=True)
            for p in lama[simpan:]:
                p.unlink(missing_ok=True)
