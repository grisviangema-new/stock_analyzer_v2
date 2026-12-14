"""Data tren keuangan lengkap per emiten: laba rugi, neraca, arus kas, rasio kesehatan keuangan dan skor.

Bagian hitung (`bangun_periode`, `kesehatan`) murni Python tanpa Django agar mudah diuji.
Semua nilai uang yang dikembalikan sudah dalam satuan penuh mata uang laporan (nilai x skala),
sehingga frontend bebas memilih tampilan (juta/miliar/triliun).
Angka laba rugi & arus kas pada laporan IDX bersifat kumulatif (YTD); `*_kuartal` = selisih dengan kuartal sebelumnya.
"""

BULAN = {'Q1': 3, 'Q2': 6, 'Q3': 9, 'Q4': 12}
URUT = {'Q1': 1, 'Q2': 2, 'Q3': 3, 'Q4': 4}
KELOMPOK_NON_STANDAR = {'PERBANKAN', 'ASURANSI', 'PEMBIAYAAN', 'SEKURITAS'}

# kunci -> (nama, kelompok, satuan, arah_baik, penjelasan)
KATALOG_RASIO = [
    # profitabilitas
    ('margin_kotor', 'Margin laba kotor', 'Profitabilitas', '%', 'naik', 'Laba kotor / pendapatan. Seberapa besar sisa pendapatan setelah beban pokok.'),
    ('margin_usaha', 'Margin laba usaha', 'Profitabilitas', '%', 'naik', 'Laba usaha (EBIT) / pendapatan. Efisiensi operasional inti.'),
    ('margin_ebitda', 'Margin EBITDA', 'Profitabilitas', '%', 'naik', 'EBITDA / pendapatan. Hanya muncul bila penyusutan & amortisasi terisi.'),
    ('margin_bersih', 'Margin laba bersih (NPM)', 'Profitabilitas', '%', 'naik', 'Laba bersih induk / pendapatan. Di atas 10% tergolong baik.'),
    ('roe', 'ROE (disetahunkan)', 'Profitabilitas', '%', 'naik', 'Laba bersih induk / ekuitas induk. Di atas 15% tergolong sangat baik.'),
    ('roa', 'ROA (disetahunkan)', 'Profitabilitas', '%', 'naik', 'Laba bersih induk / total aset. Kemampuan aset menghasilkan laba.'),
    ('tarif_pajak', 'Tarif pajak efektif', 'Profitabilitas', '%', 'netral', 'Beban pajak / laba sebelum pajak. Tarif PPh badan 22%; jauh di luar itu perlu dicermati.'),
    # likuiditas
    ('rasio_lancar', 'Rasio lancar (current ratio)', 'Likuiditas', 'x', 'naik', 'Aset lancar / liabilitas lancar. Di bawah 1x berarti kewajiban jangka pendek melebihi aset lancar.'),
    ('rasio_cepat', 'Rasio cepat (quick ratio)', 'Likuiditas', 'x', 'naik', '(Aset lancar - persediaan) / liabilitas lancar.'),
    ('rasio_kas', 'Rasio kas', 'Likuiditas', 'x', 'naik', 'Kas / liabilitas lancar. Ukuran paling ketat.'),
    # solvabilitas
    ('der', 'DER (total liabilitas / ekuitas)', 'Solvabilitas', 'x', 'turun', 'Total liabilitas / total ekuitas. Di bawah 1x konservatif.'),
    ('der_berbunga', 'DER utang berbunga', 'Solvabilitas', 'x', 'turun', 'Utang berbunga / total ekuitas.'),
    ('utang_aset', 'Liabilitas terhadap aset', 'Solvabilitas', '%', 'turun', 'Total liabilitas / total aset.'),
    ('nd_ebitda', 'Utang bersih / EBITDA', 'Solvabilitas', 'x', 'turun', '(Utang berbunga - kas) / EBITDA disetahunkan. Negatif = kas bersih. Di atas 3x berisiko.'),
    ('cakupan_bunga', 'Cakupan bunga (interest coverage)', 'Solvabilitas', 'x', 'naik', 'Laba usaha / beban keuangan. Di bawah 1,5x menandakan tekanan membayar bunga.'),
    ('pengali_ekuitas', 'Pengali ekuitas (leverage)', 'Solvabilitas', 'x', 'turun', 'Total aset / total ekuitas.'),
    # efisiensi
    ('perputaran_aset', 'Perputaran aset', 'Efisiensi', 'x', 'naik', 'Pendapatan disetahunkan / total aset.'),
    ('dso', 'Hari penagihan piutang (DSO)', 'Efisiensi', 'hari', 'turun', 'Piutang usaha / pendapatan disetahunkan x 365.'),
    ('dio', 'Hari persediaan (DIO)', 'Efisiensi', 'hari', 'turun', 'Persediaan / beban pokok disetahunkan x 365.'),
    # arus kas
    ('cfo_laba', 'Kualitas laba (CFO / laba bersih)', 'Arus kas', 'x', 'naik', 'Arus kas operasi / laba bersih induk. Di atas 1x berarti laba didukung kas.'),
    ('margin_fcf', 'Margin arus kas bebas', 'Arus kas', '%', 'naik', 'Free cash flow / pendapatan.'),
    ('capex_cfo', 'Capex terhadap CFO', 'Arus kas', '%', 'netral', 'Capex / arus kas operasi. Tinggi = banyak kas dipakai ekspansi.'),
    ('cfo_liabilitas', 'CFO terhadap liabilitas', 'Arus kas', '%', 'naik', 'Arus kas operasi disetahunkan / total liabilitas. Kemampuan melunasi utang dari operasi.'),
    ('payout', 'Rasio pembayaran dividen', 'Arus kas', '%', 'netral', 'Dividen dibayar / laba bersih induk.'),
    # pertumbuhan
    ('yoy_pendapatan', 'Pertumbuhan pendapatan (YoY)', 'Pertumbuhan', '%', 'naik', 'Dibanding periode yang sama tahun lalu.'),
    ('yoy_laba', 'Pertumbuhan laba bersih (YoY)', 'Pertumbuhan', '%', 'naik', 'Laba bersih induk dibanding periode yang sama tahun lalu.'),
    ('yoy_aset', 'Pertumbuhan aset (YoY)', 'Pertumbuhan', '%', 'naik', 'Total aset dibanding periode yang sama tahun lalu.'),
    ('yoy_ekuitas', 'Pertumbuhan ekuitas (YoY)', 'Pertumbuhan', '%', 'naik', 'Ekuitas dibanding periode yang sama tahun lalu.'),
    ('yoy_cfo', 'Pertumbuhan arus kas operasi (YoY)', 'Pertumbuhan', '%', 'naik', 'CFO dibanding periode yang sama tahun lalu.'),
]

