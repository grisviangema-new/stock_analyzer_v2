import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("stock_app", "0005_breakdown_mata_uang_negara_aset"),
    ]

    operations = [
        migrations.CreateModel(
            name='LaporanPertambangan',
            fields=[
                (
                    "id",
                    models.BigAutoField(
                        auto_created=True,
                        primary_key=True,
                        serialize=False,
                        verbose_name="ID",
                    ),
                ),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                (
                    'produksi_volume',
                    models.DecimalField(
                        blank=True,
                        decimal_places=4,
                        help_text='juta ton', max_digits=20,
                        null=True,
                        verbose_name='Produksi',
                    ),
                ),
                (
                    'volume_penjualan',
                    models.DecimalField(
                        blank=True,
                        decimal_places=4,
                        help_text='juta ton', max_digits=20,
                        null=True,
                        verbose_name='Volume penjualan',
                    ),
                ),
                (
                    'porsi_ekspor',
                    models.DecimalField(
                        blank=True,
                        decimal_places=2,
                        help_text='%', max_digits=9,
                        null=True,
                        verbose_name='Porsi ekspor terhadap penjualan',
                    ),
                ),
                (
                    'porsi_dmo',
                    models.DecimalField(
                        blank=True,
                        decimal_places=2,
                        help_text='%', max_digits=9,
                        null=True,
                        verbose_name='Porsi penjualan domestik (DMO)',
                    ),
                ),
                (
                    'asp',
                    models.DecimalField(
                        blank=True,
                        decimal_places=4,
                        help_text='USD/ton', max_digits=20,
                        null=True,
                        verbose_name='Harga jual rata-rata (ASP)',
                    ),
                ),
                (
                    'cash_cost',
                    models.DecimalField(
                        blank=True,
                        decimal_places=4,
                        help_text='USD/ton', max_digits=20,
                        null=True,
                        verbose_name='Cash cost',
                    ),
                ),
                (
                    'stripping_ratio',
                    models.DecimalField(
                        blank=True,
                        decimal_places=4,
                        help_text='x (bcm/ton)', max_digits=20,
                        null=True,
                        verbose_name='Stripping ratio',
                    ),
                ),
                (
                    'royalti',
                    models.DecimalField(
                        blank=True,
                        decimal_places=2,
                        help_text='nominal laporan', max_digits=18,
                        null=True,
                        verbose_name='Royalti & iuran pemerintah',
                    ),
                ),
                (
                    'cadangan_terbukti',
                    models.DecimalField(
                        blank=True,
                        decimal_places=4,
                        help_text='juta ton', max_digits=20,
                        null=True,
                        verbose_name='Cadangan terbukti & terkira',
                    ),
                ),
                (
                    'sumber_daya',
                    models.DecimalField(
                        blank=True,
                        decimal_places=4,
                        help_text='juta ton', max_digits=20,
                        null=True,
                        verbose_name='Sumber daya (resources)',
                    ),
                ),
                (
                    'capex_ekspansi',
                    models.DecimalField(
                        blank=True,
                        decimal_places=2,
                        help_text='nominal laporan', max_digits=18,
                        null=True,
                        verbose_name='Belanja modal ekspansi',
                    ),
                ),
                ("catatan", models.TextField(blank=True)),
                (
                    "laporan_keuangan",
                    models.OneToOneField(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name='laporan_pertambangan',
                        to="stock_app.laporankeuangan",
                    ),
                ),
            ],
            options={
                "verbose_name": 'Laporan Pertambangan & Energi Primer',
                "verbose_name_plural": 'Laporan Pertambangan & Energi Primer',
            },
        ),
        migrations.CreateModel(
            name='LaporanPerkebunan',
            fields=[
                (
                    "id",
                    models.BigAutoField(
                        auto_created=True,
                        primary_key=True,
                        serialize=False,
                        verbose_name="ID",
                    ),
                ),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                (
                    'luas_tm',
                    models.DecimalField(
                        blank=True,
                        decimal_places=4,
                        help_text='ha', max_digits=20,
                        null=True,
                        verbose_name='Luas tanaman menghasilkan (TM)',
                    ),
                ),
                (
                    'luas_tbm',
                    models.DecimalField(
                        blank=True,
                        decimal_places=4,
                        help_text='ha', max_digits=20,
                        null=True,
                        verbose_name='Luas tanaman belum menghasilkan (TBM)',
                    ),
                ),
                (
                    'umur_rata',
                    models.DecimalField(
                        blank=True,
                        decimal_places=4,
                        help_text='tahun', max_digits=20,
                        null=True,
                        verbose_name='Umur rata-rata tanaman',
                    ),
                ),
                (
                    'produksi_tbs',
                    models.DecimalField(
                        blank=True,
                        decimal_places=4,
                        help_text='ton', max_digits=20,
                        null=True,
                        verbose_name='Produksi TBS (inti + plasma)',
                    ),
                ),
                (
                    'produksi_cpo',
                    models.DecimalField(
                        blank=True,
                        decimal_places=4,
                        help_text='ton', max_digits=20,
                        null=True,
                        verbose_name='Produksi CPO',
                    ),
                ),
                (
                    'produksi_pk',
                    models.DecimalField(
                        blank=True,
                        decimal_places=4,
                        help_text='ton', max_digits=20,
                        null=True,
                        verbose_name='Produksi palm kernel (PK)',
                    ),
                ),
                (
                    'volume_cpo',
                    models.DecimalField(
                        blank=True,
                        decimal_places=4,
                        help_text='ton', max_digits=20,
                        null=True,
                        verbose_name='Volume penjualan CPO',
                    ),
                ),
                (
                    'asp_cpo',
                    models.DecimalField(
                        blank=True,
                        decimal_places=4,
                        help_text='Rp/kg', max_digits=20,
                        null=True,
                        verbose_name='Harga jual rata-rata CPO',
                    ),
                ),
                (
                    'cash_cost_cpo',
                    models.DecimalField(
                        blank=True,
                        decimal_places=4,
                        help_text='Rp/kg', max_digits=20,
                        null=True,
                        verbose_name='Cash cost CPO',
                    ),
                ),
                (
                    'porsi_ekspor',
                    models.DecimalField(
                        blank=True,
                        decimal_places=2,
                        help_text='%', max_digits=9,
                        null=True,
                        verbose_name='Porsi ekspor',
                    ),
                ),
                (
                    'biaya_pupuk',
                    models.DecimalField(
                        blank=True,
                        decimal_places=2,
                        help_text='nominal laporan', max_digits=18,
                        null=True,
                        verbose_name='Biaya pupuk',
                    ),
                ),
                ("catatan", models.TextField(blank=True)),
                (
                    "laporan_keuangan",
                    models.OneToOneField(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name='laporan_perkebunan',
                        to="stock_app.laporankeuangan",
                    ),
                ),
            ],
            options={
                "verbose_name": 'Laporan Perkebunan & Agrikultur',
                "verbose_name_plural": 'Laporan Perkebunan & Agrikultur',
            },
        ),
        migrations.CreateModel(
            name='LaporanProperti',
            fields=[
                (
                    "id",
                    models.BigAutoField(
                        auto_created=True,
                        primary_key=True,
                        serialize=False,
                        verbose_name="ID",
                    ),
                ),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                (
                    'marketing_sales',
                    models.DecimalField(
                        blank=True,
                        decimal_places=2,
                        help_text='nominal laporan', max_digits=18,
                        null=True,
                        verbose_name='Marketing sales (prapenjualan) kumulatif',
                    ),
                ),
                (
                    'target_marketing_sales',
                    models.DecimalField(
                        blank=True,
                        decimal_places=2,
                        help_text='nominal laporan', max_digits=18,
                        null=True,
                        verbose_name='Target marketing sales setahun',
                    ),
                ),
                (
                    'unit_terjual',
                    models.DecimalField(
                        blank=True,
                        decimal_places=4,
                        help_text='unit', max_digits=20,
                        null=True,
                        verbose_name='Unit terjual',
                    ),
                ),
                (
                    'backlog',
                    models.DecimalField(
                        blank=True,
                        decimal_places=2,
                        help_text='nominal laporan', max_digits=18,
                        null=True,
                        verbose_name='Backlog (prapenjualan belum diakui)',
                    ),
                ),
                (
                    'peluncuran_proyek',
                    models.DecimalField(
                        blank=True,
                        decimal_places=4,
                        help_text='proyek', max_digits=20,
                        null=True,
                        verbose_name='Proyek diluncurkan',
                    ),
                ),
                (
                    'pendapatan_pengembangan',
                    models.DecimalField(
                        blank=True,
                        decimal_places=2,
                        help_text='nominal laporan', max_digits=18,
                        null=True,
                        verbose_name='Pendapatan pengembangan (penjualan properti)',
                    ),
                ),
                (
                    'pendapatan_berulang',
                    models.DecimalField(
                        blank=True,
                        decimal_places=2,
                        help_text='nominal laporan', max_digits=18,
                        null=True,
                        verbose_name='Pendapatan berulang (sewa, hotel, pengelolaan)',
                    ),
                ),
                (
                    'okupansi',
                    models.DecimalField(
                        blank=True,
                        decimal_places=2,
                        help_text='%', max_digits=9,
                        null=True,
                        verbose_name='Okupansi aset sewa',
                    ),
                ),
                (
                    'land_bank',
                    models.DecimalField(
                        blank=True,
                        decimal_places=4,
                        help_text='ha', max_digits=20,
                        null=True,
                        verbose_name='Land bank',
                    ),
                ),
                (
                    'nav_per_saham',
                    models.DecimalField(
                        blank=True,
                        decimal_places=4,
                        help_text='Rp/saham', max_digits=20,
                        null=True,
                        verbose_name='Net asset value per saham',
                    ),
                ),
                ("catatan", models.TextField(blank=True)),
                (
                    "laporan_keuangan",
                    models.OneToOneField(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name='laporan_properti',
                        to="stock_app.laporankeuangan",
                    ),
                ),
            ],
            options={
                "verbose_name": 'Laporan Properti & Real Estate',
                "verbose_name_plural": 'Laporan Properti & Real Estate',
            },
        ),
        migrations.CreateModel(
            name='LaporanRetail',
            fields=[
                (
                    "id",
                    models.BigAutoField(
                        auto_created=True,
                        primary_key=True,
                        serialize=False,
                        verbose_name="ID",
                    ),
                ),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                (
                    'jumlah_gerai',
                    models.DecimalField(
                        blank=True,
                        decimal_places=4,
                        help_text='gerai', max_digits=20,
                        null=True,
                        verbose_name='Jumlah gerai akhir periode',
                    ),
                ),
                (
                    'gerai_dibuka',
                    models.DecimalField(
                        blank=True,
                        decimal_places=4,
                        help_text='gerai', max_digits=20,
                        null=True,
                        verbose_name='Gerai dibuka pada periode',
                    ),
                ),
                (
                    'gerai_ditutup',
                    models.DecimalField(
                        blank=True,
                        decimal_places=4,
                        help_text='gerai', max_digits=20,
                        null=True,
                        verbose_name='Gerai ditutup pada periode',
                    ),
                ),
                (
                    'luas_penjualan',
                    models.DecimalField(
                        blank=True,
                        decimal_places=4,
                        help_text='m2', max_digits=20,
                        null=True,
                        verbose_name='Luas area penjualan',
                    ),
                ),
                (
                    'sssg',
                    models.DecimalField(
                        blank=True,
                        decimal_places=2,
                        help_text='%', max_digits=9,
                        null=True,
                        verbose_name='Pertumbuhan penjualan gerai yang sama (SSSG)',
                    ),
                ),
                (
                    'transaksi',
                    models.DecimalField(
                        blank=True,
                        decimal_places=4,
                        help_text='juta transaksi', max_digits=20,
                        null=True,
                        verbose_name='Jumlah transaksi',
                    ),
                ),
                (
                    'penjualan_online',
                    models.DecimalField(
                        blank=True,
                        decimal_places=2,
                        help_text='nominal laporan', max_digits=18,
                        null=True,
                        verbose_name='Penjualan online',
                    ),
                ),
                ("catatan", models.TextField(blank=True)),
                (
                    "laporan_keuangan",
                    models.OneToOneField(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name='laporan_retail',
                        to="stock_app.laporankeuangan",
                    ),
                ),
            ],
            options={
                "verbose_name": 'Laporan Retail & Barang Konsumen',
                "verbose_name_plural": 'Laporan Retail & Barang Konsumen',
            },
        ),
        migrations.CreateModel(
            name='LaporanManufaktur',
            fields=[
                (
                    "id",
                    models.BigAutoField(
                        auto_created=True,
                        primary_key=True,
                        serialize=False,
                        verbose_name="ID",
                    ),
                ),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                (
                    'kapasitas_terpasang',
                    models.DecimalField(
                        blank=True,
                        decimal_places=4,
                        help_text='satuan produk (ton, unit, dll)', max_digits=20,
                        null=True,
                        verbose_name='Kapasitas terpasang pada periode ini',
                    ),
                ),
                (
                    'produksi',
                    models.DecimalField(
                        blank=True,
                        decimal_places=4,
                        help_text='satuan produk', max_digits=20,
                        null=True,
                        verbose_name='Produksi',
                    ),
                ),
                (
                    'volume_penjualan',
                    models.DecimalField(
                        blank=True,
                        decimal_places=4,
                        help_text='satuan produk', max_digits=20,
                        null=True,
                        verbose_name='Volume penjualan',
                    ),
                ),
                (
                    'jumlah_pabrik',
                    models.DecimalField(
                        blank=True,
                        decimal_places=4,
                        help_text='pabrik', max_digits=20,
                        null=True,
                        verbose_name='Jumlah pabrik',
                    ),
                ),
                (
                    'asp',
                    models.DecimalField(
                        blank=True,
                        decimal_places=4,
                        help_text='mata uang laporan/satuan', max_digits=20,
                        null=True,
                        verbose_name='Harga jual rata-rata (ASP)',
                    ),
                ),
                (
                    'porsi_ekspor',
                    models.DecimalField(
                        blank=True,
                        decimal_places=2,
                        help_text='%', max_digits=9,
                        null=True,
                        verbose_name='Porsi ekspor',
                    ),
                ),
                (
                    'bahan_baku_persen_cogs',
                    models.DecimalField(
                        blank=True,
                        decimal_places=2,
                        help_text='%', max_digits=9,
                        null=True,
                        verbose_name='Bahan baku terhadap beban pokok',
                    ),
                ),
                ("catatan", models.TextField(blank=True)),
                (
                    "laporan_keuangan",
                    models.OneToOneField(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name='laporan_manufaktur',
                        to="stock_app.laporankeuangan",
                    ),
                ),
            ],
            options={
                "verbose_name": 'Laporan Manufaktur / Produksi',
                "verbose_name_plural": 'Laporan Manufaktur / Produksi',
            },
        ),
        migrations.CreateModel(
            name='LaporanEnergiInfra',
            fields=[
                (
                    "id",
                    models.BigAutoField(
                        auto_created=True,
                        primary_key=True,
                        serialize=False,
                        verbose_name="ID",
                    ),
                ),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                (
                    'kapasitas_mw',
                    models.DecimalField(
                        blank=True,
                        decimal_places=4,
                        help_text='MW', max_digits=20,
                        null=True,
                        verbose_name='Kapasitas terpasang',
                    ),
                ),
                (
                    'produksi_gwh',
                    models.DecimalField(
                        blank=True,
                        decimal_places=4,
                        help_text='GWh', max_digits=20,
                        null=True,
                        verbose_name='Produksi listrik',
                    ),
                ),
                (
                    'lalu_lintas_harian',
                    models.DecimalField(
                        blank=True,
                        decimal_places=4,
                        help_text='kendaraan/hari', max_digits=20,
                        null=True,
                        verbose_name='Lalu lintas harian rata-rata',
                    ),
                ),
                (
                    'sisa_konsesi',
                    models.DecimalField(
                        blank=True,
                        decimal_places=4,
                        help_text='tahun', max_digits=20,
                        null=True,
                        verbose_name='Sisa masa konsesi / PPA',
                    ),
                ),
                (
                    'tarif_rata2',
                    models.DecimalField(
                        blank=True,
                        decimal_places=4,
                        help_text='mata uang/satuan', max_digits=20,
                        null=True,
                        verbose_name='Tarif rata-rata',
                    ),
                ),
                (
                    'porsi_kontrak_jangka_panjang',
                    models.DecimalField(
                        blank=True,
                        decimal_places=2,
                        help_text='%', max_digits=9,
                        null=True,
                        verbose_name='Porsi pendapatan dari kontrak jangka panjang',
                    ),
                ),
                ("catatan", models.TextField(blank=True)),
                (
                    "laporan_keuangan",
                    models.OneToOneField(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name='laporan_energi_infra',
                        to="stock_app.laporankeuangan",
                    ),
                ),
            ],
            options={
                "verbose_name": 'Laporan Utilitas, Energi & Infrastruktur',
                "verbose_name_plural": 'Laporan Utilitas, Energi & Infrastruktur',
            },
        ),
        migrations.CreateModel(
            name='LaporanTelkoTeknologi',
            fields=[
                (
                    "id",
                    models.BigAutoField(
                        auto_created=True,
                        primary_key=True,
                        serialize=False,
                        verbose_name="ID",
                    ),
                ),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                (
                    'jumlah_pelanggan',
                    models.DecimalField(
                        blank=True,
                        decimal_places=4,
                        help_text='juta', max_digits=20,
                        null=True,
                        verbose_name='Jumlah pelanggan',
                    ),
                ),
                (
                    'pengguna_aktif',
                    models.DecimalField(
                        blank=True,
                        decimal_places=4,
                        help_text='juta', max_digits=20,
                        null=True,
                        verbose_name='Pengguna aktif bulanan',
                    ),
                ),
                (
                    'churn',
                    models.DecimalField(
                        blank=True,
                        decimal_places=2,
                        help_text='%', max_digits=9,
                        null=True,
                        verbose_name='Churn rata-rata per bulan',
                    ),
                ),
                (
                    'arpu',
                    models.DecimalField(
                        blank=True,
                        decimal_places=4,
                        help_text='Rp/bulan', max_digits=20,
                        null=True,
                        verbose_name='ARPU dilaporkan',
                    ),
                ),
                (
                    'jumlah_menara',
                    models.DecimalField(
                        blank=True,
                        decimal_places=4,
                        help_text='menara', max_digits=20,
                        null=True,
                        verbose_name='Jumlah menara',
                    ),
                ),
                (
                    'jumlah_penyewa',
                    models.DecimalField(
                        blank=True,
                        decimal_places=4,
                        help_text='tenant', max_digits=20,
                        null=True,
                        verbose_name='Jumlah penyewa (tenant)',
                    ),
                ),
                (
                    'trafik_data',
                    models.DecimalField(
                        blank=True,
                        decimal_places=4,
                        help_text='PB', max_digits=20,
                        null=True,
                        verbose_name='Trafik data',
                    ),
                ),
                (
                    'gmv',
                    models.DecimalField(
                        blank=True,
                        decimal_places=2,
                        help_text='nominal laporan', max_digits=18,
                        null=True,
                        verbose_name='Nilai transaksi bruto (GMV)',
                    ),
                ),
                ("catatan", models.TextField(blank=True)),
                (
                    "laporan_keuangan",
                    models.OneToOneField(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name='laporan_telko_teknologi',
                        to="stock_app.laporankeuangan",
                    ),
                ),
            ],
            options={
                "verbose_name": 'Laporan Telekomunikasi & Teknologi',
                "verbose_name_plural": 'Laporan Telekomunikasi & Teknologi',
            },
        ),
        migrations.CreateModel(
            name='LaporanKesehatan',
            fields=[
                (
                    "id",
                    models.BigAutoField(
                        auto_created=True,
                        primary_key=True,
                        serialize=False,
                        verbose_name="ID",
                    ),
                ),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                (
                    'jumlah_rs',
                    models.DecimalField(
                        blank=True,
                        decimal_places=4,
                        help_text='unit', max_digits=20,
                        null=True,
                        verbose_name='Jumlah rumah sakit / fasilitas',
                    ),
                ),
                (
                    'jumlah_bed',
                    models.DecimalField(
                        blank=True,
                        decimal_places=4,
                        help_text='bed', max_digits=20,
                        null=True,
                        verbose_name='Jumlah tempat tidur',
                    ),
                ),
                (
                    'okupansi_bed',
                    models.DecimalField(
                        blank=True,
                        decimal_places=2,
                        help_text='%', max_digits=9,
                        null=True,
                        verbose_name='Okupansi tempat tidur (BOR)',
                    ),
                ),
                (
                    'alos',
                    models.DecimalField(
                        blank=True,
                        decimal_places=4,
                        help_text='hari', max_digits=20,
                        null=True,
                        verbose_name='Lama rawat rata-rata (ALOS)',
                    ),
                ),
                (
                    'pasien_rawat_inap',
                    models.DecimalField(
                        blank=True,
                        decimal_places=4,
                        help_text='pasien', max_digits=20,
                        null=True,
                        verbose_name='Pasien rawat inap',
                    ),
                ),
                (
                    'pasien_rawat_jalan',
                    models.DecimalField(
                        blank=True,
                        decimal_places=4,
                        help_text='pasien', max_digits=20,
                        null=True,
                        verbose_name='Pasien rawat jalan',
                    ),
                ),
                (
                    'porsi_bpjs',
                    models.DecimalField(
                        blank=True,
                        decimal_places=2,
                        help_text='%', max_digits=9,
                        null=True,
                        verbose_name='Porsi pendapatan dari BPJS',
                    ),
                ),
                ("catatan", models.TextField(blank=True)),
                (
                    "laporan_keuangan",
                    models.OneToOneField(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name='laporan_kesehatan',
                        to="stock_app.laporankeuangan",
                    ),
                ),
            ],
            options={
                "verbose_name": 'Laporan Kesehatan',
                "verbose_name_plural": 'Laporan Kesehatan',
            },
        ),
        migrations.CreateModel(
            name='LaporanLogistik',
            fields=[
                (
                    "id",
                    models.BigAutoField(
                        auto_created=True,
                        primary_key=True,
                        serialize=False,
                        verbose_name="ID",
                    ),
                ),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                (
                    'jumlah_armada',
                    models.DecimalField(
                        blank=True,
                        decimal_places=4,
                        help_text='unit (kapal, pesawat, truk)', max_digits=20,
                        null=True,
                        verbose_name='Jumlah armada',
                    ),
                ),
                (
                    'umur_armada',
                    models.DecimalField(
                        blank=True,
                        decimal_places=4,
                        help_text='tahun', max_digits=20,
                        null=True,
                        verbose_name='Umur rata-rata armada',
                    ),
                ),
                (
                    'utilisasi_armada',
                    models.DecimalField(
                        blank=True,
                        decimal_places=2,
                        help_text='%', max_digits=9,
                        null=True,
                        verbose_name='Utilisasi armada',
                    ),
                ),
                (
                    'load_factor',
                    models.DecimalField(
                        blank=True,
                        decimal_places=2,
                        help_text='%', max_digits=9,
                        null=True,
                        verbose_name='Load factor',
                    ),
                ),
                (
                    'volume_angkut',
                    models.DecimalField(
                        blank=True,
                        decimal_places=4,
                        help_text='ton / penumpang / TEU', max_digits=20,
                        null=True,
                        verbose_name='Volume angkutan',
                    ),
                ),
                (
                    'yield_tarif',
                    models.DecimalField(
                        blank=True,
                        decimal_places=4,
                        help_text='mata uang/satuan', max_digits=20,
                        null=True,
                        verbose_name='Yield / tarif rata-rata',
                    ),
                ),
                (
                    'biaya_bahan_bakar',
                    models.DecimalField(
                        blank=True,
                        decimal_places=2,
                        help_text='nominal laporan', max_digits=18,
                        null=True,
                        verbose_name='Biaya bahan bakar',
                    ),
                ),
                ("catatan", models.TextField(blank=True)),
                (
                    "laporan_keuangan",
                    models.OneToOneField(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name='laporan_logistik',
                        to="stock_app.laporankeuangan",
                    ),
                ),
            ],
            options={
                "verbose_name": 'Laporan Transportasi & Logistik',
                "verbose_name_plural": 'Laporan Transportasi & Logistik',
            },
        ),
        migrations.CreateModel(
            name='LaporanJasa',
            fields=[
                (
                    "id",
                    models.BigAutoField(
                        auto_created=True,
                        primary_key=True,
                        serialize=False,
                        verbose_name="ID",
                    ),
                ),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                (
                    'order_book',
                    models.DecimalField(
                        blank=True,
                        decimal_places=2,
                        help_text='nominal laporan', max_digits=18,
                        null=True,
                        verbose_name='Order book (kontrak belum diakui)',
                    ),
                ),
                (
                    'kontrak_baru',
                    models.DecimalField(
                        blank=True,
                        decimal_places=2,
                        help_text='nominal laporan', max_digits=18,
                        null=True,
                        verbose_name='Kontrak baru pada periode',
                    ),
                ),
                (
                    'jumlah_proyek',
                    models.DecimalField(
                        blank=True,
                        decimal_places=4,
                        help_text='proyek', max_digits=20,
                        null=True,
                        verbose_name='Jumlah proyek berjalan',
                    ),
                ),
                (
                    'pendapatan_berulang_persen',
                    models.DecimalField(
                        blank=True,
                        decimal_places=2,
                        help_text='%', max_digits=9,
                        null=True,
                        verbose_name='Porsi pendapatan berulang',
                    ),
                ),
                (
                    'porsi_pemerintah',
                    models.DecimalField(
                        blank=True,
                        decimal_places=2,
                        help_text='%', max_digits=9,
                        null=True,
                        verbose_name='Porsi pelanggan pemerintah / BUMN',
                    ),
                ),
                ("catatan", models.TextField(blank=True)),
                (
                    "laporan_keuangan",
                    models.OneToOneField(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name='laporan_jasa',
                        to="stock_app.laporankeuangan",
                    ),
                ),
            ],
            options={
                "verbose_name": 'Laporan Jasa (konstruksi, media, pendidikan, dll)',
                "verbose_name_plural": 'Laporan Jasa (konstruksi, media, pendidikan, dll)',
            },
        ),
        migrations.CreateModel(
            name='LaporanSekuritas',
            fields=[
                (
                    "id",
                    models.BigAutoField(
                        auto_created=True,
                        primary_key=True,
                        serialize=False,
                        verbose_name="ID",
                    ),
                ),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                (
                    'nilai_transaksi_harian',
                    models.DecimalField(
                        blank=True,
                        decimal_places=2,
                        help_text='nominal laporan', max_digits=18,
                        null=True,
                        verbose_name='Nilai transaksi harian rata-rata',
                    ),
                ),
                (
                    'pangsa_pasar',
                    models.DecimalField(
                        blank=True,
                        decimal_places=2,
                        help_text='%', max_digits=9,
                        null=True,
                        verbose_name='Pangsa pasar transaksi',
                    ),
                ),
                (
                    'jumlah_nasabah',
                    models.DecimalField(
                        blank=True,
                        decimal_places=4,
                        help_text='nasabah', max_digits=20,
                        null=True,
                        verbose_name='Jumlah nasabah',
                    ),
                ),
                (
                    'aum',
                    models.DecimalField(
                        blank=True,
                        decimal_places=2,
                        help_text='nominal laporan', max_digits=18,
                        null=True,
                        verbose_name='Dana kelolaan (AUM)',
                    ),
                ),
                (
                    'pendapatan_komisi',
                    models.DecimalField(
                        blank=True,
                        decimal_places=2,
                        help_text='nominal laporan', max_digits=18,
                        null=True,
                        verbose_name='Pendapatan komisi perantara',
                    ),
                ),
                (
                    'pendapatan_penjaminan',
                    models.DecimalField(
                        blank=True,
                        decimal_places=2,
                        help_text='nominal laporan', max_digits=18,
                        null=True,
                        verbose_name='Pendapatan penjaminan emisi & penasihat',
                    ),
                ),
                ("catatan", models.TextField(blank=True)),
                (
                    "laporan_keuangan",
                    models.OneToOneField(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name='laporan_sekuritas',
                        to="stock_app.laporankeuangan",
                    ),
                ),
            ],
            options={
                "verbose_name": 'Laporan Sekuritas & Jasa Keuangan Lainnya',
                "verbose_name_plural": 'Laporan Sekuritas & Jasa Keuangan Lainnya',
            },
        ),
    ]

