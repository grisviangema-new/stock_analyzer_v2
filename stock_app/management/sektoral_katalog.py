"""Katalog laporan sektoral: kolom tiap tabel, pengelompokan tampilan, dan rasio turunannya.

Modul murni (tanpa Django). Dipakai untuk (1) membangkitkan kelas model & migrasi (stock_app/management/alat_cek/buat_model_sektoral.py),
(2) membangun respons API `/api/emiten/<KODE>/sektoral/`, dan (3) uji logika.

Jenis kolom:  'angka'  = bilangan bebas bersatuan (ton, ha, unit, USD/ton ...), disimpan apa adanya
              'persen' = persentase 0-100
              'uang'   = nominal dalam MATA UANG & SKALA laporan induk (sama dengan laba rugi/neraca laporan itu)

`konteks` rasio turunan (satuan penuh mata uang laporan): pendapatan, cogs, laba_kotor, laba_usaha, ebitda, laba_bersih,
persediaan, bulan (jumlah bulan periode, laporan IDX kumulatif), ann (= 12 / bulan).
"""

# kunci, label, jenis, satuan(keterangan)
F = lambda kunci, label, jenis, satuan='': (kunci, label, jenis, satuan)    # noqa: E731


def _b(a, b):
    if a is None or b is None or b == 0:
        return None
    return a / b


def _k(*xs):
    r = 1.0
    for x in xs:
        if x is None:
            return None
        r *= x
    return r


def _pct(a, b):
    r = _b(a, b)
    return None if r is None else r * 100


