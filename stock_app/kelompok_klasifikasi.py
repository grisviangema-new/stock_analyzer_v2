"""Menebak kelompok usaha (ProfilPerusahaan.kelompok_usaha) dari klasifikasi industri IDX (sektor/subsektor/industri).

Modul murni. Kelompok keuangan (PERBANKAN, ASURANSI, PEMBIAYAAN, SEKURITAS) mengubah tipe laporan emiten, sehingga
perintah atur_kelompok_usaha hanya menerapkannya bila diminta (--termasuk-keuangan).
"""
KEUANGAN = {'PERBANKAN', 'ASURANSI', 'PEMBIAYAAN', 'SEKURITAS'}

# (kata kunci pada teks "sektor | subsektor | industri" huruf kecil, kelompok); aturan paling atas menang.
ATURAN = [
    ('delisting', None),
    ('holding multi', None),
    ('holding & investasi', None),
    # keuangan
    ('| bank |', 'PERBANKAN'),
    ('| asuransi |', 'ASURANSI'),
    ('jasa pembiayaan', 'PEMBIAYAAN'),
    ('jasa investasi', 'SEKURITAS'),
    # energi & tambang
    ('pendukung minyak', 'JASA'),
    ('batu bara', 'PERTAMBANGAN'),
    ('| minyak & gas', 'PERTAMBANGAN'),
    ('logam & mineral', 'PERTAMBANGAN'),
    ('energi alternatif', 'ENERGI_INFRA'),
    # agrikultur
    ('produk makanan pertanian', 'PERKEBUNAN'),
    ('plantation', 'PERKEBUNAN'),
    ('it services', 'TELKO_TEKNOLOGI'),
    ('textile', 'MANUFAKTUR'),
    # kesehatan
    ('penyedia jasa kesehatan', 'KESEHATAN'),
    ('farmasi', 'MANUFAKTUR'),
    ('peralatan & perlengkapan kesehatan', 'MANUFAKTUR'),
    # perdagangan & properti
    ('perdagangan ritel', 'RETAIL'),
    ('properti', 'PROPERTI'),
    ('real estate', 'PROPERTI'),
    # infrastruktur, teknologi, transportasi
    ('telekomunikasi', 'TELKO_TEKNOLOGI'),
    ('utilitas', 'ENERGI_INFRA'),
    ('infrastruktur transportasi', 'ENERGI_INFRA'),
    ('konstruksi bangunan', 'JASA'),
    ('transportasi & logistik', 'LOGISTIK'),
    ('teknologi', 'TELKO_TEKNOLOGI'),
    # jasa
    ('jasa perindustrian', 'JASA'),
    ('jasa konsumen', 'JASA'),
    ('media & hiburan', 'JASA'),
    # sisanya: manufaktur
    ('barang baku', 'MANUFAKTUR'),
    ('perindustrian', 'MANUFAKTUR'),
    ('barang konsumen', 'MANUFAKTUR'),
    ('kesehatan', 'KESEHATAN'),
]


def tebak_kelompok(sektor, subsektor='', industri=''):
    """Kelompok usaha untuk klasifikasi tersebut, atau None bila tidak dikenali."""
    teks = f"{sektor or ''} | {subsektor or ''} | {industri or ''}".lower()
    teks += ' |'      # supaya aturan '| bank |' cocok juga bila industri berada di ujung
    for kata, kel in ATURAN:
        if kata in teks:
            return kel
    return None
