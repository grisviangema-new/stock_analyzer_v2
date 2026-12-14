from decimal import Decimal

import django.core.validators
import django.db.models.deletion
import django.utils.timezone
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("stock_app", "0013_dokumen_pdf_catatan_temuan_ai"),
    ]

    operations = [
        migrations.AddField(
            model_name="watchlistsaham",
            name="harga_cut_loss",
            field=models.DecimalField(blank=True, decimal_places=2, help_text="Batas rugi: bila harga turun sampai sini, tesis dianggap gagal dan posisi ditutup/tidak dibeli.", max_digits=12, null=True, verbose_name="Harga Cut Loss"),
        ),
        migrations.CreateModel(
            name="SkenarioHarga",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                ("skenario", models.CharField(choices=[("BEAR", "Bear (pesimis)"), ("BASE", "Base (dasar)"), ("BULL", "Bull (optimis)")], max_length=5)),
                ("harga_target", models.DecimalField(decimal_places=2, max_digits=12, validators=[django.core.validators.MinValueValidator(Decimal("0.01"))])),
                ("probabilitas", models.DecimalField(blank=True, decimal_places=2, help_text="Total peluang semua skenario satu emiten tidak boleh lebih dari 100%.", max_digits=5, null=True, validators=[django.core.validators.MinValueValidator(Decimal("0")), django.core.validators.MaxValueValidator(Decimal("100"))], verbose_name="Peluang (%)")),
                ("horizon_bulan", models.PositiveSmallIntegerField(blank=True, null=True, verbose_name="Perkiraan waktu (bulan)")),
                ("asumsi", models.TextField(blank=True, verbose_name="Asumsi / pemicu")),
                ("emiten", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="skenario_harga", to="stock_app.profilperusahaan")),
            ],
            options={
                "verbose_name": "Skenario Harga",
                "verbose_name_plural": "Skenario Harga",
                "ordering": ["emiten__emiten", "harga_target"],
                "unique_together": {("emiten", "skenario")},
            },
        ),
        migrations.CreateModel(
            name="PosisiPortofolio",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                ("jumlah_lot", models.PositiveIntegerField(validators=[django.core.validators.MinValueValidator(1)], verbose_name="Jumlah lot")),
                ("harga_rata_rata", models.DecimalField(decimal_places=2, max_digits=12, validators=[django.core.validators.MinValueValidator(Decimal("0.01"))], verbose_name="Harga beli rata-rata")),
                ("tanggal_beli", models.DateField(blank=True, null=True, verbose_name="Tanggal beli pertama")),
                ("catatan", models.TextField(blank=True)),
                ("emiten", models.OneToOneField(on_delete=django.db.models.deletion.CASCADE, related_name="posisi", to="stock_app.profilperusahaan")),
            ],
            options={
                "verbose_name": "Posisi Portofolio",
                "verbose_name_plural": "Posisi Portofolio",
                "ordering": ["emiten__emiten"],
            },
        ),
        migrations.CreateModel(
            name="RencanaInvestasi",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                ("jenis", models.CharField(choices=[("TRADING", "Trading plan"), ("INVESTASI", "Investment plan")], default="INVESTASI", max_length=10)),
                ("status", models.CharField(choices=[("RENCANA", "Rencana (belum masuk)"), ("AKTIF", "Aktif (sudah masuk)"), ("SELESAI", "Selesai"), ("BATAL", "Dibatalkan")], default="RENCANA", max_length=8)),
                ("alasan", models.TextField(blank=True, verbose_name="Alasan / tesis")),
                ("zona_beli_bawah", models.DecimalField(blank=True, decimal_places=2, max_digits=12, null=True)),
                ("zona_beli_atas", models.DecimalField(blank=True, decimal_places=2, max_digits=12, null=True)),
                ("harga_cut_loss", models.DecimalField(blank=True, decimal_places=2, max_digits=12, null=True)),
                ("target_1", models.DecimalField(blank=True, decimal_places=2, max_digits=12, null=True, verbose_name="Target 1")),
                ("target_2", models.DecimalField(blank=True, decimal_places=2, max_digits=12, null=True, verbose_name="Target 2")),
                ("alokasi_persen", models.DecimalField(blank=True, decimal_places=2, max_digits=5, null=True, validators=[django.core.validators.MinValueValidator(Decimal("0")), django.core.validators.MaxValueValidator(Decimal("100"))], verbose_name="Porsi dari portofolio (%)")),
                ("horizon", models.CharField(blank=True, help_text="Contoh: 1-2 minggu, 6-12 bulan, 3-5 tahun", max_length=60, verbose_name="Jangka waktu")),
                ("kondisi_keluar", models.TextField(blank=True, help_text="Selain menyentuh cut loss/target: tesis rusak, laporan jelek, dsb.", verbose_name="Kondisi keluar")),
                ("catatan_evaluasi", models.TextField(blank=True, verbose_name="Catatan evaluasi")),
                ("tanggal_dibuat", models.DateField(default=django.utils.timezone.localdate)),
                ("tanggal_tinjau", models.DateField(blank=True, null=True, verbose_name="Tinjau ulang pada")),
                ("emiten", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="rencana", to="stock_app.profilperusahaan")),
            ],
            options={
                "verbose_name": "Rencana Investasi",
                "verbose_name_plural": "Rencana Investasi",
                "ordering": ["emiten__emiten", "-tanggal_dibuat"],
            },
        ),
        migrations.AddIndex(
            model_name="rencanainvestasi",
            index=models.Index(fields=["emiten", "status"], name="stock_app_r_emiten__ri_idx"),
        ),
    ]
