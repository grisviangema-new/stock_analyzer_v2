"""Menyeragamkan nama sektor & sub-sektor klasifikasi industri ke nama IDX-IC berbahasa Indonesia.

Impor lama menyimpan sektor dengan tiga ejaan (kode "IDXENERGY", Inggris "Energy", Indonesia "Energi") dan
Cheat Sheet menaruh nama industri berbahasa Inggris (mis. "Textiles", "Software") di kolom sub-sektor. Akibatnya
pilihan sektor tampak aneh dan dobel. Modul ini dipakai oleh perintah `rapikan_klasifikasi`, migrasi data
0020 (jalan otomatis lewat `migrate` di mulai.bat/ps1) dan impor Cheat Sheet.

Fungsi `rapikan` menerima kelas model sebagai argumen supaya bisa dipanggil dari migrasi (model historis).
"""
from stock_app.management.cheatsheet_xlsx import SEKTOR_IDX, SEKTOR_INGGRIS

PETA_SEKTOR = {**SEKTOR_IDX, **SEKTOR_INGGRIS}
# Penanda emiten yang sudah keluar bursa (bukan sektor); ditulis dalam bahasa Indonesia.
DELISTING = 'Keluar Bursa (Delisting)'


def _balik(peta):
    """{indonesia: [nama inggris...]} -> {nama inggris: indonesia}"""
    return {eng: ind for ind, daftar in peta.items() for eng in daftar}


