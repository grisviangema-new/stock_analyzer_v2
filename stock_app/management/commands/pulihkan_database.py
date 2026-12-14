"""Pulihkan (impor) database dari file cadangan - dipakai saat memasang aplikasi di komputer baru.

    python manage.py pulihkan_database D:\\cadangan\\stock_analyzer_20261214-120000.sqlite3
    python manage.py pulihkan_database --terbaru            # cadangan terbaru di folder backup database
    python manage.py pulihkan_database data.json           # hasil `dumpdata` (json / json.gz) juga bisa

Database yang sedang dipakai dicadangkan dulu (kecuali masih kosong), lalu diganti dengan isi file,
kemudian `migrate` dijalankan agar struktur tabel sesuai versi aplikasi. Tutup aplikasi (backend) sebelum memulihkan.
"""
import sqlite3
from pathlib import Path

from django.conf import settings
from django.core.management import call_command
from django.core.management.base import BaseCommand, CommandError
from django.db import connections

from .backup_database import salin_sqlite


def _sqlite_valid(path):
    try:
        with open(path, 'rb') as f:
            if f.read(16) != b'SQLite format 3\x00':
                return False
        c = sqlite3.connect(f'file:{path}?mode=ro', uri=True)
        try:
            ok = c.execute('PRAGMA integrity_check').fetchone()[0] == 'ok'
            ada = c.execute("SELECT 1 FROM sqlite_master WHERE name='django_migrations'").fetchone()
            return ok and bool(ada)
        finally:
            c.close()
    except (OSError, sqlite3.Error):
        return False


class Command(BaseCommand):
    help = "Pulihkan database dari file cadangan (.sqlite3 atau dumpdata .json/.json.gz)."

    def add_arguments(self, parser):
        parser.add_argument('file', nargs='?', help="File cadangan.")
        parser.add_argument('--terbaru', action='store_true', help="Pakai cadangan terbaru di folder backup database.")
        parser.add_argument('--ya', action='store_true', help="Jangan minta konfirmasi.")

    def handle(self, *args, file=None, terbaru=False, ya=False, **opt):
        if terbaru and not file:
            daftar = sorted(Path(settings.BACKUP_DIR).glob('*.sqlite3'), key=lambda p: p.stat().st_mtime, reverse=True)
            if not daftar:
                raise CommandError(f"Tidak ada file cadangan di {settings.BACKUP_DIR}.")
            file = str(daftar[0])
        if not file:
            raise CommandError("Sebutkan file cadangan, atau pakai --terbaru.")
        sumber = Path(file).expanduser().resolve()
        if not sumber.is_file():
            raise CommandError(f"File tidak ditemukan: {sumber}")
        db = Path(settings.DATABASES['default']['NAME']).resolve()
        if sumber == db:
            raise CommandError("File cadangan sama dengan database yang sedang dipakai.")

        if not ya:
            jawab = input(f"Database {db} akan DIGANTI dengan isi {sumber.name}. Lanjut? [y/N] ")
            if jawab.strip().lower() not in ('y', 'ya', 'yes'):
                self.stdout.write("Dibatalkan.")
                return

        if db.exists() and db.stat().st_size > 0:
            call_command('backup_database', catatan='sebelum-pulihkan', stdout=self.stdout)
        connections.close_all()

        nama = sumber.name.lower()
        if nama.endswith('.json') or nama.endswith('.json.gz'):
            call_command('migrate', interactive=False, verbosity=0)
            call_command('flush', interactive=False, verbosity=0)
            self.stdout.write("Memuat data JSON (bisa beberapa menit)...")
            call_command('loaddata', str(sumber), verbosity=1, stdout=self.stdout)
        else:
            if not _sqlite_valid(sumber):
                raise CommandError(f"{sumber.name} bukan database SQLite aplikasi ini yang utuh.")
            for akhiran in ('-wal', '-shm'):
                Path(str(db) + akhiran).unlink(missing_ok=True)
            db.unlink(missing_ok=True)
            salin_sqlite(sumber, db)
            self.stdout.write(f"Database disalin dari {sumber}")
        self.stdout.write("Menyesuaikan struktur tabel (migrate)...")
        call_command('migrate', interactive=False, verbosity=1, stdout=self.stdout)
        self.stdout.write(self.style.SUCCESS(f"Database berhasil dipulihkan: {db}"))
