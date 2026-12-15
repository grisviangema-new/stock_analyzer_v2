"""Data: seragamkan nama sektor & sub-sektor klasifikasi ke IDX-IC berbahasa Indonesia (lihat klasifikasi_rapi).

Berjalan otomatis lewat `migrate` (mulai.bat/ps1), sehingga pilihan sektor tidak lagi memuat kode "IDXBASIC" atau
nama Inggris seperti "Textiles". Aman diulang lewat `python manage.py rapikan_klasifikasi`.
"""
from django.db import migrations


def maju(apps, schema_editor):
    from stock_app.management.klasifikasi_rapi import rapikan
    m = lambda nama: apps.get_model('stock_app', nama)  # noqa: E731
    rapikan(m('KlasifikasiIndustri'), m('ProfilPerusahaan'), m('PeristiwaMakro'), m('AnalisisSektor'))


class Migration(migrations.Migration):
    dependencies = [
        ("stock_app", "0019_hapus_rencana_investasi"),
    ]
    operations = [
        migrations.RunPython(maju, migrations.RunPython.noop),
    ]