# Per sektor: nama sub-sektor / industri / sub-industri IDX-IC berbahasa Inggris -> sub-sektor IDX-IC Indonesia.
# Hanya diterapkan bila sektornya cocok, jadi baris klasifikasi yang salah sektor dibiarkan apa adanya.
SUBSEKTOR_ID = {sektor: _balik(peta) for sektor, peta in {
    'Energi': {
        'Minyak, Gas & Batu Bara': ['Oil, Gas & Coal', 'Oil & Gas', 'Oil & Gas Production & Refinery',
                                    'Oil & Gas Storage & Distribution', 'Oil & Gas Drilling Service',
                                    'Oil, Gas & Coal Equipment & Services', 'Coal', 'Coal Production', 'Coal Distribution'],
        'Energi Alternatif': ['Alternative Energy', 'Alternative Energy Equipment', 'Alternative Fuels'],
    },
    'Barang Baku': {
        'Barang Baku': ['Basic Materials', 'Chemicals', 'Basic Chemicals', 'Specialty Chemicals', 'Agricultural Chemicals',
                        'Construction Materials', 'Containers & Packaging', 'Metals & Minerals', 'Aluminum', 'Copper',
                        'Cooper', 'Gold', 'Iron & Steel', 'Diversified Metals & Minerals', 'Forestry & Paper',
                        'Diversified Forest', 'Paper', 'Timber'],
    },
    'Perindustrian': {
        'Barang Perindustrian': ['Industrial Goods', 'Building Products & Fixtures', 'Electrical Components & Equipment',
                                 'Industrial Machinery & Components', 'Construction Machinery & Heavy Vehicles',
                                 'Aerospace & Defense', 'Machinery', 'Electrical'],
        'Jasa Perindustrian': ['Industrial Services', 'Commercial Services', 'Commercial Printing', 'Office Supplies',
                               'Business Support Services', 'Human Resource & Employment Services',
                               'Research & Consulting Services', 'Diversified Industrial Trading',
                               'Trading Companies & Distributors', 'Professional Services'],
        'Perusahaan Holding Multi Sektor': ['Multi-sector Holdings', 'Multi Sector Holdings'],
    },
    'Barang Konsumen Primer': {
        'Perdagangan Ritel Barang Primer': ['Food & Staples Retailing', 'Food Retail & Distributors',
                                            'Drug Retail & Distributors', 'Supermarkets & Convenience Store'],
        'Makanan & Minuman': ['Food & Beverage', 'Beverages', 'Processed Foods', 'Dairy Products', 'Fish, Meat, & Poultry',
                              'Liquors', 'Soft Drinks', 'Plantations & Crops', 'Agricultural Products'],
        'Rokok': ['Tobacco'],
        'Produk Rumah Tangga Tidak Tahan Lama': ['Nondurable Household Products', 'Personal Care Products',
                                                 'Household Products'],
    },
    'Barang Konsumen Non-Primer': {
        'Otomotif & Komponen Otomotif': ['Automobiles & Components', 'Auto Parts & Equipment', 'Tires', 'Automobiles'],
        'Barang Rumah Tangga': ['Household Goods', 'Home Furnishings', 'Household Appliances', 'Housewares & Specialties'],
        'Barang Rekreasi': ['Leisure Goods', 'Sport Equipment & Hobbies Goods', 'Consumer Electronics'],
        'Pakaian & Barang Mewah': ['Apparel & Luxury Goods', 'Textiles', 'Footwear', 'Clothing, Accessories & Bags'],
        'Jasa Konsumen': ['Consumer Services', 'Tourism & Recreation Services', 'Hotels, Resorts & Cruise Lines',
                          'Restaurants', 'Travel Agencies', 'Recreational & Sports Facilities', 'Education Services',
                          'Consumer Support Services', 'Education & Support Services'],
        'Media & Hiburan': ['Media & Entertainment', 'Media', 'Advertising', 'Broadcasting', 'Cable & Satellite',
                            'Consumer Publishing', 'Entertainment & Movie Production'],
        'Perdagangan Ritel': ['Retailing', 'Apparel & Textile Retail', 'Automotive Retail', 'Consumer Distributors',
                              'Department Stores', 'Electronics Retail', 'Home Improvement Retail'],
    },
    'Kesehatan': {
        'Farmasi & Riset Kesehatan': ['Pharmaceuticals & Health Care Research', 'Pharmaceuticals'],
        'Jasa & Peralatan Kesehatan': ['Healthcare Equipment & Providers', 'Healthcare Providers',
                                       'Healthcare Supplies & Distributions', 'Health Care Equipment & Supplies'],
    },
    'Keuangan': {
        'Bank': ['Banks'],
        'Jasa Pembiayaan': ['Financing Service', 'Consumer Financing', 'Business Financing'],
        'Jasa Investasi': ['Investment Service', 'Investment Banking & Brokerage Services', 'Investment Management'],
        'Asuransi': ['Insurance', 'General Insurance', 'Life Insurance', 'Reinsurance'],
        'Perusahaan Holding & Investasi': ['Holding & Investment Companies', 'Investment Companies', 'Financial Holdings'],
    },
    'Properti & Real Estat': {
        'Properti & Real Estat': ['Properties & Real Estate', 'Real Estate Development & Management', 'Real Estate Services'],
    },
    'Teknologi': {
        'Perangkat Lunak & Jasa TI': ['Software & IT Services', 'Software', 'IT Services & Consulting',
                                      'Online Applications & Services'],
        'Perangkat Keras & Peralatan Teknologi': ['Technology Hardware & Equipment', 'Computer Hardware',
                                                  'Electronic Equipment & Instruments', 'Networking Equipment'],
    },
    'Infrastruktur': {
        'Utilitas': ['Utilities', 'Electric Utilities', 'Gas Utilities', 'Water Utilities'],
        'Telekomunikasi': ['Telecommunication', 'Integrated Telecommunication Service', 'Wired Telecommunication Service',
                           'Wireless Telecommunication Services'],
        'Infrastruktur Transportasi': ['Transport Infrastructure', 'Transportation Infrastructure', 'Airport Operators',
                                       'Highways & Railtracks', 'Marine Ports & Services'],
        'Konstruksi Bangunan': ['Heavy Constructions & Civil Engineering'],
    },
    'Transportasi & Logistik': {
        'Transportasi': ['Transportation', 'Airlines', 'Road Transportation', 'Marine Transportation'],
        'Logistik & Pengantaran': ['Logistics & Deliveries'],
    },
}.items()}


