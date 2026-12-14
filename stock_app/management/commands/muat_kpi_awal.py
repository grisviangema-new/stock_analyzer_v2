"""python manage.py muat_kpi_awal  -> mengisi katalog DefinisiKPI per kelompok usaha (aman diulang).

Letakkan folder `management/` ini di dalam app (sejajar dengan models.py)."""
from django.core.management.base import BaseCommand

from ...kpi_seed import muat_kpi_awal


class Command(BaseCommand):
    help = "Muat/perbarui definisi KPI awal untuk semua kelompok usaha."

    def handle(self, *args, **options):
        dibuat, diperbarui = muat_kpi_awal()
        self.stdout.write(self.style.SUCCESS(f"KPI dibuat: {dibuat}, diperbarui: {diperbarui}"))