HANYA_STANDAR = {'margin_kotor', 'rasio_lancar', 'rasio_cepat', 'rasio_kas', 'nd_ebitda', 'cakupan_bunga',
                 'perputaran_aset', 'dso', 'dio', 'margin_usaha', 'margin_ebitda', 'der_berbunga'}


def _bagi(a, b, kali=1.0):
    if a is None or b is None or b == 0:
        return None
    return a / b * kali


def _tumbuh_persen(baru, lama):
    if baru is None or lama is None or lama == 0:
        return None
    return (baru - lama) / abs(lama) * 100.0


def _bulat(x, d=2):
    return None if x is None else round(x, d)


def _jumlah(*xs):
    xs = [x for x in xs if x is not None]
    return sum(xs) if xs else None


def normalisasi(raw):
    """raw: nilai mentah satu laporan (sudah x skala). Hitung turunan laba rugi/neraca/arus kas."""
    lr = {
        'penjualan': raw.get('penjualan'), 'cogs': raw.get('cogs'),
        'beban_operasional': raw.get('beban_operasional'),
        'beban_keuangan': raw.get('beban_keuangan'),
        'laba_sebelum_pajak': raw.get('laba_sebelum_pajak'), 'beban_pajak': raw.get('beban_pajak'),
        'laba_bersih': raw.get('laba_bersih'), 'laba_bersih_induk': raw.get('laba_bersih_induk'),
    }
    if raw.get('penjualan') is not None and raw.get('cogs') is not None:
        lr['laba_kotor'] = raw['penjualan'] - raw['cogs']
    else:
        lr['laba_kotor'] = None
    if lr['laba_kotor'] is not None and raw.get('beban_operasional') is not None:
        lr['laba_usaha'] = lr['laba_kotor'] - raw['beban_operasional']
    else:
        lr['laba_usaha'] = None
    da = raw.get('penyusutan_amortisasi')
    lr['ebitda'] = None if (lr['laba_usaha'] is None or da is None) else lr['laba_usaha'] + da
    if lr['laba_bersih_induk'] is None:
        lr['laba_bersih_induk'] = lr['laba_bersih']
    if raw.get('laba_bersih') is not None:
        lr['laba_bersih_disesuaikan'] = raw['laba_bersih'] - (raw.get('penghasilan_lainnya') or 0) + (raw.get('beban_lainnya') or 0)
    else:
        lr['laba_bersih_disesuaikan'] = None

    ek_induk = raw.get('ekuitas_induk')
    if ek_induk is None:
        ek_induk = raw.get('total_ekuitas')
    nr = {
        'kas': raw.get('kas'), 'piutang_usaha': raw.get('piutang_usaha'), 'persediaan': raw.get('persediaan'),
        'aset_lancar': raw.get('aset_lancar'), 'aset_tetap': raw.get('aset_tetap'), 'goodwill': raw.get('goodwill'),
        'total_aset': raw.get('total_aset'),
        'liabilitas_lancar': raw.get('liabilitas_lancar'),
        'liabilitas_jangka_panjang': raw.get('liabilitas_jangka_panjang'),
        'utang_berbunga': raw.get('utang_berbunga'), 'total_liabilitas': raw.get('total_liabilitas'),
        'total_ekuitas': raw.get('total_ekuitas'), 'ekuitas_induk': ek_induk,
        'saham': raw.get('jumlah_lembar_saham'),
    }
    cfo, capex = raw.get('cfo'), raw.get('capex')
    fcf = raw.get('fcf')
    if fcf is None and cfo is not None and capex is not None:
        fcf = cfo - abs(capex)
    ak = {
        'cfo': cfo, 'cfi': raw.get('cfi'), 'cff': raw.get('cff'),
        'capex': None if capex is None else abs(capex), 'fcf': fcf,
        'dividen_dibayar': None if raw.get('dividen_dibayar') is None else abs(raw['dividen_dibayar']),
        'perubahan_kas': _jumlah(cfo, raw.get('cfi'), raw.get('cff')) if None not in (cfo, raw.get('cfi'), raw.get('cff')) else None,
    }
    return lr, nr, ak