# cadangan untuk klasifikasi lama yang sub-sektornya tercatat di bawah sektor yang keliru
_SUBSEKTOR_SEMUA = {eng: ind for peta in SUBSEKTOR_ID.values() for eng, ind in peta.items()}


def subsektor_id(sektor, subsektor):
    """Nama sub-sektor Indonesia untuk pasangan (sektor Indonesia, sub-sektor apa pun); tidak dikenal -> apa adanya."""
    sektor = PETA_SEKTOR.get(sektor, sektor)
    return SUBSEKTOR_ID.get(sektor, {}).get(subsektor) or _SUBSEKTOR_SEMUA.get(subsektor, subsektor)



# Nama industri / sub-industri IDX-IC berbahasa Inggris -> (industri, sub-industri) Indonesia, mengikuti nama yang
# dipakai profil IDX berbahasa Indonesia. Impor Cheat Sheet menyimpan satu nama Inggris di kedua kolom.
INDUSTRI_ID = {
    'Advertising': ('Media', 'Periklanan'),
    'Agricultural Chemicals': ('Barang Kimia', 'Barang Kimia Pertanian'),
    'Agricultural Products': ('Produk Makanan Pertanian', 'Produk Makanan Pertanian'),
    'Airlines': ('Maskapai Penerbangan', 'Maskapai Penerbangan'),
    'Airport Operators': ('Operator Infrastruktur Transportasi', 'Operator Bandar Udara'),
    'Alternative Energy Equipment': ('Peralatan Energi Alternatif', 'Peralatan Energi Alternatif'),
    'Alternative Fuels': ('Bahan Bakar Alternatif', 'Bahan Bakar Alternatif'),
    'Aluminum': ('Logam & Mineral', 'Alumunium'),
    'Apparel & Textile Retail': ('Ritel Khusus', 'Ritel Pakaian & Tekstil'),
    'Auto Parts & Equipment': ('Komponen Otomotif', 'Suku Cadang Otomotif'),
    'Automotive Retail': ('Ritel Khusus', 'Ritel Otomotif'),
    'Banks': ('Bank', 'Bank'),
    'Basic Chemicals': ('Barang Kimia', 'Barang Kimia Dasar'),
    'Broadcasting': ('Media', 'Penyiaran'),
    'Building Products & Fixtures': ('Produk & Perlengkapan Bangunan', 'Produk & Perlengkapan Bangunan'),
    'Business Support Services': ('Jasa Komersial', 'Jasa Pendukung Bisnis'),
    'Cable & Satellite': ('Media', 'Penyiaran Berbayar'),
    'Clothing, Accessories & Bags': ('Pakaian & Barang Mewah', 'Pakaian, Aksesoris, & Tas'),
    'Coal': ('Batu Bara', 'Batu Bara'),
    'Coal Distribution': ('Batu Bara', 'Distribusi Batu Bara'),
    'Coal Production': ('Batu Bara', 'Produksi Batu Bara'),
    'Commercial Printing': ('Jasa Komersial', 'Percetakan Komersial'),
    'Computer Hardware': ('Perangkat Komputer', 'Perangkat Komputer'),
    'Construction Machinery & Heavy Vehicles': ('Mesin', 'Mesin Konstruksi & Kendaraan Berat'),
    'Construction Materials': ('Material Konstruksi', 'Material Konstruksi'),
    'Consumer Distributors': ('Distributor Barang Konsumen', 'Distributor Barang Konsumen'),
    'Consumer Financing': ('Pembiayaan Konsumen', 'Pembiayaan Konsumen'),
    'Consumer Publishing': ('Media', 'Penerbitan'),
    'Consumer Support Services': ('Pendidikan & Jasa Penunjang', 'Jasa Penunjang Konsumen'),
    'Containers & Packaging': ('Wadah & Kemasan', 'Wadah & Kemasan'),
    'Copper': ('Logam & Mineral', 'Tembaga'),
    'Cooper': ('Logam & Mineral', 'Tembaga'),
    'Dairy Products': ('Makanan Olahan', 'Produk Susu Olahan'),
    'Department Stores': ('Department Store', 'Department Store'),
    'Diversified Forest': ('Perhutanan & Kertas', 'Produk Hutan Lainnya'),
    'Diversified Industrial Trading': ('Perdagangan Aneka Barang Perindustrian', 'Perdagangan Aneka Barang Perindustrian'),
    'Diversified Metals & Minerals': ('Logam & Mineral', 'Logam & Mineral Lainnya'),
    'Drug Retail & Distributors': ('Perdagangan Ritel Barang Primer', 'Ritel & Distributor Obat-obatan'),
    'Education Services': ('Pendidikan & Jasa Penunjang', 'Jasa Pendidikan'),
    'Electric Utilities': ('Utilitas Listrik', 'Utilitas Listrik'),
    'Electrical Components & Equipment': ('Kelistrikan', 'Komponen & Peralatan Kelistrikan'),
    'Electronic Equipment & Instruments': ('Perangkat, Instrumen & Komponen Elektronik', 'Perangkat & Instrumen Elektronik'),
    'Electronics Retail': ('Ritel Khusus', 'Ritel Elektronik'),
    'Entertainment & Movie Production': ('Hiburan & Film', 'Hiburan & Film'),
    'Financial Holdings': ('Perusahaan Holding & Investasi', 'Perusahaan Holding Keuangan'),
    'Fish, Meat, & Poultry': ('Produk Makanan Pertanian', 'Ikan, Daging & Produk Unggas'),
    'Food & Staples Retailing': ('Perdagangan Ritel Barang Primer', 'Perdagangan Ritel Barang Primer'),
    'Food Retail & Distributors': ('Perdagangan Ritel Barang Primer', 'Ritel & Distributor Makanan'),
    'Footwear': ('Pakaian & Barang Mewah', 'Alas Kaki'),
    'Gas Utilities': ('Utilitas Gas', 'Utilitas Gas'),
    'General Insurance': ('Asuransi', 'Asuransi Umum'),
    'Gold': ('Logam & Mineral', 'Emas'),
    'Healthcare Providers': ('Penyedia Jasa Kesehatan', 'Penyedia Jasa Kesehatan'),
    'Healthcare Supplies & Distributions': ('Peralatan & Perlengkapan Kesehatan', 'Penyedia & Distribusi Perlengkapan Kesehatan'),
    'Heavy Constructions & Civil Engineering': ('Konstruksi Bangunan', 'Konstruksi Bangunan'),
    'Highways & Railtracks': ('Operator Infrastruktur Transportasi', 'Operator Jalan Tol & Rel'),
    'Home Furnishings': ('Barang Rumah Tangga', 'Produsen Furnitur Rumah'),
    'Home Improvement Retail': ('Ritel Khusus', 'Ritel Barang Rumah Tangga'),
    'Hotels, Resorts & Cruise Lines': ('Pariwisata & Rekreasi', 'Hotel, Resor & Kapal Pesiar'),
    'Household Appliances': ('Barang Rumah Tangga', 'Peralatan Rumah Tangga'),
    'Housewares & Specialties': ('Barang Rumah Tangga', 'Perlengkapan Rumah Tangga'),
    'Human Resource & Employment Services': ('Jasa Profesional', 'Jasa Personalia'),
    'IT Services & Consulting': ('Jasa & Konsultan TI', 'Jasa & Konsultan TI'),
    'Industrial Machinery & Components': ('Mesin', 'Mesin & Komponen Perindustrian'),
    'Integrated Telecommunication Service': ('Jasa Telekomunikasi', 'Jasa Telekomunikasi Terintegrasi'),
    'Investment Banking & Brokerage Services': ('Jasa Investasi', 'Bank Investasi & Perantara Perdagangan'),
    'Investment Companies': ('Perusahaan Holding & Investasi', 'Perusahaan Investasi'),
    'Investment Management': ('Jasa Investasi', 'Manajemen Investasi'),
    'Iron & Steel': ('Logam & Mineral', 'Baja & Besi'),
    'Life Insurance': ('Asuransi', 'Asuransi Jiwa'),
    'Liquors': ('Minuman', 'Minuman Keras'),
    'Logistics & Deliveries': ('Logistik & Pengantaran', 'Logistik & Pengantaran'),
    'Marine Ports & Services': ('Operator Infrastruktur Transportasi', 'Operator Pelabuhan'),
    'Marine Transportation': ('Transportasi Laut', 'Transportasi Laut'),
    'Multi-sector Holdings': ('Perusahaan Holding Multi-sektor', 'Perusahaan Holding Multi-sektor'),
    'Networking Equipment': ('Peralatan Jaringan', 'Peralatan Jaringan'),
    'Office Supplies': ('Jasa Komersial', 'Peralatan Kantor'),
    'Oil & Gas': ('Minyak & Gas', 'Minyak & Gas'),
    'Oil & Gas Drilling Service': ('Pendukung Minyak, Gas & Batu Bara', 'Jasa Pengeboran Minyak & Gas'),
    'Oil & Gas Production & Refinery': ('Minyak & Gas', 'Produksi & Penyulingan Minyak & Gas'),
    'Oil & Gas Storage & Distribution': ('Minyak & Gas', 'Penyimpanan & Distribusi Minyak & Gas'),
    'Oil, Gas & Coal Equipment & Services': ('Pendukung Minyak, Gas & Batu Bara', 'Jasa & Perlengkapan Minyak, Gas & Batu Bara'),
    'Online Applications & Services': ('Aplikasi & Jasa Internet', 'Aplikasi & Jasa Internet'),
    'Paper': ('Perhutanan & Kertas', 'Kertas'),
    'Personal Care Products': ('Produk Perawatan Tubuh', 'Produk Perawatan Tubuh'),
    'Pharmaceuticals': ('Farmasi', 'Farmasi'),
    'Plantations & Crops': ('Produk Makanan Pertanian', 'Perkebunan & Tanaman Pangan'),
    'Processed Foods': ('Makanan Olahan', 'Makanan Olahan'),
    'Real Estate Development & Management': ('Pengelola & Pengembang Real Estat', 'Pengembang & Operator Real Estat'),
    'Real Estate Services': ('Pengelola & Pengembang Real Estat', 'Jasa Real Estat'),
    'Recreational & Sports Facilities': ('Pariwisata & Rekreasi', 'Fasilitas Rekreasi & Olah Raga'),
    'Reinsurance': ('Asuransi', 'Reasuransi'),
    'Research & Consulting Services': ('Jasa Profesional', 'Jasa Penelitian & Konsultasi'),
    'Restaurants': ('Pariwisata & Rekreasi', 'Rumah Makan'),
    'Road Transportation': ('Pengangkutan Darat Penumpang', 'Transportasi Jalanan'),
    'Soft Drinks': ('Minuman', 'Minuman Ringan'),
    'Software': ('Perangkat Lunak', 'Perangkat Lunak'),
    'Software & IT Services': ('Perangkat Lunak & Jasa TI', 'Perangkat Lunak & Jasa TI'),
    'Specialty Chemicals': ('Barang Kimia', 'Barang Kimia Khusus'),
    'Specialty Retail': ('Ritel Khusus', 'Ritel Khusus'),
    'Sport Equipment & Hobbies Goods': ('Peralatan Olah Raga & Barang Hobi', 'Peralatan Olah Raga & Barang Hobi'),
    'Supermarkets & Convenience Store': ('Perdagangan Ritel Barang Primer', 'Supermarket'),
    'Textiles': ('Pakaian & Barang Mewah', 'Tekstil'),
    'Timber': ('Perhutanan & Kertas', 'Kayu'),
    'Tires': ('Komponen Otomotif', 'Ban'),
    'Tobacco': ('Rokok', 'Rokok'),
    'Travel Agencies': ('Pariwisata & Rekreasi', 'Agen Perjalanan'),
    'Wired Telecommunication Service': ('Jasa Telekomunikasi', 'Jasa Telekomunikasi Kabel'),
    'Wireless Telecommunication Services': ('Jasa Telekomunikasi Nirkabel', 'Jasa Telekomunikasi Nirkabel'),
}
# nama industri Inggris saja (tanpa sub-industri) -> industri Indonesia
_INDUSTRI_SAJA = {eng: ind for eng, (ind, _sub) in INDUSTRI_ID.items()}


