"""Data awal DefinisiKPI per kelompok usaha. Idempotent: aman dijalankan berulang (update_or_create per kode).

Pakai: python manage.py muat_kpi_awal      (lihat management/commands/muat_kpi_awal.py)
Tambah KPI baru cukup menambah satu baris di KPI_AWAL di bawah (atau lewat endpoint /kpi-definisi/).
"""

T, R, N = 'TINGGI', 'RENDAH', 'NETRAL'

# (kelompok_usaha, kode, nama, satuan, arah_baik, deskripsi)
KPI_AWAL = [
    # ---- Perbankan (rasio regulasi/kinerja dari Cheat Sheet; nilai dalam %) ----
    ('PERBANKAN', 'CAR', 'Capital Adequacy Ratio (CAR)', '%', T, "Rasio kecukupan modal terhadap ATMR; makin tinggi makin tebal bantalan modal (min. regulasi 8%)."),
    ('PERBANKAN', 'NIM', 'Net Interest Margin (NIM)', '%', T, "Selisih pendapatan bunga dan biaya bunga terhadap aset produktif."),
    ('PERBANKAN', 'NPL_GROSS', 'NPL Gross', '%', R, "Kredit bermasalah bruto terhadap total kredit."),
    ('PERBANKAN', 'NPL_NET', 'NPL Net', '%', R, "Kredit bermasalah setelah dikurangi cadangan kerugian."),
    ('PERBANKAN', 'LDR', 'Loan to Deposit Ratio (LDR)', '%', N, "Kredit terhadap dana pihak ketiga; terlalu rendah = dana menganggur, terlalu tinggi = likuiditas ketat."),
    ('PERBANKAN', 'CASA', 'CASA Ratio', '%', T, "Porsi giro + tabungan terhadap DPK; dana murah, mendukung NIM."),
    ('PERBANKAN', 'BOPO', 'BOPO (Beban Operasional / Pendapatan Operasional)', '%', R, "Efisiensi bank; makin rendah makin efisien."),

    # ---- Umum ----
    ('UMUM', 'JUMLAH_KARYAWAN', 'Jumlah Karyawan', 'orang', N, "Skala operasional; bandingkan dengan pendapatan per karyawan."),
    ('UMUM', 'PAYOUT_RATIO', 'Payout Ratio Dividen', '%', N, "Porsi laba yang dibagikan sebagai dividen."),

    # ---- Manufaktur ----
    ('MANUFAKTUR', 'UTILISASI_PABRIK', 'Utilisasi Pabrik', '%', T, "Produksi aktual / kapasitas terpasang. Tinggi = efisiensi dan operating leverage baik."),
    ('MANUFAKTUR', 'VOLUME_PENJUALAN', 'Volume Penjualan', 'unit/ton', T, "Pertumbuhan volume memisahkan efek kuantitas dari efek harga."),
    ('MANUFAKTUR', 'ASP', 'Harga Jual Rata-rata (ASP)', 'Rp/unit', T, "Average selling price; perubahannya menjelaskan margin."),
    ('MANUFAKTUR', 'PORSI_EKSPOR', 'Porsi Penjualan Ekspor', '%', N, "Sensitivitas terhadap kurs dan permintaan global."),
    ('MANUFAKTUR', 'BAHAN_BAKU_PERSEN_COGS', 'Bahan Baku terhadap COGS', '%', R, "Sensitivitas biaya terhadap harga komoditas input."),

    # ---- Pertambangan & energi primer ----
    ('PERTAMBANGAN', 'ASP_USD_TON', 'Harga Jual Rata-rata (ASP)', 'USD/ton', T, "Harga realisasi, bukan harga indeks; bandingkan dengan indeks acuan."),
    ('PERTAMBANGAN', 'CASH_COST', 'Cash Cost Produksi', 'USD/ton', R, "Biaya tunai per ton; menentukan ketahanan saat harga komoditas turun."),
    ('PERTAMBANGAN', 'STRIPPING_RATIO', 'Stripping Ratio', 'kali', R, "Volume tanah penutup per ton produk; makin tinggi makin mahal."),
    ('PERTAMBANGAN', 'VOLUME_PENJUALAN_JUTA_TON', 'Volume Penjualan', 'juta ton', T, "Volume terjual pada periode."),
    ('PERTAMBANGAN', 'PORSI_DMO', 'Porsi Pasar Domestik (DMO)', '%', N, "Porsi penjualan ke dalam negeri; biasanya harga lebih rendah tetapi stabil."),
    ('PERTAMBANGAN', 'ROYALTI_PERSEN', 'Royalti terhadap Pendapatan', '%', R, "Beban royalti/PNBP terhadap pendapatan."),
    ('PERTAMBANGAN', 'EBITDA_PER_TON', 'EBITDA per Ton', 'USD/ton', T, "Profitabilitas unit; lebih informatif daripada margin saat harga bergejolak."),

    # ---- Perkebunan ----
    ('PERKEBUNAN', 'YIELD_TBS', 'Produktivitas TBS', 'ton/ha', T, "Tandan buah segar per hektar tanaman menghasilkan."),
    ('PERKEBUNAN', 'OER', 'Oil Extraction Rate', '%', T, "Rendemen minyak dari TBS."),
    ('PERKEBUNAN', 'ASP_CPO', 'Harga Jual Rata-rata CPO', 'Rp/kg', T, "Harga realisasi penjualan CPO."),
    ('PERKEBUNAN', 'CASH_COST_CPO', 'Cash Cost CPO', 'Rp/kg', R, "Biaya tunai produksi per kg CPO."),
    ('PERKEBUNAN', 'LUAS_TM', 'Luas Tanaman Menghasilkan', 'ha', T, "Basis produksi saat ini."),
    ('PERKEBUNAN', 'UMUR_RATA_TANAMAN', 'Umur Rata-rata Tanaman', 'tahun', N, "Tanaman tua (> 20 tahun) butuh replanting dan menekan yield."),

    # ---- Retail ----
    ('RETAIL', 'SSSG', 'Same Store Sales Growth', '%', T, "Pertumbuhan penjualan toko yang sama; memisahkan pertumbuhan organik dari ekspansi gerai."),
    ('RETAIL', 'JUMLAH_GERAI', 'Jumlah Gerai', 'unit', T, "Ekspansi jaringan."),
    ('RETAIL', 'PENJUALAN_PER_GERAI', 'Penjualan per Gerai', 'Rp juta', T, "Produktivitas gerai."),
    ('RETAIL', 'PENJUALAN_PER_M2', 'Penjualan per m2', 'Rp juta/m2', T, "Produktivitas ruang jual."),
    ('RETAIL', 'PORSI_ONLINE', 'Porsi Penjualan Online', '%', N, "Penetrasi kanal digital."),
    ('RETAIL', 'HARI_PERSEDIAAN', 'Hari Persediaan', 'hari', R, "Perputaran barang; makin rendah makin efisien."),

    # ---- Properti ----
    ('PROPERTI', 'MARKETING_SALES', 'Marketing Sales', 'Rp miliar', T, "Penjualan yang diakui pemasaran (belum tentu menjadi pendapatan); indikator awal pendapatan."),
    ('PROPERTI', 'BACKLOG', 'Pendapatan di Muka / Backlog', 'Rp miliar', T, "Penjualan terkontrak yang belum diakui; visibilitas pendapatan ke depan."),
    ('PROPERTI', 'RECURRING_INCOME_PERSEN', 'Porsi Pendapatan Berulang', '%', T, "Sewa mal, hotel, gedung terhadap total pendapatan; lebih stabil."),
    ('PROPERTI', 'NAV_PER_SAHAM', 'NAV per Saham', 'Rp', T, "Net asset value per saham (setelah revaluasi aset)."),
    ('PROPERTI', 'DISKON_NAV', 'Diskon terhadap NAV', '%', N, "Selisih harga saham dengan NAV; diskon besar bisa berarti murah atau berisiko."),
    ('PROPERTI', 'OKUPANSI', 'Okupansi / Tingkat Hunian', '%', T, "Tingkat hunian aset sewa."),

    # ---- Energi, utilitas, infrastruktur ----
    ('ENERGI_INFRA', 'KAPASITAS_TERPASANG_MW', 'Kapasitas Terpasang', 'MW', T, "Kapasitas pembangkit terpasang."),
    ('ENERGI_INFRA', 'CAPACITY_FACTOR', 'Capacity Factor', '%', T, "Produksi aktual / produksi maksimum."),
    ('ENERGI_INFRA', 'PRODUKSI_LISTRIK_GWH', 'Produksi Listrik', 'GWh', T, "Produksi energi pada periode."),
    ('ENERGI_INFRA', 'LALU_LINTAS_HARIAN', 'Lalu Lintas Harian Rata-rata', 'kendaraan/hari', T, "Untuk jalan tol dan infrastruktur berbasis volume."),
    ('ENERGI_INFRA', 'SISA_KONSESI', 'Sisa Masa Konsesi', 'tahun', N, "Umur arus kas tersisa; kritis untuk valuasi."),
    ('ENERGI_INFRA', 'TARIF_RATA2', 'Tarif Rata-rata', 'Rp/unit', T, "Tarif jual rata-rata (kWh, kendaraan, dll)."),

    # ---- Telekomunikasi & teknologi ----
    ('TELKO_TEKNOLOGI', 'ARPU', 'ARPU', 'Rp/bulan', T, "Pendapatan rata-rata per pengguna."),
    ('TELKO_TEKNOLOGI', 'JUMLAH_PELANGGAN', 'Jumlah Pelanggan / Pengguna', 'juta', T, "Basis pelanggan."),
    ('TELKO_TEKNOLOGI', 'CHURN', 'Churn Rate', '%/bulan', R, "Persentase pelanggan yang berhenti."),
    ('TELKO_TEKNOLOGI', 'JUMLAH_MENARA', 'Jumlah Menara / Site', 'unit', T, "Skala infrastruktur."),
    ('TELKO_TEKNOLOGI', 'TENANCY_RATIO', 'Tenancy Ratio', 'kali', T, "Jumlah penyewa per menara; operating leverage perusahaan menara."),
    ('TELKO_TEKNOLOGI', 'GMV', 'Gross Merchandise Value', 'Rp miliar', T, "Nilai transaksi platform."),
    ('TELKO_TEKNOLOGI', 'TAKE_RATE', 'Take Rate', '%', T, "Pendapatan / GMV."),

    # ---- Kesehatan ----
    ('KESEHATAN', 'OKUPANSI_BED', 'Bed Occupancy Rate', '%', T, "Tingkat hunian tempat tidur."),
    ('KESEHATAN', 'JUMLAH_BED', 'Jumlah Tempat Tidur', 'unit', T, "Kapasitas rawat inap."),
    ('KESEHATAN', 'ALOS', 'Average Length of Stay', 'hari', N, "Rata-rata lama rawat."),
    ('KESEHATAN', 'PENDAPATAN_PER_PASIEN', 'Pendapatan per Pasien', 'Rp', T, "Intensitas pendapatan per kunjungan/rawat."),

    # ---- Logistik & transportasi ----
    ('LOGISTIK', 'JUMLAH_ARMADA', 'Jumlah Armada', 'unit', T, "Kapasitas angkut."),
    ('LOGISTIK', 'UTILISASI_ARMADA', 'Utilisasi Armada', '%', T, "Porsi armada yang beroperasi menghasilkan pendapatan."),
    ('LOGISTIK', 'VOLUME_ANGKUT', 'Volume Angkut', 'ton/penumpang', T, "Volume yang diangkut pada periode."),
    ('LOGISTIK', 'YIELD_TARIF', 'Yield Tarif', 'Rp/unit-km', T, "Pendapatan per unit angkut per jarak."),

    # ---- Jasa lainnya (termasuk konstruksi) ----
    ('JASA', 'ORDER_BOOK', 'Order Book / Backlog Kontrak', 'Rp miliar', T, "Nilai kontrak yang belum dikerjakan; visibilitas pendapatan."),
    ('JASA', 'KONTRAK_BARU', 'Kontrak Baru', 'Rp miliar', T, "Perolehan kontrak pada periode."),
    ('JASA', 'BOOK_TO_BILL', 'Book-to-Bill Ratio', 'kali', T, "Kontrak baru / pendapatan; > 1 berarti backlog bertambah."),

    # ---- Perbankan (di luar rasio inti yang sudah ada di LaporanPerbankan) ----
    ('PERBANKAN', 'LOAN_AT_RISK', 'Loan at Risk', '%', R, "Kredit NPL + dalam pengawasan khusus + restrukturisasi; lebih luas dari NPL."),
    ('PERBANKAN', 'PORSI_KREDIT_UMKM', 'Porsi Kredit UMKM', '%', N, "Komposisi portofolio; UMKM yield tinggi tetapi risiko lebih besar."),
    ('PERBANKAN', 'JUMLAH_NASABAH_DIGITAL', 'Nasabah Digital', 'juta', T, "Basis pengguna kanal digital."),
    ('PERBANKAN', 'JUMLAH_CABANG', 'Jumlah Kantor Cabang', 'unit', N, "Jaringan fisik."),

    # ---- Asuransi ----
    ('ASURANSI', 'APE', 'Annualized Premium Equivalent', 'Rp miliar', T, "Ukuran penjualan baru asuransi jiwa."),
    ('ASURANSI', 'VNB', 'Value of New Business', 'Rp miliar', T, "Nilai bisnis baru yang dibukukan."),
    ('ASURANSI', 'EMBEDDED_VALUE', 'Embedded Value', 'Rp miliar', T, "Nilai portofolio polis berjalan + modal; dasar valuasi asuransi jiwa."),

    # ---- Pembiayaan ----
    ('PEMBIAYAAN', 'PORSI_PEMBIAYAAN_MOTOR', 'Porsi Pembiayaan Roda Dua', '%', N, "Komposisi portofolio; yield tinggi, risiko kredit berbeda."),
    ('PEMBIAYAAN', 'NET_INTEREST_SPREAD', 'Net Interest Spread', '%', T, "Yield pembiayaan dikurangi biaya dana."),

    # ---- Sekuritas & jasa keuangan lain ----
    ('SEKURITAS', 'NILAI_TRANSAKSI_HARIAN', 'Rata-rata Nilai Transaksi Harian', 'Rp miliar', T, "Aktivitas perdagangan nasabah."),
    ('SEKURITAS', 'PANGSA_PASAR', 'Pangsa Pasar Transaksi', '%', T, "Porsi terhadap total transaksi bursa."),
    ('SEKURITAS', 'JUMLAH_NASABAH', 'Jumlah Nasabah', 'ribu', T, "Basis nasabah."),
]


def muat_kpi_awal():
    """Isi/perbarui katalog KPI. Mengembalikan (dibuat, diperbarui)."""
    from ..models import DefinisiKPI  # impor di dalam fungsi agar modul ini bisa dibaca tanpa Django siap

    dibuat = diperbarui = 0
    for kelompok, kode, nama, satuan, arah, deskripsi in KPI_AWAL:
        _, baru = DefinisiKPI.objects.update_or_create(
            kode=kode,
            defaults={'kelompok_usaha': kelompok, 'nama': nama, 'satuan': satuan,
                      'arah_baik': arah, 'deskripsi': deskripsi, 'is_aktif': True},
        )
        dibuat += baru
        diperbarui += (not baru)
    return dibuat, diperbarui