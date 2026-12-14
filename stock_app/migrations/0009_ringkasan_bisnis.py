from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("stock_app", "0008_catatan_direksi_anak"),
    ]

    operations = [
        migrations.AddField(
            model_name='profilperusahaan',
            name='ringkasan_bisnis',
            field=models.TextField(blank=True, default='', verbose_name='Ringkasan Bisnis (catatan Anda)'),
        ),
        migrations.AddField(
            model_name='profilperusahaan',
            name='keunggulan_kompetitif',
            field=models.TextField(blank=True, default='', verbose_name='Keunggulan Kompetitif (Moat)'),
        ),
        migrations.AddField(
            model_name='profilperusahaan',
            name='risiko_bisnis',
            field=models.TextField(blank=True, default='', verbose_name='Risiko Utama Bisnis'),
        ),
    ]