def _kunci_inggris(nama):
    """'Marine Transportation (mendekati: ...)' -> 'Marine Transportation' (catatan dalam kurung dibuang)."""
    return (nama or '').split(' (')[0].strip()


def nama_indonesia(sektor, subsektor, industri, subindustri):
    """(sektor, subsektor, industri, subindustri) dengan nama IDX-IC berbahasa Indonesia.
    Nama yang tidak dikenal (termasuk yang sudah berbahasa Indonesia) dibiarkan apa adanya."""
    if (sektor or '').upper() == 'DELISTING':
        return (DELISTING,) * 4
    sektor = PETA_SEKTOR.get(sektor, sektor)
    kunci_sub, kunci_ind = _kunci_inggris(subindustri), _kunci_inggris(industri)
    if kunci_sub in INDUSTRI_ID:
        ind_baru, subindustri = INDUSTRI_ID[kunci_sub]
        if kunci_ind == kunci_sub or kunci_ind in INDUSTRI_ID:     # industri juga masih Inggris
            industri = ind_baru
    elif kunci_ind in _INDUSTRI_SAJA:
        industri = _INDUSTRI_SAJA[kunci_ind]
    baru = subsektor_id(sektor, _kunci_inggris(subsektor))
    if baru != _kunci_inggris(subsektor):
        subsektor = baru
    return sektor, subsektor, industri, subindustri


