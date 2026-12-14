"""Pembangkit kelas model + migrasi laporan sektoral dari sektoral_katalog.py.

Dijalankan SEKALI (hasilnya sudah ditempel ke models.py dan migrations/0006_*.py). Disimpan agar bila katalog berubah,
Anda bisa membangkitkan ulang:   python stock_app/management/alat_cek/buat_model_sektoral.py stock_app [model|migrasi|serializer|filter|view|url] > hasil.txt
"""
import sys

sys.path.insert(0, sys.argv[1] if len(sys.argv) > 1 else 'stock_app')
sys.path.insert(0, (sys.argv[1] if len(sys.argv) > 1 else 'stock_app').rstrip('/\\') + '/management')
import sektoral_katalog as K  # noqa: E402

UKURAN = {'angka': (20, 4), 'persen': (9, 2), 'uang': (18, 2)}


def teks_model():
    out = ['''

# ==========================================================================
# 11. LAYER SPESIFIK: SEKTOR NON-KEUANGAN
# --------------------------------------------------------------------------
# Satu tabel per kelompok usaha (pertambangan, perkebunan, properti, retail, dst), OneToOne ke LaporanKeuangan.
# Berisi data operasional yang tidak ada di laba rugi/neraca (volume, harga per ton, gerai, bed, dll).
# Kelas di bawah dibangkitkan dari stock_app/management/sektoral_katalog.py (lihat stock_app/management/alat_cek/buat_model_sektoral.py).
# Kolom 'uang' memakai mata uang & skala laporan induk; rasio turunannya dihitung di sektoral.py.
# ==========================================================================

def _sek(jenis, label, satuan=''):
    digit, desimal = {'angka': (20, 4), 'persen': (9, 2), 'uang': (18, 2)}[jenis]
    return models.DecimalField(max_digits=digit, decimal_places=desimal, null=True, blank=True,
                               verbose_name=label, help_text=satuan)


class LaporanSektoralBase(TimeStampedModel):
    """Perilaku bersama laporan sektoral non-keuangan: hanya untuk emiten dengan kelompok usaha yang sesuai."""
    KELOMPOK = None

    class Meta:
        abstract = True

    @property
    def jumlah_bulan(self):
        return self.laporan_keuangan.jumlah_bulan

    def clean(self):
        if self.laporan_keuangan_id:
            e = self.laporan_keuangan.emiten
            if e.kelompok_usaha != self.KELOMPOK:
                raise ValidationError(
                    f"Tabel ini untuk kelompok usaha {self.KELOMPOK}, sedangkan {e.emiten} berkelompok "
                    f"{e.get_kelompok_usaha_display()}. Ubah kelompok usaha emiten dulu (Data Manual -> Emiten).")

    def __str__(self):
        return f"{self._meta.verbose_name} - {self.laporan_keuangan}"
''']
    for kel, s in K.SEKTOR.items():
        out.append(f"\n\nclass {s['model']}(LaporanSektoralBase):")
        out.append(f"    KELOMPOK = {kel!r}")
        out.append(f"    laporan_keuangan = models.OneToOneField(LaporanKeuangan, on_delete=models.CASCADE, related_name={s['related']!r})")
        for grup, daftar in s['grup']:
            out.append(f"\n    # --- {grup} ---")
            for kunci, label, jenis, satuan in daftar:
                out.append(f"    {kunci} = _sek({jenis!r}, {label!r}, {satuan!r})")
        out.append("    catatan = models.TextField(blank=True)")
        out.append("\n    class Meta:")
        out.append(f"        verbose_name = {s['judul']!r}")
        out.append(f"        verbose_name_plural = {s['judul']!r}")
    return '\n'.join(out) + '\n'


def teks_migrasi():
    ops = []
    for kel, s in K.SEKTOR.items():
        f = ['''                (
                    "id",
                    models.BigAutoField(
                        auto_created=True,
                        primary_key=True,
                        serialize=False,
                        verbose_name="ID",
                    ),
                ),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),''']
        for _g, daftar in s['grup']:
            for kunci, label, jenis, satuan in daftar:
                d, p = UKURAN[jenis]
                ht = f"help_text={satuan!r}, " if satuan else ''
                f.append(f'''                (
                    {kunci!r},
                    models.DecimalField(
                        blank=True,
                        decimal_places={p},
                        {ht}max_digits={d},
                        null=True,
                        verbose_name={label!r},
                    ),
                ),''')
        f.append('                ("catatan", models.TextField(blank=True)),')
        f.append(f'''                (
                    "laporan_keuangan",
                    models.OneToOneField(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name={s['related']!r},
                        to="stock_app.laporankeuangan",
                    ),
                ),''')
        ops.append(f'''        migrations.CreateModel(
            name={s['model']!r},
            fields=[
{chr(10).join(f)}
            ],
            options={{
                "verbose_name": {s['judul']!r},
                "verbose_name_plural": {s['judul']!r},
            }},
        ),''')
    return f'''import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("stock_app", "0005_breakdown_mata_uang_negara_aset"),
    ]

    operations = [
{chr(10).join(ops)}
    ]
'''


def _nama_model():
    return [s['model'] for s in K.SEKTOR.values()]


def _impor(n):
    return 'from .models import (\n' + ''.join(f'    {m},\n' for m in _nama_model()) + ')\n'


def teks_serializer():
    out = ['\n\n# ---------- Layer spesifik: sektor non-keuangan (dibangkitkan dari sektoral_katalog) ----------\n', _impor(0)]
    for s in K.SEKTOR.values():
        out.append(f"\nclass {s['model']}Serializer(LaporanSpesifikSerializer):\n    class Meta:\n        model = {s['model']}\n        fields = '__all__'\n")
    return '\n'.join(out)


def teks_filter():
    out = ['\n\n# ---------- Layer spesifik: sektor non-keuangan (dibangkitkan dari sektoral_katalog) ----------\n', _impor(0)]
    for s in K.SEKTOR.values():
        out.append(f"\nclass {s['model']}Filter(LaporanSpesifikFilter):\n    class Meta:\n        model = {s['model']}\n        fields = []\n")
    return '\n'.join(out)


def teks_view():
    out = ['\n\n# ---------- Laporan sektoral non-keuangan (dibangkitkan dari sektoral_katalog) ----------\n', _impor(0),
           'from .serializers import (\n' + ''.join(f"    {s['model']}Serializer,\n" for s in K.SEKTOR.values()) + ')\n']
    for s in K.SEKTOR.values():
        m = s['model']
        out.append(f"\nclass {m}ViewSet(BaseViewSet):\n    queryset = {m}.objects.select_related('laporan_keuangan__emiten')\n"
                   f"    serializer_class = {m}Serializer\n    filterset_class = f.{m}Filter\n")
    return '\n'.join(out)


def teks_url():
    return '# Laporan sektoral non-keuangan (dibangkitkan dari sektoral_katalog)\n' + ''.join(
        f"router.register('{s['slug']}', v.{s['model']}ViewSet, basename='{s['slug']}')\n" for s in K.SEKTOR.values())


if __name__ == '__main__':
    mode = sys.argv[2] if len(sys.argv) > 2 else 'model'
    fungsi = {'model': teks_model, 'migrasi': teks_migrasi, 'serializer': teks_serializer, 'filter': teks_filter,
              'view': teks_view, 'url': teks_url}
    print(fungsi[mode]())
