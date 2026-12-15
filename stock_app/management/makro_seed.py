"""Katalog indikator makro bawaan. Aman diulang: hanya MENAMBAH indikator yang belum ada (kode sama = dilewati),
jadi perubahan yang Anda buat sendiri lewat Data Manual tidak tertimpa.

Id seri FRED / ticker Yahoo bisa berubah dari sumbernya. Bila satu indikator gagal disinkronkan, sinkronisasi
indikator lain tetap jalan; perbaiki `kode_sumber`-nya di Data Manual -> Indikator makro.
"""

# (kode, nama, kategori, satuan, sumber, kode_sumber, frekuensi, deskripsi)
KATALOG = [
    # --- Yield obligasi AS (FRED, harian)
    ('UST2Y', 'US Treasury 2 Tahun', 'YIELD_US', '%', 'FRED', 'DGS2', 'HARIAN', 'Cerminan ekspektasi suku bunga The Fed jangka pendek.'),
    ('UST5Y', 'US Treasury 5 Tahun', 'YIELD_US', '%', 'FRED', 'DGS5', 'HARIAN', ''),
    ('UST10Y', 'US Treasury 10 Tahun', 'YIELD_US', '%', 'FRED', 'DGS10', 'HARIAN', 'Patokan global suku bunga bebas risiko; naik = tekanan bagi aset berisiko & emerging market.'),
    ('UST30Y', 'US Treasury 30 Tahun', 'YIELD_US', '%', 'FRED', 'DGS30', 'HARIAN', ''),
    ('UST_10Y2Y', 'Selisih Yield UST 10Y - 2Y', 'YIELD_US', '%', 'FRED', 'T10Y2Y', 'HARIAN', 'Negatif (inversi) kerap dianggap sinyal resesi.'),
    ('UST10Y_RIIL', 'Yield Riil UST 10Y (TIPS)', 'YIELD_US', '%', 'FRED', 'DFII10', 'HARIAN', ''),
    # --- Suku bunga & moneter
    ('FED_FUNDS', 'Fed Funds Rate (efektif)', 'SUKU_BUNGA', '%', 'FRED', 'DFF', 'HARIAN', ''),
    ('BI_RATE', 'BI 7-Day Reverse Repo Rate', 'SUKU_BUNGA', '%', 'MANUAL', '', 'BULANAN', 'Isi manual saat Bank Indonesia mengubah suku bunga.'),
    # --- Yield SBN
    ('SBN10Y_OECD', 'Yield SBN 10 Tahun (OECD, bulanan)', 'YIELD_SBN', '%', 'FRED', 'IRLTLT01IDM156N', 'BULANAN', 'Versi bulanan otomatis. Untuk data harian isi manual (SBN10Y).'),
    ('SBN2Y', 'Yield SBN 2 Tahun', 'YIELD_SBN', '%', 'MANUAL', '', 'MINGGUAN', 'Sumber: DJPPR / IBPA / Bloomberg; tidak ada API gratis resmi.'),
    ('SBN5Y', 'Yield SBN 5 Tahun', 'YIELD_SBN', '%', 'MANUAL', '', 'MINGGUAN', ''),
    ('SBN10Y', 'Yield SBN 10 Tahun', 'YIELD_SBN', '%', 'MANUAL', '', 'MINGGUAN', ''),
    # --- Nilai tukar (Frankfurter / ECB, harian)
    ('USDIDR', 'USD / IDR', 'KURS', 'IDR', 'FRANKFURTER', 'USD/IDR', 'HARIAN', 'Kurs referensi ECB, bukan JISDOR Bank Indonesia; selisihnya kecil untuk analisis mingguan.'),
    ('USDCNY', 'USD / CNY', 'KURS', 'CNY', 'FRANKFURTER', 'USD/CNY', 'HARIAN', ''),
    ('USDJPY', 'USD / JPY', 'KURS', 'JPY', 'FRANKFURTER', 'USD/JPY', 'HARIAN', ''),
    ('USDSGD', 'USD / SGD', 'KURS', 'SGD', 'FRANKFURTER', 'USD/SGD', 'HARIAN', ''),
    ('EURUSD', 'EUR / USD', 'KURS', 'USD', 'FRANKFURTER', 'EUR/USD', 'HARIAN', ''),
    ('DXY', 'Indeks Dolar AS (DXY)', 'KURS', 'poin', 'YAHOO', 'DX-Y.NYB', 'HARIAN', ''),
    # --- Komoditas (Yahoo Finance, futures)
    ('BRENT', 'Minyak Brent', 'KOMODITAS', 'USD/barel', 'YAHOO', 'BZ=F', 'HARIAN', ''),
    ('WTI', 'Minyak WTI', 'KOMODITAS', 'USD/barel', 'YAHOO', 'CL=F', 'HARIAN', ''),
    ('GAS_ALAM', 'Gas Alam (Henry Hub)', 'KOMODITAS', 'USD/MMBtu', 'YAHOO', 'NG=F', 'HARIAN', ''),
    ('EMAS', 'Emas', 'KOMODITAS', 'USD/oz', 'YAHOO', 'GC=F', 'HARIAN', ''),
    ('PERAK', 'Perak', 'KOMODITAS', 'USD/oz', 'YAHOO', 'SI=F', 'HARIAN', ''),
    ('TEMBAGA', 'Tembaga', 'KOMODITAS', 'USD/lb', 'YAHOO', 'HG=F', 'HARIAN', ''),
    # Batubara: Yahoo tidak punya ticker Newcastle yang stabil (MTF=F = Rotterdam API2, berhenti Des 2025).
    # Pakai seri IMF "Global price of Coal, Australia" di FRED (patokan Newcastle, bulanan, rilis ~awal bulan berikutnya).
    ('BATUBARA_NEWC', 'Batubara Australia (Newcastle, IMF)', 'KOMODITAS', 'USD/ton', 'FRED', 'PCOALAUUSDM', 'BULANAN', 'Harga rata-rata bulanan batubara termal Australia (patokan Newcastle) dari IMF via FRED. Angka bulan berjalan baru keluar sekitar awal bulan berikutnya; untuk harga harian isi manual (Data Manual -> Nilai makro).'),
    ('CPO', 'Minyak Sawit (CPO)', 'KOMODITAS', 'MYR/ton', 'MANUAL', '', 'MINGGUAN', 'Tidak ada API gratis yang stabil; isi manual (Bursa Malaysia).'),
    ('NIKEL', 'Nikel (LME)', 'KOMODITAS', 'USD/ton', 'MANUAL', '', 'MINGGUAN', 'Tidak ada API gratis yang stabil; isi manual.'),
    # --- Indeks pasar
    ('IHSG', 'IHSG', 'INDEKS', 'poin', 'YAHOO', '^JKSE', 'HARIAN', ''),
    ('SPX', 'S&P 500', 'INDEKS', 'poin', 'YAHOO', '^GSPC', 'HARIAN', ''),
    ('VIX', 'VIX (indeks ketakutan)', 'INDEKS', 'poin', 'YAHOO', '^VIX', 'HARIAN', ''),
    # --- Indeks pasar Asia-Pasifik (Yahoo Finance). Ticker bisa berubah; bila gagal, perbaiki kode_sumber di Data Manual.
    ('NIKKEI', 'Nikkei 225 (Jepang)', 'INDEKS', 'poin', 'YAHOO', '^N225', 'HARIAN', ''),
    ('HSI', 'Hang Seng (Hong Kong)', 'INDEKS', 'poin', 'YAHOO', '^HSI', 'HARIAN', ''),
    ('SSEC', 'Shanghai Composite (China)', 'INDEKS', 'poin', 'YAHOO', '000001.SS', 'HARIAN', ''),
    ('KOSPI', 'KOSPI (Korea Selatan)', 'INDEKS', 'poin', 'YAHOO', '^KS11', 'HARIAN', ''),
    ('TAIEX', 'TAIEX (Taiwan)', 'INDEKS', 'poin', 'YAHOO', '^TWII', 'HARIAN', ''),
    ('STI', 'Straits Times (Singapura)', 'INDEKS', 'poin', 'YAHOO', '^STI', 'HARIAN', ''),
    ('KLCI', 'FTSE Bursa Malaysia KLCI', 'INDEKS', 'poin', 'YAHOO', '^KLSE', 'HARIAN', ''),
    ('SET', 'SET Index (Thailand)', 'INDEKS', 'poin', 'YAHOO', '^SET.BK', 'HARIAN', ''),
    ('PSEI', 'PSEi (Filipina)', 'INDEKS', 'poin', 'YAHOO', 'PSEI.PS', 'HARIAN', ''),
    ('NIFTY', 'Nifty 50 (India)', 'INDEKS', 'poin', 'YAHOO', '^NSEI', 'HARIAN', ''),
    ('SENSEX', 'BSE Sensex (India)', 'INDEKS', 'poin', 'YAHOO', '^BSESN', 'HARIAN', ''),
    ('ASX200', 'S&P/ASX 200 (Australia)', 'INDEKS', 'poin', 'YAHOO', '^AXJO', 'HARIAN', ''),
    # --- Makro ekonomi
    ('US_CPI_YOY', 'Inflasi AS (CPI, tahunan)', 'MAKRO', '%', 'FRED', 'CPIAUCSL?units=pc1', 'BULANAN', ''),
    # --- Ekonomi Indonesia. Seri OECD di FRED untuk Indonesia sudah tidak diperbarui, dan BPS/BI tidak punya API gratis
    # yang stabil, jadi diisi manual (Data Manual -> Nilai makro) setiap rilis. Isi tanggal rilis/periode datanya.
    ('ID_CPI_YOY', 'Inflasi Indonesia (CPI, tahunan)', 'MAKRO', '%', 'MANUAL', '', 'BULANAN', 'Sumber: BPS, rilis tiap awal bulan. Target BI sekitar 2,5% ± 1%.'),
    ('ID_CPI_MOM', 'Inflasi Indonesia (CPI, bulanan)', 'MAKRO', '%', 'MANUAL', '', 'BULANAN', 'Sumber: BPS. Perubahan harga dibanding bulan sebelumnya.'),
    ('ID_INFLASI_INTI', 'Inflasi Inti Indonesia (tahunan)', 'MAKRO', '%', 'MANUAL', '', 'BULANAN', 'Sumber: BPS / BI. Tanpa harga pangan bergejolak & harga diatur pemerintah; cerminan tekanan permintaan.'),
    ('ID_PMI', 'PMI Manufaktur Indonesia', 'MAKRO', 'poin', 'MANUAL', '', 'BULANAN', 'Sumber: S&P Global. Di atas 50 = ekspansi, di bawah 50 = kontraksi.'),
    ('ID_CADEV', 'Cadangan Devisa Indonesia', 'MAKRO', 'USD miliar', 'MANUAL', '', 'BULANAN', 'Sumber: Bank Indonesia, rilis awal bulan. Penyangga stabilitas rupiah.'),
    ('ID_NERACA_DAGANG', 'Neraca Perdagangan Indonesia', 'MAKRO', 'USD miliar', 'MANUAL', '', 'BULANAN', 'Sumber: BPS. Positif = surplus ekspor atas impor.'),
    ('ID_PENJUALAN_RITEL', 'Indeks Penjualan Riil Ritel', 'MAKRO', 'poin', 'MANUAL', '', 'BULANAN', 'Sumber: Survei Penjualan Eceran Bank Indonesia; gambaran konsumsi rumah tangga.'),
    ('ID_KEPERCAYAAN_KONSUMEN', 'Indeks Keyakinan Konsumen', 'MAKRO', 'poin', 'MANUAL', '', 'BULANAN', 'Sumber: Bank Indonesia. Di atas 100 = optimis.'),
    ('ID_M2', 'Uang Beredar Indonesia (M2)', 'MAKRO', 'Rp triliun', 'MANUAL', '', 'BULANAN', 'Sumber: Bank Indonesia. Pertumbuhan M2 yang cepat = likuiditas longgar.'),
    ('ID_UTANG_LN', 'Utang Luar Negeri Indonesia', 'MAKRO', 'USD miliar', 'MANUAL', '', 'BULANAN', 'Sumber: Bank Indonesia (ULN). Sheet Cheat Sheet berlabel juta USD, namun angkanya dalam miliar USD.'),
    ('ID_EKSPOR', 'Ekspor Indonesia', 'MAKRO', 'USD miliar', 'MANUAL', '', 'BULANAN', 'Sumber: BPS.'),
    ('ID_IMPOR', 'Impor Indonesia', 'MAKRO', 'USD miliar', 'MANUAL', '', 'BULANAN', 'Sumber: BPS.'),
]


def muat_indikator_makro():
    """Tambahkan indikator bawaan yang belum ada. Mengembalikan (dibuat, sudah_ada)."""
    from ..models import IndikatorMakro

    dibuat = ada = 0
    for urutan, (kode, nama, kategori, satuan, sumber, kode_sumber, frekuensi, deskripsi) in enumerate(KATALOG):
        _, baru = IndikatorMakro.objects.get_or_create(
            kode=kode,
            defaults=dict(nama=nama, kategori=kategori, satuan=satuan, sumber=sumber, kode_sumber=kode_sumber,
                          frekuensi_asli=frekuensi, deskripsi=deskripsi, urutan=urutan),
        )
        dibuat += int(baru)
        ada += int(not baru)
    return dibuat, ada