def rapikan(Klasifikasi, Profil, Makro, Analisis, tulis=lambda s: None):
    """Ganti nama sektor, sub-sektor, industri & sub-industri ke versi Indonesia. Bila klasifikasi tujuan sudah ada,
    emiten dan relasi makro/analisis sektor dipindahkan ke sana lalu yang lama dihapus. Aman diulang.
    Mengembalikan (diganti_nama, digabung, emiten_dipindah)."""
    ganti = gabung = emiten_pindah = 0
    for k in Klasifikasi.objects.order_by('id'):
        baru = nama_indonesia(k.sektor, k.subsektor, k.industri, k.subindustri)
        lama = (k.sektor, k.subsektor, k.industri, k.subindustri)
        if baru == lama:
            continue
        sektor, sub, industri, subindustri = baru
        sama = Klasifikasi.objects.filter(
            sektor=sektor, subsektor=sub, industri=industri, subindustri=subindustri).exclude(pk=k.pk).first()
        if sama is None:
            tulis(f"  ganti nama  {' / '.join(lama)} -> {' / '.join(baru)}")
            k.sektor, k.subsektor, k.industri, k.subindustri = baru
            k.save(update_fields=['sektor', 'subsektor', 'industri', 'subindustri'])
            ganti += 1
            continue
        n = Profil.objects.filter(klasifikasi=k).update(klasifikasi=sama)
        for model, fields in ((Makro, ('sektor_diuntungkan', 'sektor_dirugikan')), (Analisis, ('klasifikasi_idx',))):
            for nama in fields:
                for obj in model.objects.filter(**{nama: k}):
                    getattr(obj, nama).add(sama)
        tulis(f"  gabung      {' / '.join(lama)} -> #{sama.pk} ({n} emiten)")
        k.delete()
        gabung += 1
        emiten_pindah += n
    return ganti, gabung, emiten_pindah
