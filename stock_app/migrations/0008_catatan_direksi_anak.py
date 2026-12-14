from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("stock_app", "0007_jenis_saham_hsc"),
    ]

    operations = [
        migrations.AddField(
            model_name='boardmember',
            name='catatan_analisis',
            field=models.TextField(blank=True, default='', verbose_name='Catatan & Analisis Anda'),
        ),
        migrations.AddField(
            model_name='anakperusahaan',
            name='catatan_analisis',
            field=models.TextField(blank=True, default='', verbose_name='Catatan & Analisis Anda'),
        ),
    ]