def hitung_rasio(lr, nr, ak, bulan, lr_lalu=None, nr_lalu=None, ak_lalu=None, standar=True, yoy_mode='periode_sama', catatan=None):
    """Rasio satu periode. *_lalu = pembanding tahun sebelumnya (boleh None).

    yoy_mode 'periode_sama': pembanding = periode yang sama tahun lalu (apel dengan apel).
    yoy_mode 'fy'          : periode yang sama tidak ada; pembanding = tahun penuh (Q4) tahun lalu. Angka laba rugi &
                             arus kas periode ini DISETAHUNKAN (x 12 / bulan) agar sepadan; neraca dibandingkan apa adanya
                             (pertumbuhan sejak akhir tahun lalu).
    catatan: dict opsional; diisi penanda 'fcf_perkiraan' dan 'tanpa_beban_bunga'."""
    f = 12.0 / bulan
    ann = lambda v: None if v is None else v * f   # noqa: E731
    rev, laba = lr['penjualan'], lr['laba_bersih_induk']
    rev_a, laba_a = ann(rev), ann(laba)
    ebitda_a = ann(lr['ebitda'])
    cfo_a = ann(ak['cfo'])
    ek, aset = nr['ekuitas_induk'], nr['total_aset']
    r = {}
    r['margin_kotor'] = _bagi(lr['laba_kotor'], rev, 100)
    r['margin_usaha'] = _bagi(lr['laba_usaha'], rev, 100)
    r['margin_ebitda'] = _bagi(lr['ebitda'], rev, 100)
    r['margin_bersih'] = _bagi(laba, rev, 100)
    r['roe'] = _bagi(laba_a, ek, 100) if (ek and ek > 0) else None
    r['roa'] = _bagi(laba_a, aset, 100)
    r['tarif_pajak'] = _bagi(lr['beban_pajak'], lr['laba_sebelum_pajak'], 100) if (lr['laba_sebelum_pajak'] and lr['laba_sebelum_pajak'] > 0) else None

    lancar, kas, persed = nr['liabilitas_lancar'], nr['kas'], nr['persediaan']
    r['rasio_lancar'] = _bagi(nr['aset_lancar'], lancar) if lancar else None
    r['rasio_cepat'] = _bagi(nr['aset_lancar'] - (persed or 0), lancar) if (lancar and nr['aset_lancar'] is not None) else None
    r['rasio_kas'] = _bagi(kas, lancar) if lancar else None

    ekt = nr['total_ekuitas']
    r['der'] = _bagi(nr['total_liabilitas'], ekt) if (ekt and ekt > 0) else None
    r['der_berbunga'] = _bagi(nr['utang_berbunga'], ekt) if (ekt and ekt > 0 and nr['utang_berbunga'] is not None) else None
    r['utang_aset'] = _bagi(nr['total_liabilitas'], aset, 100)
    if nr['utang_berbunga'] is not None and kas is not None and ebitda_a and ebitda_a > 0:
        r['nd_ebitda'] = (nr['utang_berbunga'] - kas) / ebitda_a
    else:
        r['nd_ebitda'] = None
    bk = lr['beban_keuangan']
    if lr['laba_usaha'] is not None and bk:
        r['cakupan_bunga'] = _bagi(lr['laba_usaha'], abs(bk))
    else:
        r['cakupan_bunga'] = None
        if catatan is not None and lr['laba_usaha'] is not None and not bk:
            catatan['tanpa_beban_bunga'] = True        # tidak ada beban bunga: cakupan tak terhingga, bukan data kosong
    r['pengali_ekuitas'] = _bagi(aset, ekt) if (ekt and ekt > 0) else None

    r['perputaran_aset'] = _bagi(rev_a, aset)
    r['dso'] = _bagi(nr['piutang_usaha'], rev_a, 365)
    r['dio'] = _bagi(persed, ann(lr['cogs']), 365) if lr['cogs'] else None

    r['cfo_laba'] = _bagi(ak['cfo'], laba) if (laba and laba > 0) else None
    fcf, capex = ak['fcf'], ak['capex']
    if capex is None and fcf is None and ak['cfo'] is not None and ak.get('cfi') is not None and ak['cfi'] < 0:
        # capex belum diisi: perkirakan dari arus kas investasi total (kasar; mencakup investasi non-aset-tetap)
        capex = abs(ak['cfi'])
        fcf = ak['cfo'] - capex
        if catatan is not None:
            catatan['fcf_perkiraan'] = True
    r['margin_fcf'] = _bagi(fcf, rev, 100)
    r['capex_cfo'] = _bagi(capex, ak['cfo'], 100) if (ak['cfo'] and ak['cfo'] > 0) else None
    r['cfo_liabilitas'] = _bagi(cfo_a, nr['total_liabilitas'], 100)
    r['payout'] = _bagi(ak['dividen_dibayar'], laba, 100) if (laba and laba > 0) else None

    if lr_lalu is not None:
        kali = f if yoy_mode == 'fy' else 1.0          # disetahunkan bila pembandingnya tahun penuh
        k = lambda v: None if v is None else v * kali   # noqa: E731
        r['yoy_pendapatan'] = _tumbuh_persen(k(rev), lr_lalu['penjualan'])
        r['yoy_laba'] = _tumbuh_persen(k(laba), lr_lalu['laba_bersih_induk'])
        r['yoy_aset'] = _tumbuh_persen(aset, nr_lalu['total_aset'])
        r['yoy_ekuitas'] = _tumbuh_persen(ek, nr_lalu['ekuitas_induk'])
        r['yoy_cfo'] = _tumbuh_persen(k(ak['cfo']), ak_lalu['cfo']) if (ak_lalu and ak_lalu['cfo'] and ak_lalu['cfo'] > 0) else None
    else:
        for kk in ('yoy_pendapatan', 'yoy_laba', 'yoy_aset', 'yoy_ekuitas', 'yoy_cfo'):
            r[kk] = None
    if not standar:
        for k in HANYA_STANDAR:
            r[k] = None
    return {k: _bulat(v) for k, v in r.items()}