# ---------------------------------------------------------------- sektor non-keuangan
SEKTOR = {
    'PERTAMBANGAN': {
        'model': 'LaporanPertambangan', 'related': 'laporan_pertambangan', 'slug': 'laporan-pertambangan',
        'judul': 'Laporan Pertambangan & Energi Primer', 'jenis_contoh': 'batubara, migas, logam, mineral',
        'grup': [
            ('Produksi & penjualan', [
                F('produksi_volume', 'Produksi', 'angka', 'juta ton'),
                F('volume_penjualan', 'Volume penjualan', 'angka', 'juta ton'),
                F('porsi_ekspor', 'Porsi ekspor terhadap penjualan', 'persen', '%'),
                F('porsi_dmo', 'Porsi penjualan domestik (DMO)', 'persen', '%'),
            ]),
            ('Harga & biaya per ton', [
                F('asp', 'Harga jual rata-rata (ASP)', 'angka', 'USD/ton'),
                F('cash_cost', 'Cash cost', 'angka', 'USD/ton'),
                F('stripping_ratio', 'Stripping ratio', 'angka', 'x (bcm/ton)'),
                F('royalti', 'Royalti & iuran pemerintah', 'uang', 'nominal laporan'),
            ]),
            ('Cadangan & investasi', [
                F('cadangan_terbukti', 'Cadangan terbukti & terkira', 'angka', 'juta ton'),
                F('sumber_daya', 'Sumber daya (resources)', 'angka', 'juta ton'),
                F('capex_ekspansi', 'Belanja modal ekspansi', 'uang', 'nominal laporan'),
            ]),
        ],
        'turunan': [
            ('margin_per_ton', 'Margin per ton (ASP - cash cost)', 'USD/ton', 'tinggi', 'Selisih harga jual rata-rata dan cash cost. Makin lebar, makin tahan terhadap penurunan harga komoditas.',
             lambda v, k: None if v.get('asp') is None or v.get('cash_cost') is None else v['asp'] - v['cash_cost']),
            ('margin_persen', 'Margin cash (terhadap ASP)', '%', 'tinggi', '(ASP - cash cost) / ASP.',
             lambda v, k: _pct(None if v.get('asp') is None or v.get('cash_cost') is None else v['asp'] - v['cash_cost'], v.get('asp'))),
            ('sell_through', 'Penjualan / produksi', '%', 'netral', 'Di atas 100% berarti menjual dari stok; jauh di bawah 100% berarti stok menumpuk.',
             lambda v, k: _pct(v.get('volume_penjualan'), v.get('produksi_volume'))),
            ('umur_cadangan', 'Umur cadangan', 'tahun', 'tinggi', 'Cadangan / produksi disetahunkan. Di bawah 10 tahun perlu dicermati.',
             lambda v, k: _b(v.get('cadangan_terbukti'), _k(v.get('produksi_volume'), k.get('ann')))),
            ('royalti_persen', 'Royalti terhadap pendapatan', '%', 'rendah', 'Beban royalti & iuran / pendapatan.',
             lambda v, k: _pct(v.get('royalti'), k.get('pendapatan'))),
            ('ebitda_per_ton', 'EBITDA per ton', 'mata uang laporan/ton', 'tinggi', 'EBITDA laporan / volume penjualan.',
             lambda v, k: _b(k.get('ebitda'), _k(v.get('volume_penjualan'), 1e6))),
        ],
    },
    'PERKEBUNAN': {
        'model': 'LaporanPerkebunan', 'related': 'laporan_perkebunan', 'slug': 'laporan-perkebunan',
        'judul': 'Laporan Perkebunan & Agrikultur', 'jenis_contoh': 'kelapa sawit, karet, tebu, unggas, perikanan',
        'grup': [
            ('Lahan', [
                F('luas_tm', 'Luas tanaman menghasilkan (TM)', 'angka', 'ha'),
                F('luas_tbm', 'Luas tanaman belum menghasilkan (TBM)', 'angka', 'ha'),
                F('umur_rata', 'Umur rata-rata tanaman', 'angka', 'tahun'),
            ]),
            ('Produksi', [
                F('produksi_tbs', 'Produksi TBS (inti + plasma)', 'angka', 'ton'),
                F('produksi_cpo', 'Produksi CPO', 'angka', 'ton'),
                F('produksi_pk', 'Produksi palm kernel (PK)', 'angka', 'ton'),
            ]),
            ('Penjualan & harga', [
                F('volume_cpo', 'Volume penjualan CPO', 'angka', 'ton'),
                F('asp_cpo', 'Harga jual rata-rata CPO', 'angka', 'Rp/kg'),
                F('cash_cost_cpo', 'Cash cost CPO', 'angka', 'Rp/kg'),
                F('porsi_ekspor', 'Porsi ekspor', 'persen', '%'),
            ]),
            ('Biaya', [
                F('biaya_pupuk', 'Biaya pupuk', 'uang', 'nominal laporan'),
            ]),
        ],
        'turunan': [
            ('yield_tbs', 'Yield TBS per hektare (setahun)', 'ton/ha', 'tinggi', 'Produksi TBS disetahunkan / luas TM. Sawit yang baik sekitar 20-25 ton/ha.',
             lambda v, k: _b(_k(v.get('produksi_tbs'), k.get('ann')), v.get('luas_tm'))),
            ('oer', 'Rendemen minyak (OER)', '%', 'tinggi', 'Produksi CPO / produksi TBS.',
             lambda v, k: _pct(v.get('produksi_cpo'), v.get('produksi_tbs'))),
            ('ker', 'Rendemen inti (KER)', '%', 'tinggi', 'Produksi PK / produksi TBS.',
             lambda v, k: _pct(v.get('produksi_pk'), v.get('produksi_tbs'))),
            ('margin_per_kg', 'Margin per kg CPO', 'Rp/kg', 'tinggi', 'Harga jual rata-rata - cash cost.',
             lambda v, k: None if v.get('asp_cpo') is None or v.get('cash_cost_cpo') is None else v['asp_cpo'] - v['cash_cost_cpo']),
            ('porsi_tm', 'Porsi tanaman menghasilkan', '%', 'tinggi', 'TM / (TM + TBM). Rendah berarti banyak tanaman muda yang belum produktif.',
             lambda v, k: _pct(v.get('luas_tm'), None if v.get('luas_tm') is None or v.get('luas_tbm') is None else v['luas_tm'] + v['luas_tbm'])),
            ('sell_through', 'Penjualan / produksi CPO', '%', 'netral', 'Di atas 100% berarti menjual dari stok.',
             lambda v, k: _pct(v.get('volume_cpo'), v.get('produksi_cpo'))),
            ('pupuk_persen_cogs', 'Biaya pupuk terhadap beban pokok', '%', 'rendah', 'Pupuk biasanya komponen biaya terbesar kebun.',
             lambda v, k: _pct(v.get('biaya_pupuk'), k.get('cogs'))),
        ],
    },
    'PROPERTI': {
        'model': 'LaporanProperti', 'related': 'laporan_properti', 'slug': 'laporan-properti',
        'judul': 'Laporan Properti & Real Estate', 'jenis_contoh': 'pengembang, mal, perkantoran, hotel, kawasan industri',
        'grup': [
            ('Prapenjualan', [
                F('marketing_sales', 'Marketing sales (prapenjualan) kumulatif', 'uang', 'nominal laporan'),
                F('target_marketing_sales', 'Target marketing sales setahun', 'uang', 'nominal laporan'),
                F('unit_terjual', 'Unit terjual', 'angka', 'unit'),
                F('backlog', 'Backlog (prapenjualan belum diakui)', 'uang', 'nominal laporan'),
                F('peluncuran_proyek', 'Proyek diluncurkan', 'angka', 'proyek'),
            ]),
            ('Pendapatan', [
                F('pendapatan_pengembangan', 'Pendapatan pengembangan (penjualan properti)', 'uang', 'nominal laporan'),
                F('pendapatan_berulang', 'Pendapatan berulang (sewa, hotel, pengelolaan)', 'uang', 'nominal laporan'),
                F('okupansi', 'Okupansi aset sewa', 'persen', '%'),
            ]),
            ('Aset', [
                F('land_bank', 'Land bank', 'angka', 'ha'),
                F('nav_per_saham', 'Net asset value per saham', 'angka', 'Rp/saham'),
            ]),
        ],
        'turunan': [
            ('pencapaian_target', 'Pencapaian target marketing sales', '%', 'tinggi', 'Marketing sales kumulatif / target setahun. Bandingkan dengan jumlah bulan yang sudah berjalan.',
             lambda v, k: _pct(v.get('marketing_sales'), v.get('target_marketing_sales'))),
            ('harga_rata_unit', 'Nilai rata-rata per unit terjual', 'mata uang laporan/unit', 'netral', 'Marketing sales / unit terjual.',
             lambda v, k: _b(v.get('marketing_sales'), v.get('unit_terjual'))),
            ('porsi_berulang', 'Porsi pendapatan berulang', '%', 'tinggi', 'Pendapatan berulang / (pengembangan + berulang). Makin tinggi makin stabil.',
             lambda v, k: _pct(v.get('pendapatan_berulang'), None if v.get('pendapatan_berulang') is None or v.get('pendapatan_pengembangan') is None else v['pendapatan_berulang'] + v['pendapatan_pengembangan'])),
            ('cakupan_backlog', 'Cakupan backlog', 'x pendapatan setahun', 'tinggi', 'Backlog / pendapatan disetahunkan. Menunjukkan visibilitas pendapatan ke depan.',
             lambda v, k: _b(v.get('backlog'), _k(k.get('pendapatan'), k.get('ann')))),
            ('rasio_ms_pendapatan', 'Marketing sales / pendapatan', 'x', 'netral', 'Di atas 1x berarti prapenjualan lebih besar daripada yang diakui, backlog bertambah.',
             lambda v, k: _b(v.get('marketing_sales'), k.get('pendapatan'))),
        ],
    },
    'RETAIL': {
        'model': 'LaporanRetail', 'related': 'laporan_retail', 'slug': 'laporan-retail',
        'judul': 'Laporan Retail & Barang Konsumen', 'jenis_contoh': 'minimarket, department store, ritel khusus, distributor',
        'grup': [
            ('Jaringan gerai', [
                F('jumlah_gerai', 'Jumlah gerai akhir periode', 'angka', 'gerai'),
                F('gerai_dibuka', 'Gerai dibuka pada periode', 'angka', 'gerai'),
                F('gerai_ditutup', 'Gerai ditutup pada periode', 'angka', 'gerai'),
                F('luas_penjualan', 'Luas area penjualan', 'angka', 'm2'),
            ]),
            ('Kinerja penjualan', [
                F('sssg', 'Pertumbuhan penjualan gerai yang sama (SSSG)', 'persen', '%'),
                F('transaksi', 'Jumlah transaksi', 'angka', 'juta transaksi'),
                F('penjualan_online', 'Penjualan online', 'uang', 'nominal laporan'),
            ]),
        ],
        'turunan': [
            ('gerai_bersih', 'Pertambahan gerai bersih', 'gerai', 'tinggi', 'Dibuka - ditutup.',
             lambda v, k: None if v.get('gerai_dibuka') is None or v.get('gerai_ditutup') is None else v['gerai_dibuka'] - v['gerai_ditutup']),
            ('penjualan_per_gerai', 'Penjualan per gerai (setahun)', 'mata uang laporan', 'tinggi', 'Pendapatan disetahunkan / jumlah gerai akhir.',
             lambda v, k: _b(_k(k.get('pendapatan'), k.get('ann')), v.get('jumlah_gerai'))),
            ('penjualan_per_m2', 'Penjualan per m2 (setahun)', 'mata uang laporan', 'tinggi', 'Produktivitas ruang jual.',
             lambda v, k: _b(_k(k.get('pendapatan'), k.get('ann')), v.get('luas_penjualan'))),
            ('porsi_online', 'Porsi penjualan online', '%', 'netral', 'Penjualan online / pendapatan.',
             lambda v, k: _pct(v.get('penjualan_online'), k.get('pendapatan'))),
            ('nilai_keranjang', 'Nilai rata-rata per transaksi', 'mata uang laporan', 'tinggi', 'Pendapatan / jumlah transaksi.',
             lambda v, k: _b(k.get('pendapatan'), _k(v.get('transaksi'), 1e6))),
            ('hari_persediaan', 'Hari persediaan', 'hari', 'rendah', 'Persediaan / beban pokok x jumlah hari periode.',
             lambda v, k: _b(_k(k.get('persediaan'), k.get('bulan'), 30), k.get('cogs'))),
        ],
    },
    'MANUFAKTUR': {
        'model': 'LaporanManufaktur', 'related': 'laporan_manufaktur', 'slug': 'laporan-manufaktur',
        'judul': 'Laporan Manufaktur / Produksi', 'jenis_contoh': 'makanan & minuman, kimia, semen, otomotif, barang industri',
        'grup': [
            ('Kapasitas & produksi', [
                F('kapasitas_terpasang', 'Kapasitas terpasang pada periode ini', 'angka', 'satuan produk (ton, unit, dll)'),
                F('produksi', 'Produksi', 'angka', 'satuan produk'),
                F('volume_penjualan', 'Volume penjualan', 'angka', 'satuan produk'),
                F('jumlah_pabrik', 'Jumlah pabrik', 'angka', 'pabrik'),
            ]),
            ('Harga & biaya', [
                F('asp', 'Harga jual rata-rata (ASP)', 'angka', 'mata uang laporan/satuan'),
                F('porsi_ekspor', 'Porsi ekspor', 'persen', '%'),
                F('bahan_baku_persen_cogs', 'Bahan baku terhadap beban pokok', 'persen', '%'),
            ]),
        ],
        'turunan': [
            ('utilisasi', 'Utilisasi pabrik', '%', 'tinggi', 'Produksi / kapasitas terpasang pada periode yang sama. Di bawah 60% biasanya menekan margin.',
             lambda v, k: _pct(v.get('produksi'), v.get('kapasitas_terpasang'))),
            ('sell_through', 'Penjualan / produksi', '%', 'netral', 'Di atas 100% berarti menjual dari stok.',
             lambda v, k: _pct(v.get('volume_penjualan'), v.get('produksi'))),
            ('pendapatan_per_unit', 'Pendapatan per satuan', 'mata uang laporan', 'tinggi', 'Pendapatan / volume penjualan.',
             lambda v, k: _b(k.get('pendapatan'), v.get('volume_penjualan'))),
            ('laba_kotor_per_unit', 'Laba kotor per satuan', 'mata uang laporan', 'tinggi', '(Pendapatan - beban pokok) / volume penjualan.',
             lambda v, k: _b(k.get('laba_kotor'), v.get('volume_penjualan'))),
        ],
    },
    'ENERGI_INFRA': {
        'model': 'LaporanEnergiInfra', 'related': 'laporan_energi_infra', 'slug': 'laporan-energi-infra',
        'judul': 'Laporan Utilitas, Energi & Infrastruktur', 'jenis_contoh': 'pembangkit listrik, jalan tol, bandara, pelabuhan, gas',
        'grup': [
            ('Kapasitas & produksi', [
                F('kapasitas_mw', 'Kapasitas terpasang', 'angka', 'MW'),
                F('produksi_gwh', 'Produksi listrik', 'angka', 'GWh'),
                F('lalu_lintas_harian', 'Lalu lintas harian rata-rata', 'angka', 'kendaraan/hari'),
            ]),
            ('Kontrak & konsesi', [
                F('sisa_konsesi', 'Sisa masa konsesi / PPA', 'angka', 'tahun'),
                F('tarif_rata2', 'Tarif rata-rata', 'angka', 'mata uang/satuan'),
                F('porsi_kontrak_jangka_panjang', 'Porsi pendapatan dari kontrak jangka panjang', 'persen', '%'),
            ]),
        ],
        'turunan': [
            ('capacity_factor', 'Capacity factor', '%', 'tinggi', 'Produksi aktual / produksi maksimum teoretis (MW x jam periode).',
             lambda v, k: _pct(_k(v.get('produksi_gwh'), 1000), _k(v.get('kapasitas_mw'), k.get('bulan'), 30, 24))),
            ('pendapatan_per_mwh', 'Pendapatan per MWh', 'mata uang laporan', 'tinggi', 'Pendapatan / produksi listrik.',
             lambda v, k: _b(k.get('pendapatan'), _k(v.get('produksi_gwh'), 1000))),
            ('ebitda_per_mwh', 'EBITDA per MWh', 'mata uang laporan', 'tinggi', 'EBITDA / produksi listrik.',
             lambda v, k: _b(k.get('ebitda'), _k(v.get('produksi_gwh'), 1000))),
        ],
    },
    'TELKO_TEKNOLOGI': {
        'model': 'LaporanTelkoTeknologi', 'related': 'laporan_telko_teknologi', 'slug': 'laporan-telko-teknologi',
        'judul': 'Laporan Telekomunikasi & Teknologi', 'jenis_contoh': 'operator seluler, menara, platform digital, jasa TI',
        'grup': [
            ('Basis pengguna', [
                F('jumlah_pelanggan', 'Jumlah pelanggan', 'angka', 'juta'),
                F('pengguna_aktif', 'Pengguna aktif bulanan', 'angka', 'juta'),
                F('churn', 'Churn rata-rata per bulan', 'persen', '%'),
                F('arpu', 'ARPU dilaporkan', 'angka', 'Rp/bulan'),
            ]),
            ('Infrastruktur', [
                F('jumlah_menara', 'Jumlah menara', 'angka', 'menara'),
                F('jumlah_penyewa', 'Jumlah penyewa (tenant)', 'angka', 'tenant'),
                F('trafik_data', 'Trafik data', 'angka', 'PB'),
            ]),
            ('Platform', [
                F('gmv', 'Nilai transaksi bruto (GMV)', 'uang', 'nominal laporan'),
            ]),
        ],
        'turunan': [
            ('tenancy_ratio', 'Tenancy ratio', 'x', 'tinggi', 'Jumlah penyewa / jumlah menara.',
             lambda v, k: _b(v.get('jumlah_penyewa'), v.get('jumlah_menara'))),
            ('take_rate', 'Take rate', '%', 'tinggi', 'Pendapatan / GMV.',
             lambda v, k: _pct(k.get('pendapatan'), v.get('gmv'))),
            ('arpu_hitung', 'ARPU hitung (pendapatan / pelanggan / bulan)', 'mata uang laporan/bulan', 'tinggi', 'Pendapatan / jumlah pelanggan / jumlah bulan.',
             lambda v, k: _b(k.get('pendapatan'), _k(v.get('jumlah_pelanggan'), 1e6, k.get('bulan')))),
            ('pendapatan_per_pengguna', 'Pendapatan per pengguna aktif', 'mata uang laporan', 'tinggi', 'Pendapatan / pengguna aktif bulanan.',
             lambda v, k: _b(k.get('pendapatan'), _k(v.get('pengguna_aktif'), 1e6))),
        ],
    },
    'KESEHATAN': {
        'model': 'LaporanKesehatan', 'related': 'laporan_kesehatan', 'slug': 'laporan-kesehatan',
        'judul': 'Laporan Kesehatan', 'jenis_contoh': 'rumah sakit, klinik, laboratorium',
        'grup': [
            ('Kapasitas', [
                F('jumlah_rs', 'Jumlah rumah sakit / fasilitas', 'angka', 'unit'),
                F('jumlah_bed', 'Jumlah tempat tidur', 'angka', 'bed'),
                F('okupansi_bed', 'Okupansi tempat tidur (BOR)', 'persen', '%'),
                F('alos', 'Lama rawat rata-rata (ALOS)', 'angka', 'hari'),
            ]),
            ('Volume pasien', [
                F('pasien_rawat_inap', 'Pasien rawat inap', 'angka', 'pasien'),
                F('pasien_rawat_jalan', 'Pasien rawat jalan', 'angka', 'pasien'),
                F('porsi_bpjs', 'Porsi pendapatan dari BPJS', 'persen', '%'),
            ]),
        ],
        'turunan': [
            ('pendapatan_per_bed', 'Pendapatan per bed (setahun)', 'mata uang laporan', 'tinggi', 'Pendapatan disetahunkan / jumlah bed.',
             lambda v, k: _b(_k(k.get('pendapatan'), k.get('ann')), v.get('jumlah_bed'))),
            ('pendapatan_per_pasien', 'Pendapatan per pasien', 'mata uang laporan', 'tinggi', 'Pendapatan / (rawat inap + rawat jalan).',
             lambda v, k: _b(k.get('pendapatan'), None if v.get('pasien_rawat_inap') is None or v.get('pasien_rawat_jalan') is None else v['pasien_rawat_inap'] + v['pasien_rawat_jalan'])),
            ('bto', 'Perputaran tempat tidur (BTO, setahun)', 'kali', 'tinggi', 'Pasien rawat inap disetahunkan / jumlah bed.',
             lambda v, k: _b(_k(v.get('pasien_rawat_inap'), k.get('ann')), v.get('jumlah_bed'))),
        ],
    },
    'LOGISTIK': {
        'model': 'LaporanLogistik', 'related': 'laporan_logistik', 'slug': 'laporan-logistik',
        'judul': 'Laporan Transportasi & Logistik', 'jenis_contoh': 'pelayaran, kapal, penerbangan, trucking, kurir',
        'grup': [
            ('Armada', [
                F('jumlah_armada', 'Jumlah armada', 'angka', 'unit (kapal, pesawat, truk)'),
                F('umur_armada', 'Umur rata-rata armada', 'angka', 'tahun'),
                F('utilisasi_armada', 'Utilisasi armada', 'persen', '%'),
                F('load_factor', 'Load factor', 'persen', '%'),
            ]),
            ('Volume & tarif', [
                F('volume_angkut', 'Volume angkutan', 'angka', 'ton / penumpang / TEU'),
                F('yield_tarif', 'Yield / tarif rata-rata', 'angka', 'mata uang/satuan'),
                F('biaya_bahan_bakar', 'Biaya bahan bakar', 'uang', 'nominal laporan'),
            ]),
        ],
        'turunan': [
            ('bbm_persen', 'Bahan bakar terhadap pendapatan', '%', 'rendah', 'Biaya bahan bakar / pendapatan.',
             lambda v, k: _pct(v.get('biaya_bahan_bakar'), k.get('pendapatan'))),
            ('pendapatan_per_armada', 'Pendapatan per armada (setahun)', 'mata uang laporan', 'tinggi', 'Pendapatan disetahunkan / jumlah armada.',
             lambda v, k: _b(_k(k.get('pendapatan'), k.get('ann')), v.get('jumlah_armada'))),
            ('pendapatan_per_volume', 'Pendapatan per satuan angkutan', 'mata uang laporan', 'tinggi', 'Pendapatan / volume angkutan.',
             lambda v, k: _b(k.get('pendapatan'), v.get('volume_angkut'))),
        ],
    },
    'JASA': {
        'model': 'LaporanJasa', 'related': 'laporan_jasa', 'slug': 'laporan-jasa',
        'judul': 'Laporan Jasa (konstruksi, media, pendidikan, dll)', 'jenis_contoh': 'kontraktor, media, pendidikan, pariwisata, jasa profesional',
        'grup': [
            ('Pesanan', [
                F('order_book', 'Order book (kontrak belum diakui)', 'uang', 'nominal laporan'),
                F('kontrak_baru', 'Kontrak baru pada periode', 'uang', 'nominal laporan'),
                F('jumlah_proyek', 'Jumlah proyek berjalan', 'angka', 'proyek'),
            ]),
            ('Kualitas pendapatan', [
                F('pendapatan_berulang_persen', 'Porsi pendapatan berulang', 'persen', '%'),
                F('porsi_pemerintah', 'Porsi pelanggan pemerintah / BUMN', 'persen', '%'),
            ]),
        ],
        'turunan': [
            ('book_to_bill', 'Book-to-bill', 'x', 'tinggi', 'Kontrak baru / pendapatan periode. Di atas 1x berarti order book bertambah.',
             lambda v, k: _b(v.get('kontrak_baru'), k.get('pendapatan'))),
            ('cakupan_order_book', 'Cakupan order book', 'x pendapatan setahun', 'tinggi', 'Order book / pendapatan disetahunkan.',
             lambda v, k: _b(v.get('order_book'), _k(k.get('pendapatan'), k.get('ann')))),
        ],
    },
    'SEKURITAS': {
        'model': 'LaporanSekuritas', 'related': 'laporan_sekuritas', 'slug': 'laporan-sekuritas',
        'judul': 'Laporan Sekuritas & Jasa Keuangan Lainnya', 'jenis_contoh': 'perusahaan efek, manajer investasi, bursa',
        'grup': [
            ('Operasional', [
                F('nilai_transaksi_harian', 'Nilai transaksi harian rata-rata', 'uang', 'nominal laporan'),
                F('pangsa_pasar', 'Pangsa pasar transaksi', 'persen', '%'),
                F('jumlah_nasabah', 'Jumlah nasabah', 'angka', 'nasabah'),
                F('aum', 'Dana kelolaan (AUM)', 'uang', 'nominal laporan'),
            ]),
            ('Pendapatan', [
                F('pendapatan_komisi', 'Pendapatan komisi perantara', 'uang', 'nominal laporan'),
                F('pendapatan_penjaminan', 'Pendapatan penjaminan emisi & penasihat', 'uang', 'nominal laporan'),
            ]),
        ],
        'turunan': [
            ('porsi_komisi', 'Porsi komisi terhadap pendapatan', '%', 'netral', 'Pendapatan komisi / total pendapatan. Tinggi berarti sensitif terhadap volume bursa.',
             lambda v, k: _pct(v.get('pendapatan_komisi'), k.get('pendapatan'))),
            ('pendapatan_per_nasabah', 'Pendapatan per nasabah', 'mata uang laporan', 'tinggi', 'Pendapatan / jumlah nasabah.',
             lambda v, k: _b(k.get('pendapatan'), v.get('jumlah_nasabah'))),
        ],
    },
}

