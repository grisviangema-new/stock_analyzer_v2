import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("stock_app", "0012_ringkasan_perdagangan_kepemilikan_lima_persen"),
    ]

    operations = [
        migrations.CreateModel(
            name="DokumenPdf",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                ("emiten", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="dokumen_pdf", to="stock_app.profilperusahaan")),
                ("jenis", models.CharField(choices=[("laporan_keuangan", "Laporan keuangan (PDF)"), ("surat", "Surat penjelasan"), ("annual_report", "Laporan tahunan")], max_length=20)),
                ("tahun", models.IntegerField(blank=True, null=True)),
                ("periode", models.CharField(blank=True, help_text="Q1-Q4 bila terbaca dari dokumen", max_length=2)),
                ("tanggal_periode", models.DateField(blank=True, null=True, verbose_name="Tanggal akhir periode")),
                ("judul", models.CharField(blank=True, max_length=300)),
                ("nama_berkas", models.CharField(blank=True, max_length=255)),
                ("hash_berkas", models.CharField(max_length=64, verbose_name="SHA-256 berkas")),
                ("jumlah_halaman", models.IntegerField(default=0)),
                ("laporan_keuangan", models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name="dokumen_pdf", to="stock_app.laporankeuangan")),
            ],
            options={
                "verbose_name": "Dokumen PDF",
                "verbose_name_plural": "Dokumen PDF",
                "ordering": ["emiten__emiten", "-tahun", "-tanggal_periode", "jenis"],
                "unique_together": {("emiten", "hash_berkas")},
            },
        ),
        migrations.AddIndex(
            model_name="dokumenpdf",
            index=models.Index(fields=["emiten", "jenis", "-tahun"], name="stock_app_d_emiten__dp_idx"),
        ),
        migrations.CreateModel(
            name="HalamanDokumen",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("dokumen", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="halaman", to="stock_app.dokumenpdf")),
                ("nomor", models.IntegerField()),
                ("bab", models.CharField(blank=True, max_length=40)),
                ("teks", models.TextField(blank=True)),
                ("teks_id", models.TextField(blank=True)),
                ("teks_en", models.TextField(blank=True)),
            ],
            options={
                "ordering": ["dokumen", "nomor"],
                "unique_together": {("dokumen", "nomor")},
            },
        ),
        migrations.CreateModel(
            name="CatatanLaporan",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                ("dokumen", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="catatan", to="stock_app.dokumenpdf")),
                ("emiten", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="catatan_laporan", to="stock_app.profilperusahaan")),
                ("nomor", models.IntegerField()),
                ("judul_id", models.CharField(max_length=300)),
                ("judul_en", models.CharField(blank=True, max_length=300)),
                ("kategori", models.CharField(blank=True, help_text="kas, piutang, utang_bank, pihak_berelasi, kontinjensi, ...", max_length=30)),
                ("penting", models.BooleanField(default=False, help_text="Catatan yang bernilai analisis (bukan kebijakan akuntansi umum)")),
                ("halaman_awal", models.IntegerField(blank=True, null=True)),
                ("halaman_akhir", models.IntegerField(blank=True, null=True)),
                ("teks", models.TextField(blank=True)),
                ("teks_id", models.TextField(blank=True)),
                ("teks_en", models.TextField(blank=True)),
                ("baris_angka", models.JSONField(blank=True, default=list, help_text="[{label, label_en, grup, nilai:[...]}] dari tabel")),
            ],
            options={
                "verbose_name": "Catatan laporan keuangan",
                "verbose_name_plural": "Catatan laporan keuangan",
                "ordering": ["emiten__emiten", "-dokumen__tanggal_periode", "nomor"],
                "unique_together": {("dokumen", "nomor")},
            },
        ),
        migrations.AddIndex(
            model_name="catatanlaporan",
            index=models.Index(fields=["emiten", "kategori"], name="stock_app_c_emiten__cl_idx"),
        ),
        migrations.CreateModel(
            name="TemuanAI",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                ("dokumen", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="temuan_ai", to="stock_app.dokumenpdf")),
                ("emiten", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="temuan_ai", to="stock_app.profilperusahaan")),
                ("topik", models.CharField(max_length=30)),
                ("pernyataan", models.TextField()),
                ("kutipan", models.TextField(help_text="Kutipan harfiah dari dokumen sumber")),
                ("halaman", models.IntegerField(blank=True, null=True)),
                ("angka", models.JSONField(blank=True, default=list)),
                ("sumber", models.CharField(blank=True, max_length=60)),
                ("model", models.CharField(blank=True, max_length=60)),
            ],
            options={
                "verbose_name": "Temuan AI",
                "verbose_name_plural": "Temuan AI (terverifikasi)",
                "ordering": ["emiten__emiten", "dokumen", "topik", "halaman"],
            },
        ),
        migrations.AddIndex(
            model_name="temuanai",
            index=models.Index(fields=["emiten", "topik"], name="stock_app_t_emiten__ta_idx"),
        ),
    ]