def selisih_kuartal(blok, blok_sebelumnya, periode):
    """Nilai kuartal berdiri sendiri dari angka kumulatif. Q1 = apa adanya; selain itu perlu kuartal sebelumnya."""
    if periode == 'Q1':
        return dict(blok)
    if blok_sebelumnya is None:
        return {k: None for k in blok}
    return {k: (None if (v is None or blok_sebelumnya.get(k) is None) else v - blok_sebelumnya[k]) for k, v in blok.items()}


def bangun_periode(daftar_raw, standar=True):
    """daftar_raw: list dict mentah (sudah x skala) dengan kunci tahun, periode, + nilai. Urut lama -> baru."""
    daftar = sorted(daftar_raw, key=lambda x: (x['tahun'], URUT.get(x['periode'], 0)))
    norm = {}
    mu = {}
    for raw in daftar:
        norm[(raw['tahun'], raw['periode'])] = normalisasi(raw)
        mu[(raw['tahun'], raw['periode'])] = raw.get('mata_uang', 'IDR')
    hasil = []
    for raw in daftar:
        kunci = (raw['tahun'], raw['periode'])
        lr, nr, ak = norm[kunci]
        bulan = BULAN.get(raw['periode'], 12)
        lalu = norm.get((raw['tahun'] - 1, raw['periode']))
        sebelum = None
        if raw['periode'] != 'Q1':
            urut_sebelum = {'Q2': 'Q1', 'Q3': 'Q2', 'Q4': 'Q3'}[raw['periode']]
            sebelum = norm.get((raw['tahun'], urut_sebelum))
            if sebelum is not None and mu.get((raw['tahun'], urut_sebelum)) != raw.get('mata_uang', 'IDR'):
                sebelum = None      # beda mata uang: selisih kumulatif tidak bermakna tanpa kurs
        # pembanding pertumbuhan: periode sama tahun lalu; bila tidak ada, tahun penuh (Q4) tahun lalu
        pembanding, mode_yoy = lalu, 'periode_sama'
        if lalu is None and raw['periode'] != 'Q4':
            fy = norm.get((raw['tahun'] - 1, 'Q4'))
            if fy is not None and mu.get((raw['tahun'] - 1, 'Q4')) == raw.get('mata_uang', 'IDR'):
                pembanding, mode_yoy = fy, 'fy'
        catatan = {}
        rasio = hitung_rasio(lr, nr, ak, bulan, *(pembanding if pembanding else (None, None, None)), standar=standar,
                             yoy_mode=mode_yoy, catatan=catatan)
        item = {
            'laporan_id': raw.get('laporan_id'), 'tahun': raw['tahun'], 'periode': raw['periode'], 'bulan': bulan,
            'label': f"{raw['tahun']} {raw['periode']}", 'periode_laporan': raw.get('periode_laporan'),
            'mata_uang': raw.get('mata_uang', 'IDR'), 'skala': raw.get('skala'), 'kurs_laporan': raw.get('kurs_laporan'),
            'laba_rugi': {k: _bulat(v, 2) for k, v in lr.items()},
            'neraca': {k: _bulat(v, 2) for k, v in nr.items()},
            'arus_kas': {k: _bulat(v, 2) for k, v in ak.items()},
            'laba_rugi_kuartal': {k: _bulat(v, 2) for k, v in selisih_kuartal(lr, sebelum[0] if sebelum else None, raw['periode']).items()},
            'arus_kas_kuartal': {k: _bulat(v, 2) for k, v in selisih_kuartal(ak, sebelum[2] if sebelum else None, raw['periode']).items()},
            'rasio': rasio,
            'yoy_basis': mode_yoy if pembanding else None,
            'fcf_perkiraan': bool(catatan.get('fcf_perkiraan')),
            'tanpa_beban_bunga': bool(catatan.get('tanpa_beban_bunga')),
            '_lalu': lalu,
            '_norm': (lr, nr, ak),
        }
        hasil.append(item)
    return hasil


