import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("stock_app", "0006_laporan_sektoral"),
    ]

    operations = [
        migrations.AddField(
            model_name='profilperusahaan',
            name='jenis_saham',
            field=models.CharField(
                blank=True, choices=[
                    ('SLOW_GROWER', 'Slow Grower (pertumbuhan lambat)'),
                    ('STALWART', 'Stalwart (perusahaan besar & mapan)'),
                    ('FAST_GROWER', 'Fast Grower (pertumbuhan cepat)'),
                    ('CYCLICAL', 'Cyclical (siklikal)'),
                    ('TURNAROUND', 'Turnaround (pemulihan)'),
                    ('ASSET_PLAY', 'Asset Play (aset tersembunyi)'),
                ], db_index=True, default='', max_length=15, verbose_name='Jenis Saham (Peter Lynch)'),
        ),
        migrations.AddField(
            model_name='profilperusahaan',
            name='jenis_saham_alasan',
            field=models.TextField(blank=True, verbose_name='Alasan / Catatan Jenis Saham'),
        ),
        migrations.CreateModel(
            name='KonsentrasiKepemilikan',
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                ("tanggal_data", models.DateField(verbose_name='Data Per Tanggal')),
                ("tanggal_pengumuman", models.DateField(blank=True, null=True, verbose_name='Tanggal Pengumuman')),
                ("nomor_pengumuman", models.CharField(blank=True, max_length=100, verbose_name='Nomor Pengumuman')),
                ("konsentrasi_top10", models.DecimalField(decimal_places=3, max_digits=7, verbose_name='Konsentrasi Kepemilikan Top 10 (%)')),
                ("baru", models.BooleanField(default=False, verbose_name='Baru Masuk Daftar HSC pada Pengumuman Ini')),
                ("tanda", models.CharField(blank=True, max_length=3, verbose_name='Tanda Keterangan (*, **, ***)')),
                ("emiten", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='konsentrasi_kepemilikan', to='stock_app.profilperusahaan')),
            ],
            options={
                'verbose_name': 'Konsentrasi Kepemilikan (HSC)',
                'verbose_name_plural': 'Konsentrasi Kepemilikan (HSC)',
                'ordering': ['-tanggal_data', 'emiten__emiten'],
                'unique_together': {('emiten', 'tanggal_data')},
            },
        ),
    ]
