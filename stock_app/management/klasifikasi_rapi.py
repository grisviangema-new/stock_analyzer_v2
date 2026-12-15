"""Menyeragamkan nama sektor & sub-sektor klasifikasi industri ke nama IDX-IC berbahasa Indonesia.

Impor lama menyimpan sektor dengan tiga ejaan (kode "IDXENERGY", Inggris "Energy", Indonesia "Energi") dan
Cheat Sheet menaruh nama industri berbahasa Inggris (mis. "Textiles", "Software") di kolom sub-sektor. Akibatnya
pilihan sektor tampak aneh dan dobel. Modul ini dipakai oleh perintah `rapikan_klasifikasi`, migrasi data
0020 (jalan otomatis lewat `migrate` di mulai.bat/ps1) dan impor Cheat Sheet.

Fungsi `rapikan` menerima kelas model sebagai argumen supaya bisa dipanggil dari migrasi (model historis).
"""
from stock_app.management.cheatsheet_xlsx import SEKTOR_IDX, SEKTOR_INGGRIS

PETA_SEKTOR = {**SEKTOR_IDX, **SEKTOR_INGGRIS}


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


def subsektor_id(sektor, subsektor):
    """Nama sub-sektor Indonesia untuk pasangan (sektor Indonesia, sub-sektor apa pun); tidak dikenal -> apa adanya."""
    sektor = PETA_SEKTOR.get(sektor, sektor)
    return SUBSEKTOR_ID.get(sektor, {}).get(subsektor, subsektor)


def rapikan(Klasifikasi, Profil, Makro, Analisis, tulis=lambda s: None):
    """Ganti nama sektor/sub-sektor ke versi Indonesia. Bila klasifikasi tujuan sudah ada, emiten dan relasi
    makro/analisis sektor dipindahkan ke sana lalu yang lama dihapus. Industri/sub-industri tidak diubah. Aman diulang.
    Mengembalikan (diganti_nama, digabung, emiten_dipindah)."""
    ganti = gabung = emiten_pindah = 0
    for k in Klasifikasi.objects.order_by('id'):
        sektor = PETA_SEKTOR.get(k.sektor, k.sektor)
        sub = subsektor_id(sektor, k.subsektor)
        if (sektor, sub) == (k.sektor, k.subsektor):
            continue
        sama = Klasifikasi.objects.filter(
            sektor=sektor, subsektor=sub, industri=k.industri, subindustri=k.subindustri).exclude(pk=k.pk).first()
        if sama is None:
            tulis(f"  ganti nama  {k.sektor} / {k.subsektor} -> {sektor} / {sub}")
            k.sektor, k.subsektor = sektor, sub
            k.save(update_fields=['sektor', 'subsektor'])
            ganti += 1
            continue
        n = Profil.objects.filter(klasifikasi=k).update(klasifikasi=sama)
        for model, fields in ((Makro, ('sektor_diuntungkan', 'sektor_dirugikan')), (Analisis, ('klasifikasi_idx',))):
            for nama in fields:
                for obj in model.objects.filter(**{nama: k}):
                    getattr(obj, nama).add(sama)
        tulis(f"  gabung      {k.sektor} / {k.subsektor} / {k.industri} -> #{sama.pk} ({n} emiten)")
        k.delete()
        gabung += 1
        emiten_pindah += n
    return ganti, gabung, emiten_pindah