# ---------------------------------------------------------------- sektor keuangan (tabel sudah ada)
# Angka diambil dari field & property model yang ada; turunan = property model (nama sama dengan kunci).
KEUANGAN = {
    'PERBANKAN': {
        'related': 'laporan_perbankan', 'slug': 'laporan-perbankan', 'judul': 'Laporan Perbankan',
        'grup': [
            ('Laba rugi', [
                F('pendapatan_bunga', 'Pendapatan bunga', 'uang'), F('beban_bunga', 'Beban bunga', 'uang'),
                F('pendapatan_non_bunga', 'Pendapatan selain bunga', 'uang'), F('beban_ckpn', 'Beban kerugian kredit (CKPN)', 'uang'),
                F('beban_operasional_lainnya', 'Beban operasional lainnya', 'uang'), F('laba_sebelum_pajak', 'Laba sebelum pajak', 'uang'),
                F('laba_bersih', 'Laba bersih', 'uang'),
            ]),
            ('Neraca', [
                F('kredit_diberikan', 'Kredit diberikan (bruto)', 'uang'), F('kredit_bermasalah', 'Kredit bermasalah (NPL)', 'uang'),
                F('cadangan_kerugian_kredit', 'Cadangan kerugian kredit', 'uang'), F('giro', 'Giro', 'uang'),
                F('tabungan', 'Tabungan', 'uang'), F('deposito', 'Deposito', 'uang'),
                F('dana_pihak_ketiga', 'Dana pihak ketiga (DPK)', 'uang'), F('total_aset', 'Total aset', 'uang'),
                F('total_ekuitas', 'Total ekuitas', 'uang'),
            ]),
            ('Rasio dilaporkan', [
                F('nim_persen', 'NIM', 'persen', '%'), F('car_persen', 'CAR / KPMM', 'persen', '%'),
                F('npl_net_persen', 'NPL net', 'persen', '%'), F('bopo_persen', 'BOPO', 'persen', '%'),
            ]),
        ],
        'turunan': [
            ('npl_gross_persen', 'NPL gross', '%', 'rendah', 'Kredit bermasalah / total kredit.'),
            ('coverage_persen', 'Coverage ratio', '%', 'tinggi', 'Cadangan kerugian kredit / kredit bermasalah.'),
            ('ldr_persen', 'LDR', '%', 'netral', 'Kredit / DPK. Sehat sekitar 80-92%.'),
            ('casa_persen', 'CASA', '%', 'tinggi', '(Giro + tabungan) / DPK. Makin tinggi, biaya dana makin murah.'),
            ('cost_to_income_persen', 'Cost to income', '%', 'rendah', 'Beban operasional / pendapatan operasional.'),
            ('cost_of_credit_persen', 'Cost of credit', '%', 'rendah', 'CKPN disetahunkan / kredit.'),
            ('fee_based_income_persen', 'Fee based income', '%', 'tinggi', 'Pendapatan selain bunga / pendapatan operasional.'),
        ],
    },
    'ASURANSI': {
        'related': 'laporan_asuransi', 'slug': 'laporan-asuransi', 'judul': 'Laporan Asuransi',
        'grup': [
            ('Laba rugi', [
                F('premi_bruto', 'Premi bruto', 'uang'), F('premi_neto', 'Pendapatan premi neto', 'uang'),
                F('hasil_investasi', 'Hasil investasi', 'uang'), F('beban_klaim_neto', 'Beban klaim neto', 'uang'),
                F('beban_akuisisi', 'Beban akuisisi / komisi', 'uang'), F('beban_usaha', 'Beban usaha', 'uang'),
                F('laba_underwriting', 'Laba underwriting', 'uang'), F('laba_sebelum_pajak', 'Laba sebelum pajak', 'uang'),
                F('laba_bersih', 'Laba bersih', 'uang'),
            ]),
            ('Neraca', [
                F('total_investasi', 'Total investasi', 'uang'), F('total_aset', 'Total aset', 'uang'),
                F('liabilitas_teknis', 'Liabilitas teknis', 'uang'), F('total_ekuitas', 'Total ekuitas', 'uang'),
                F('rbc_persen', 'RBC / solvabilitas (min. 120%)', 'persen', '%'),
            ]),
        ],
        'turunan': [
            ('loss_ratio_persen', 'Loss ratio', '%', 'rendah', 'Beban klaim neto / premi neto.'),
            ('expense_ratio_persen', 'Expense ratio', '%', 'rendah', '(Beban akuisisi + usaha) / premi neto.'),
            ('combined_ratio_persen', 'Combined ratio', '%', 'rendah', 'Loss ratio + expense ratio. Di bawah 100% berarti untung dari underwriting.'),
            ('retensi_premi_persen', 'Retensi premi', '%', 'netral', 'Premi neto / premi bruto.'),
            ('yield_investasi_persen', 'Yield investasi', '%', 'tinggi', 'Hasil investasi disetahunkan / total investasi.'),
        ],
    },
    'PEMBIAYAAN': {
        'related': 'laporan_pembiayaan', 'slug': 'laporan-pembiayaan', 'judul': 'Laporan Pembiayaan / Multifinance',
        'grup': [
            ('Laba rugi', [
                F('pendapatan_pembiayaan', 'Pendapatan pembiayaan', 'uang'), F('beban_bunga', 'Beban bunga / pendanaan', 'uang'),
                F('pendapatan_pembiayaan_bersih', 'Pendapatan pembiayaan bersih', 'uang'), F('beban_provisi', 'Beban provisi kredit', 'uang'),
                F('beban_operasional', 'Beban operasional', 'uang'), F('laba_sebelum_pajak', 'Laba sebelum pajak', 'uang'),
                F('laba_bersih', 'Laba bersih', 'uang'),
            ]),
            ('Neraca', [
                F('piutang_pembiayaan', 'Piutang pembiayaan (bruto)', 'uang'), F('piutang_bermasalah', 'Piutang bermasalah (NPF)', 'uang'),
                F('cadangan_kerugian', 'Cadangan kerugian', 'uang'), F('pinjaman_diterima', 'Pinjaman diterima', 'uang'),
                F('total_aset', 'Total aset', 'uang'), F('total_ekuitas', 'Total ekuitas', 'uang'),
                F('pembiayaan_baru', 'Pembiayaan baru (new booking)', 'uang'),
            ]),
        ],
        'turunan': [
            ('npf_persen', 'NPF', '%', 'rendah', 'Piutang bermasalah / piutang pembiayaan.'),
            ('coverage_persen', 'Coverage ratio', '%', 'tinggi', 'Cadangan kerugian / piutang bermasalah.'),
            ('der', 'DER', 'x', 'rendah', 'Pinjaman diterima / ekuitas.'),
            ('nim_persen', 'NIM', '%', 'tinggi', 'Pendapatan pembiayaan bersih disetahunkan / piutang.'),
            ('cost_of_credit_persen', 'Cost of credit', '%', 'rendah', 'Provisi disetahunkan / piutang.'),
            ('opex_ratio_persen', 'Rasio beban operasional', '%', 'rendah', 'Beban operasional / pendapatan pembiayaan.'),
        ],
    },
}


