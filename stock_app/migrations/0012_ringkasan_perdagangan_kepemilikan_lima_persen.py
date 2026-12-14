import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("stock_app", "0011_gabung_moat_risiko_ke_swot"),
    ]

    operations = [
        migrations.CreateModel(
            name="RingkasanPerdagangan",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                ("emiten", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="ringkasan_perdagangan", to="stock_app.profilperusahaan")),
                ("tanggal", models.DateField(verbose_name="Tanggal Data")),
                ("remarks", models.CharField(blank=True, max_length=60, verbose_name="Remarks (kode notasi khusus IDX)")),
                ("harga_sebelumnya", models.DecimalField(blank=True, decimal_places=2, max_digits=18, null=True)),
                ("harga_buka", models.DecimalField(blank=True, decimal_places=2, max_digits=18, null=True)),
                ("tanggal_perdagangan_terakhir", models.DateField(blank=True, null=True)),
                ("first_trade", models.DecimalField(blank=True, decimal_places=2, max_digits=18, null=True)),
                ("harga_tertinggi", models.DecimalField(blank=True, decimal_places=2, max_digits=18, null=True)),
                ("harga_terendah", models.DecimalField(blank=True, decimal_places=2, max_digits=18, null=True)),
                ("harga_penutupan", models.DecimalField(blank=True, decimal_places=2, max_digits=18, null=True)),
                ("selisih", models.DecimalField(blank=True, decimal_places=2, max_digits=18, null=True)),
                ("volume", models.BigIntegerField(blank=True, null=True, verbose_name="Volume (lembar)")),
                ("nilai", models.BigIntegerField(blank=True, null=True, verbose_name="Nilai transaksi (Rp)")),
                ("frekuensi", models.BigIntegerField(blank=True, null=True)),
                ("index_individual", models.DecimalField(blank=True, decimal_places=3, max_digits=14, null=True)),
                ("offer", models.DecimalField(blank=True, decimal_places=2, max_digits=18, null=True)),
                ("offer_volume", models.BigIntegerField(blank=True, null=True)),
                ("bid", models.DecimalField(blank=True, decimal_places=2, max_digits=18, null=True)),
                ("bid_volume", models.BigIntegerField(blank=True, null=True)),
                ("saham_tercatat", models.BigIntegerField(blank=True, null=True, verbose_name="Listed Shares")),
                ("saham_tradable", models.BigIntegerField(blank=True, null=True, verbose_name="Tradable Shares")),
                ("weight_for_index", models.BigIntegerField(blank=True, null=True)),
                ("foreign_sell", models.BigIntegerField(blank=True, null=True, verbose_name="Foreign Sell (lembar)")),
                ("foreign_buy", models.BigIntegerField(blank=True, null=True, verbose_name="Foreign Buy (lembar)")),
                ("non_regular_volume", models.BigIntegerField(blank=True, null=True)),
                ("non_regular_value", models.BigIntegerField(blank=True, null=True)),
                ("non_regular_frekuensi", models.BigIntegerField(blank=True, null=True)),
            ],
            options={
                "verbose_name": "Ringkasan Perdagangan",
                "verbose_name_plural": "Ringkasan Perdagangan (harian)",
                "ordering": ["-tanggal", "emiten__emiten"],
                "unique_together": {("emiten", "tanggal")},
                "indexes": [models.Index(fields=["emiten", "-tanggal"], name="stock_app_r_emiten__rp_idx")],
            },
        ),
        migrations.CreateModel(
            name="KepemilikanLimaPersen",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                ("emiten", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="kepemilikan_lima_persen", to="stock_app.profilperusahaan")),
                ("nama", models.CharField(max_length=300, verbose_name="Nama Pemegang Saham")),
                ("kunci", models.CharField(max_length=320, verbose_name="Kunci nama (dinormalisasi)")),
                ("tanggal_data", models.DateField(verbose_name="Posisi per Tanggal")),
                ("jumlah_saham", models.BigIntegerField(verbose_name="Jumlah saham gabungan (lembar)")),
                ("persentase", models.DecimalField(blank=True, decimal_places=3, max_digits=7, null=True, verbose_name="Persentase (%)")),
                ("jenis_perubahan", models.CharField(choices=[("AWAL", "Data awal"), ("BARU", "Baru masuk daftar >5%"), ("NAIK", "Bertambah"), ("TURUN", "Berkurang"), ("PERSEN", "Persentase berubah (jumlah tetap)"), ("KELUAR", "Keluar dari daftar >5%")], default="AWAL", max_length=8)),
                ("jumlah_sebelumnya", models.BigIntegerField(blank=True, null=True)),
                ("persentase_sebelumnya", models.DecimalField(blank=True, decimal_places=3, max_digits=7, null=True)),
                ("status_investor", models.CharField(blank=True, max_length=1, verbose_name="L = lokal, A = asing")),
                ("kebangsaan", models.CharField(blank=True, max_length=60)),
                ("domisili", models.CharField(blank=True, max_length=60)),
                ("rincian", models.JSONField(blank=True, default=list, verbose_name="Rincian per rekening efek")),
                ("sumber_berkas", models.CharField(blank=True, max_length=200)),
            ],
            options={
                "verbose_name": "Kepemilikan >5% (KSEI)",
                "verbose_name_plural": "Kepemilikan >5% (KSEI)",
                "ordering": ["-tanggal_data", "emiten__emiten", "-persentase"],
                "unique_together": {("emiten", "kunci", "tanggal_data")},
                "indexes": [models.Index(fields=["emiten", "kunci", "-tanggal_data"], name="stock_app_k_emiten__kp_idx")],
            },
        ),
    ]
