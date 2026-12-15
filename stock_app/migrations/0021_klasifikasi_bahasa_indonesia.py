"""Data: industri & sub-industri klasifikasi juga ke bahasa Indonesia, DELISTING -> "Keluar Bursa (Delisting)".

Lanjutan 0020 (yang hanya merapikan sektor & sub-sektor). Berjalan otomatis lewat `migrate` di mulai.bat/ps1.
"""
from django.db import migrations


def maju(apps, schema_editor):
    from stock_app.management.klasifikasi_rapi import rapikan
    m = lambda nama: apps.get_model('stock_app', nama)  # noqa: E731
    rapikan(m('KlasifikasiIndustri'), m('ProfilPerusahaan'), m('PeristiwaMakro'), m('AnalisisSektor'))


class Migration(migrations.Migration):
    dependencies = [
        ("stock_app", "0020_rapikan_nama_sektor"),
    ]
    operations = [
        migrations.RunPython(maju, migrations.RunPython.noop),
    ]