def semua_kolom(kelompok):
    """Daftar datar kolom (kunci, label, jenis, satuan) sebuah sektor non-keuangan."""
    return [f for _, daftar in SEKTOR[kelompok]['grup'] for f in daftar]


def hitung_turunan(kelompok, nilai, konteks):
    """Rasio turunan sektor non-keuangan. `nilai` {kunci: float|None} (uang sudah dalam satuan penuh)."""
    out = {}
    for kunci, _l, _s, _a, _p, fn in SEKTOR[kelompok]['turunan']:
        try:
            out[kunci] = fn(nilai, konteks)
        except (TypeError, ZeroDivisionError):
            out[kunci] = None
    return out


def konteks_dari_laporan(lr, bulan, persediaan=None):
    """Bangun `konteks` dari angka laba rugi (satuan penuh): dict dengan kunci penjualan, cogs, laba_usaha, penyusutan, laba_bersih."""
    pend = lr.get('penjualan')
    cogs = lr.get('cogs')
    laba_kotor = None if pend is None or cogs is None else pend - cogs
    usaha = lr.get('laba_usaha')
    ebitda = None if usaha is None else usaha + (lr.get('penyusutan_amortisasi') or 0)
    return {'pendapatan': pend, 'cogs': cogs, 'laba_kotor': laba_kotor, 'laba_usaha': usaha, 'ebitda': ebitda,
            'laba_bersih': lr.get('laba_bersih'), 'persediaan': persediaan, 'bulan': bulan,
            'ann': 12 / bulan if bulan else None}