# ---------- skor kesehatan ----------

def f_score(lr, nr, ak, lr0, nr0, ak0, standar=True):
    """Piotroski F-Score (0-9). Komponen yang datanya tidak ada dilewati. lr0/nr0/ak0 = periode sama tahun lalu."""
    laba, aset = lr['laba_bersih_induk'], nr['total_aset']
    roa = _bagi(laba, aset)
    komp = []

    def tambah(kode, nama, nilai):
        komp.append({'kode': kode, 'nama': nama, 'lulus': nilai})

    tambah('roa_positif', 'ROA positif', None if roa is None else roa > 0)
    tambah('cfo_positif', 'Arus kas operasi positif', None if ak['cfo'] is None else ak['cfo'] > 0)
    if lr0 is not None:
        roa0 = _bagi(lr0['laba_bersih_induk'], nr0['total_aset'])
        tambah('roa_naik', 'ROA naik dibanding tahun lalu', None if (roa is None or roa0 is None) else roa > roa0)
    else:
        tambah('roa_naik', 'ROA naik dibanding tahun lalu', None)
    tambah('akrual', 'CFO lebih besar dari laba bersih',
           None if (not standar or ak['cfo'] is None or laba is None) else ak['cfo'] > laba)
    if nr0 is not None and nr['utang_berbunga'] is not None and nr0['utang_berbunga'] is not None:
        lev, lev0 = _bagi(nr['utang_berbunga'], aset), _bagi(nr0['utang_berbunga'], nr0['total_aset'])
        tambah('leverage_turun', 'Utang berbunga/aset tidak naik', None if (lev is None or lev0 is None) else lev <= lev0)
    else:
        tambah('leverage_turun', 'Utang berbunga/aset tidak naik', None)
    if standar and nr0 is not None:
        cr = _bagi(nr['aset_lancar'], nr['liabilitas_lancar']) if nr['liabilitas_lancar'] else None
        cr0 = _bagi(nr0['aset_lancar'], nr0['liabilitas_lancar']) if nr0['liabilitas_lancar'] else None
        tambah('lancar_naik', 'Rasio lancar naik', None if (cr is None or cr0 is None) else cr > cr0)
    else:
        tambah('lancar_naik', 'Rasio lancar naik', None)
    if nr0 is not None and nr['saham'] and nr0['saham']:
        tambah('tanpa_saham_baru', 'Tidak ada penerbitan saham baru', nr['saham'] <= nr0['saham'] * 1.0001)
    else:
        tambah('tanpa_saham_baru', 'Tidak ada penerbitan saham baru', None)
    if standar and lr0 is not None:
        gm, gm0 = _bagi(lr['laba_kotor'], lr['penjualan']), _bagi(lr0['laba_kotor'], lr0['penjualan'])
        tambah('margin_kotor_naik', 'Margin kotor naik', None if (gm is None or gm0 is None) else gm > gm0)
    else:
        tambah('margin_kotor_naik', 'Margin kotor naik', None)
    if lr0 is not None and nr0 is not None:
        at, at0 = _bagi(lr['penjualan'], aset), _bagi(lr0['penjualan'], nr0['total_aset'])
        tambah('perputaran_naik', 'Perputaran aset naik', None if (at is None or at0 is None) else at > at0)
    else:
        tambah('perputaran_naik', 'Perputaran aset naik', None)
    dinilai = [k for k in komp if k['lulus'] is not None]
    skor = sum(1 for k in dinilai if k['lulus'])
    if len(dinilai) < 5:
        tafsir = 'Data belum cukup'
    else:
        persen = skor / len(dinilai)
        tafsir = 'Kuat' if persen >= 0.78 else ('Sedang' if persen >= 0.45 else 'Lemah')
    return {'skor': skor, 'dinilai': len(dinilai), 'total': len(komp), 'tafsir': tafsir, 'komponen': komp}


