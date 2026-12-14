import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("stock_app", "0004_indikatormakro_nilaimakro"),
    ]

    operations = [
        migrations.AddField(
            model_name="laporankeuanganbreakdown",
            name="kode_mata_uang",
            field=models.CharField(
                blank=True,
                help_text="Mata uang asli transaksi segmen ini (mis. USD, IDR, SGD). Dipakai untuk menghitung eksposur kurs. Untuk kategori 'Mata Uang' boleh dikosongkan bila nama item sudah berupa USD/IDR.",
                max_length=3,
                null=True,
                verbose_name="Mata Uang Transaksi",
            ),
        ),
        migrations.AddField(
            model_name="laporankeuanganbreakdown",
            name="negara",
            field=models.CharField(
                blank=True,
                help_text="Negara tujuan/asal segmen (mis. Tiongkok, India). Dipakai untuk peringkat negara kontributor penjualan.",
                max_length=100,
                null=True,
                verbose_name="Negara",
            ),
        ),
        migrations.AddField(
            model_name="laporankeuanganbreakdown",
            name="aset_operasional",
            field=models.ForeignKey(
                blank=True,
                help_text="Aset (kapal, tambang, pabrik) yang menghasilkan/menanggung segmen ini.",
                null=True,
                on_delete=django.db.models.deletion.SET_NULL,
                related_name="breakdown",
                to="stock_app.asetoperasional",
                verbose_name="Aset Terkait",
            ),
        ),
        migrations.AlterField(
            model_name="laporankeuanganbreakdown",
            name="nominal",
            field=models.DecimalField(
                blank=True,
                decimal_places=2,
                help_text="Dalam mata uang & skala laporan induk (sama dengan angka laba rugi/neraca laporan itu).",
                max_digits=18,
                null=True,
                verbose_name="Nominal Total",
            ),
        ),
    ]
