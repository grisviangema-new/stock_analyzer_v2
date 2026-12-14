from django.db import migrations


def gabung(apps, schema_editor):
    """Keunggulan kompetitif -> Strengths, Risiko utama -> Threats (ditambahkan, tidak menimpa isi SWOT yang sudah ada)."""
    Profil = apps.get_model('stock_app', 'ProfilPerusahaan')
    for p in Profil.objects.all():
        ubah = []
        for lama, baru in (('keunggulan_kompetitif', 'swot_kekuatan'), ('risiko_bisnis', 'swot_ancaman')):
            teks = (getattr(p, lama) or '').strip()
            if not teks:
                continue
            sekarang = (getattr(p, baru) or '').strip()
            if teks in sekarang:
                continue
            setattr(p, baru, f"{sekarang}\n\n{teks}".strip())
            ubah.append(baru)
        if ubah:
            p.save(update_fields=ubah)


class Migration(migrations.Migration):

    dependencies = [
        ("stock_app", "0010_swot_ke_profil_investment_thesis"),
    ]

    operations = [
        migrations.RunPython(gabung, migrations.RunPython.noop),
        migrations.RemoveField(model_name='profilperusahaan', name='keunggulan_kompetitif'),
        migrations.RemoveField(model_name='profilperusahaan', name='risiko_bisnis'),
    ]