# ambang: (kunci, nama, fungsi lulus, teks ambang)
def pemeriksaan(r, standar=True, tanpa_bunga=False):
    """Daftar pemeriksaan kesehatan berbasis aturan umum untuk satu set rasio."""
    def uji(kunci, nama, cond, teks, nilai=None, hanya_standar=False):
        v = r.get(kunci) if nilai is None else nilai
        if v is None or (hanya_standar and not standar):
            return {'kunci': kunci, 'nama': nama, 'nilai': v, 'lulus': None, 'ambang': teks}
        return {'kunci': kunci, 'nama': nama, 'nilai': v, 'lulus': bool(cond(v)), 'ambang': teks}

    p = [
        uji('margin_bersih', 'Margin laba bersih', lambda v: v > 5, '> 5%'),
        uji('roe', 'ROE', lambda v: v > 10, '> 10%'),
        uji('rasio_lancar', 'Rasio lancar', lambda v: v >= 1.0, '>= 1x', hanya_standar=True),
        # DER, CFO/laba & FCF tidak bermakna untuk bank/asuransi/pembiayaan (simpanan nasabah = liabilitas, arus kas
        # operasi ikut gerak kredit/simpanan), jadi hanya dinilai untuk laporan standar.
        uji('der', 'DER', lambda v: v < 1.0, '< 1x', hanya_standar=True),
        ({'kunci': 'cakupan_bunga', 'nama': 'Cakupan bunga', 'nilai': None, 'lulus': True, 'ambang': 'tanpa beban bunga'}
         if (tanpa_bunga and r.get('cakupan_bunga') is None and standar)
         else uji('cakupan_bunga', 'Cakupan bunga', lambda v: v >= 3.0, '>= 3x', hanya_standar=True)),
        uji('nd_ebitda', 'Utang bersih / EBITDA', lambda v: v < 3.0, '< 3x', hanya_standar=True),
        uji('cfo_laba', 'CFO / laba bersih', lambda v: v >= 1.0, '>= 1x', hanya_standar=True),
        uji('margin_fcf', 'Margin arus kas bebas', lambda v: v > 0, '> 0%', hanya_standar=True),
        uji('yoy_pendapatan', 'Pendapatan tumbuh (YoY)', lambda v: v > 0, '> 0%'),
        uji('yoy_laba', 'Laba bersih tumbuh (YoY)', lambda v: v > 0, '> 0%'),
    ]
    dinilai = [x for x in p if x['lulus'] is not None]
    lulus = sum(1 for x in dinilai if x['lulus'])
    if len(dinilai) < 4:
        label = 'Data belum cukup'
    else:
        persen = lulus / len(dinilai)
        label = 'Sehat' if persen >= 0.75 else ('Cukup' if persen >= 0.5 else 'Waspada')
    return {'daftar': p, 'lulus': lulus, 'dinilai': len(dinilai), 'label': label}


