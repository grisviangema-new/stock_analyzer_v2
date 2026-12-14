from django.db import migrations, models

BIDANG = [('kekuatan', 'swot_kekuatan'), ('kelemahan', 'swot_kelemahan'), ('peluang', 'swot_peluang'), ('ancaman', 'swot_ancaman')]


def salin_swot(apps, schema_editor):
    """Salin SWOT dari analisis kualitatif terbaru tiap emiten ke profil (hanya bila profil masih kosong)."""
    Analisis = apps.get_model('stock_app', 'AnalisisKualitatif')
    Profil = apps.get_model('stock_app', 'ProfilPerusahaan')
    sudah = set()
    for a in Analisis.objects.order_by('-tanggal_analisis', '-id'):
        if a.emiten_id in sudah:
            continue
        sudah.add(a.emiten_id)
        p = Profil.objects.get(pk=a.emiten_id)
        ubah = []
        for lama, baru in BIDANG:
            if not getattr(p, baru) and getattr(a, lama):
                setattr(p, baru, getattr(a, lama))
                ubah.append(baru)
        if ubah:
            p.save(update_fields=ubah)


class Migration(migrations.Migration):

    dependencies = [
        ("stock_app", "0009_ringkasan_bisnis"),
    ]

    operations = [
        migrations.AddField(model_name='profilperusahaan', name='swot_kekuatan',
                            field=models.TextField(blank=True, default='', verbose_name='Strengths (Internal)')),
        migrations.AddField(model_name='profilperusahaan', name='swot_kelemahan',
                            field=models.TextField(blank=True, default='', verbose_name='Weaknesses (Internal)')),
        migrations.AddField(model_name='profilperusahaan', name='swot_peluang',
                            field=models.TextField(blank=True, default='', verbose_name='Opportunities (Eksternal)')),
        migrations.AddField(model_name='profilperusahaan', name='swot_ancaman',
                            field=models.TextField(blank=True, default='', verbose_name='Threats (Eksternal)')),
        migrations.RunPython(salin_swot, migrations.RunPython.noop),
        migrations.RemoveField(model_name='analisiskualitatif', name='kekuatan'),
        migrations.RemoveField(model_name='analisiskualitatif', name='kelemahan'),
        migrations.RemoveField(model_name='analisiskualitatif', name='peluang'),
        migrations.RemoveField(model_name='analisiskualitatif', name='ancaman'),
        migrations.AlterModelOptions(name='analisiskualitatif', options={
            'ordering': ['-tanggal_analisis', '-id'], 'verbose_name': 'Investment Thesis', 'verbose_name_plural': 'Investment Thesis'}),
        migrations.AlterModelOptions(name='lampirananalisiskualitatif', options={
            'verbose_name': 'Lampiran Investment Thesis', 'verbose_name_plural': 'Lampiran Investment Thesis'}),
    ]