def kesehatan(periode_terakhir, standar=True):
    """Ringkasan kesehatan untuk periode paling baru."""
    lr, nr, ak = periode_terakhir['_norm']
    lalu = periode_terakhir['_lalu']
    fs = f_score(lr, nr, ak, *(lalu if lalu else (None, None, None)), standar=standar)
    return {'periode': periode_terakhir['label'], 'f_score': fs,
            'pemeriksaan': pemeriksaan(periode_terakhir['rasio'], standar=standar, tanpa_bunga=periode_terakhir.get('tanpa_beban_bunga', False))}


# ---------- pemuat Django ----------

def _kali(v, skala):
    return None if v is None else float(v) * skala


def _kurs_terbaru():
    """Kurs USD/IDR terbaru dari indikator makro USDIDR (dipakai untuk menampilkan laporan USD dalam rupiah)."""
    from ..models import NilaiMakro
    r = (NilaiMakro.objects.filter(indikator__kode='USDIDR').order_by('-tanggal_data')
         .values('tanggal_data', 'nilai', 'sumber_tipe').first())
    if not r:
        return None
    return {'pasangan': 'USD/IDR', 'nilai': float(r['nilai']), 'tanggal': r['tanggal_data'], 'sumber': r['sumber_tipe']}


def bangun_keuangan(emiten, limit=40):
    """Muat semua laporan emiten lalu hitung seri + rasio + kesehatan."""
    from ..models import LaporanKeuangan
    LR, NR, AK, RS = 'laporan_laba_rugi__', 'neraca__', 'laporan_arus_kas__', 'ringkasan__'
    rows = list(LaporanKeuangan.objects.filter(emiten=emiten).values(
        'id', 'tahun', 'periode', 'periode_laporan', 'skala', 'mata_uang', 'kurs_laporan',
        LR + 'penjualan', LR + 'cogs', LR + 'beban_operasional', LR + 'penyusutan_amortisasi', LR + 'beban_keuangan',
        LR + 'penghasilan_lainnya', LR + 'beban_lainnya', LR + 'laba_sebelum_pajak', LR + 'beban_pajak',
        LR + 'laba_bersih', LR + 'laba_bersih_induk',
        NR + 'kas', NR + 'piutang_usaha', NR + 'persediaan', NR + 'aset_lancar', NR + 'aset_tetap', NR + 'goodwill',
        NR + 'total_aset', NR + 'utang_jangka_pendek', NR + 'liabilitas_jangka_panjang', NR + 'utang_berbunga',
        NR + 'total_utang', NR + 'total_ekuitas', NR + 'ekuitas_induk', NR + 'jumlah_lembar_saham',
        AK + 'arus_kas_operasi', AK + 'arus_kas_investasi', AK + 'arus_kas_pendanaan', AK + 'capex',
        AK + 'dividen_dibayar', AK + 'arus_kas_bebas',
        RS + 'pendapatan_total', RS + 'laba_sebelum_pajak', RS + 'laba_bersih', RS + 'laba_bersih_induk',
        RS + 'total_aset', RS + 'total_liabilitas', RS + 'total_ekuitas_induk', RS + 'arus_kas_operasi',
        RS + 'jumlah_lembar_saham',
    ))
    standar = emiten.kelompok_usaha not in KELOMPOK_NON_STANDAR
    mentah = []
    for r in rows:
        s = float(r['skala'] or 1)

        def ambil(*kunci):
            for k in kunci:
                if r.get(k) is not None:
                    return r[k]
            return None
        raw = {
            'laporan_id': r['id'], 'tahun': r['tahun'], 'periode': r['periode'],
            'periode_laporan': r['periode_laporan'], 'skala': r['skala'], 'mata_uang': r['mata_uang'],
            'kurs_laporan': float(r['kurs_laporan']) if r['kurs_laporan'] else None,
            'penjualan': _kali(ambil(LR + 'penjualan', RS + 'pendapatan_total'), s),
            'cogs': _kali(r[LR + 'cogs'], s), 'beban_operasional': _kali(r[LR + 'beban_operasional'], s),
            'penyusutan_amortisasi': _kali(r[LR + 'penyusutan_amortisasi'], s),
            'beban_keuangan': _kali(r[LR + 'beban_keuangan'], s),
            'penghasilan_lainnya': _kali(r[LR + 'penghasilan_lainnya'], s), 'beban_lainnya': _kali(r[LR + 'beban_lainnya'], s),
            'laba_sebelum_pajak': _kali(ambil(LR + 'laba_sebelum_pajak', RS + 'laba_sebelum_pajak'), s),
            'beban_pajak': _kali(r[LR + 'beban_pajak'], s),
            'laba_bersih': _kali(ambil(LR + 'laba_bersih', RS + 'laba_bersih'), s),
            'laba_bersih_induk': _kali(ambil(LR + 'laba_bersih_induk', RS + 'laba_bersih_induk'), s),
            'kas': _kali(r[NR + 'kas'], s), 'piutang_usaha': _kali(r[NR + 'piutang_usaha'], s),
            'persediaan': _kali(r[NR + 'persediaan'], s), 'aset_lancar': _kali(r[NR + 'aset_lancar'], s),
            'aset_tetap': _kali(r[NR + 'aset_tetap'], s), 'goodwill': _kali(r[NR + 'goodwill'], s),
            'total_aset': _kali(ambil(NR + 'total_aset', RS + 'total_aset'), s),
            'liabilitas_lancar': _kali(r[NR + 'utang_jangka_pendek'], s),
            'liabilitas_jangka_panjang': _kali(r[NR + 'liabilitas_jangka_panjang'], s),
            'utang_berbunga': _kali(r[NR + 'utang_berbunga'], s),
            'total_liabilitas': _kali(ambil(NR + 'total_utang', RS + 'total_liabilitas'), s),
            'total_ekuitas': _kali(r[NR + 'total_ekuitas'], s),
            'ekuitas_induk': _kali(ambil(NR + 'ekuitas_induk', RS + 'total_ekuitas_induk'), s),
            'jumlah_lembar_saham': None if ambil(NR + 'jumlah_lembar_saham', RS + 'jumlah_lembar_saham') is None
            else float(ambil(NR + 'jumlah_lembar_saham', RS + 'jumlah_lembar_saham')),
            'cfo': _kali(ambil(AK + 'arus_kas_operasi', RS + 'arus_kas_operasi'), s),
            'cfi': _kali(r[AK + 'arus_kas_investasi'], s), 'cff': _kali(r[AK + 'arus_kas_pendanaan'], s),
            'capex': _kali(r[AK + 'capex'], s), 'dividen_dibayar': _kali(r[AK + 'dividen_dibayar'], s),
            'fcf': _kali(r[AK + 'arus_kas_bebas'], s),
        }
        if raw['total_ekuitas'] is None:
            raw['total_ekuitas'] = raw['ekuitas_induk']
        mentah.append(raw)
    periode = bangun_periode(mentah, standar=standar)
    if not periode:
        return {'emiten': emiten.emiten, 'nama': emiten.nama, 'tersedia': False,
                'detail': 'Belum ada laporan keuangan untuk emiten ini.'}
    sehat = kesehatan(periode[-1], standar=standar)
    kurs = _kurs_terbaru()
    terpilih = periode[-limit:]
    for p in terpilih:
        p.pop('_lalu', None)
        p.pop('_norm', None)
    return {
        'emiten': emiten.emiten, 'nama': emiten.nama, 'tersedia': True,
        'kelompok_usaha': emiten.kelompok_usaha, 'rasio_standar': standar,
        'mata_uang': terpilih[-1]['mata_uang'],
        'mata_uang_asli': sorted({p['mata_uang'] for p in terpilih}),
        'kurs': kurs,
        'katalog_rasio': [{'kunci': k, 'nama': n, 'kelompok': g, 'satuan': s, 'arah_baik': a, 'penjelasan': t,
                           'berlaku': standar or k not in HANYA_STANDAR}
                          for k, n, g, s, a, t in KATALOG_RASIO],
        'periode': terpilih, 'kesehatan': sehat,
    }
