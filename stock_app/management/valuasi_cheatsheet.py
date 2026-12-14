"""Metodologi Cheat Sheet: Screener 9 kriteria "hijau" dan Nilai Wajar (Intrinsic Value) 5 metode + Margin of Safety.

Modul murni (tanpa Django). Rumus mengikuti sheet "Intrinsic" pada workbook:
  1. EPS Growth : Nilai = (EPS x sum_{n=1..5}(1+g)^n) / (1+inflasi)^5 + BVPS,  g = min(CAGR laba, 15%)
  2. Book Value : Nilai = BVPS x (1+ROE)^5,                                    ROE dibatasi maks 40%
  3. ROE        : Nilai = PBV wajar x BVPS ; PBV wajar = ROE x 10 bila ROE>10%, selain itu 1
  4. DDM        : Nilai = D0(1+g) / (k - g),                                    k = Rf + beta x MRP
  5. Graham     : Nilai = EPS x (7 + g) x Rf / Yield AAA
  MOS (%) = (Nilai - Harga) / Nilai x 100 ; Potensi (%) = (Nilai/Harga - 1) x 100
  Label (berdasar Potensi): > 50 UNDERVALUED, > 0 SLIGHTLY UNDERVALUED, selain itu OVERVALUED.
"""

DEFAULT = {
    'inflasi': 7.0,          # % diskonto metode EPS
    'batas_growth': 15.0,    # % batas atas g
    'batas_roe': 0.40,       # batas atas ROE (pecahan)
    'rf': 0.086, 'mrp': 0.0205, 'beta': 0.0,
    'pertumbuhan_dividen': 0.0,   # g DDM (pecahan)
    'graham_konstanta': 7.0, 'graham_g': 0.0, 'yield_aaa': 0.0976,
    'mos_target': 30.0,
}

KRITERIA = [
    ('pertumbuhan_laba', 'Pendapatan & laba bersih tumbuh'),
    ('kas_tumbuh', 'Kas tumbuh'),
    ('ekuitas_tumbuh', 'Ekuitas tumbuh'),
    ('npm', 'Net Profit Margin > 10%'),
    ('per', 'PER < 10x'),
    ('pbv', 'PBV < 2x'),
    ('pcf', 'PCF < 10x'),
    ('der', 'DER < 1x'),
    ('roe', 'ROE > 15%'),
]


def _tumbuh(baru, lama):
    """Pertumbuhan pecahan; None bila tidak terdefinisi."""
    if baru is None or lama is None or lama == 0:
        return None
    return (baru - lama) / abs(lama)


def pertumbuhan_laba(baru, lama, mu_baru='IDR', mu_lama='IDR'):
    """Pertumbuhan laba/pendapatan dalam mata uang laporan: {'persen': float|None, 'label': str|None}.

    Persen hanya bila basis (lama) positif. Basis <= 0 tidak punya persentase yang bermakna, jadi diberi label:
    Turnaround (rugi -> laba), Rugi menyempit, Rugi melebar, Tetap rugi. Mata uang berbeda -> tidak dibandingkan."""
    if baru is None or lama is None:
        return {'persen': None, 'label': None}
    if (mu_baru or 'IDR') != (mu_lama or 'IDR'):
        return {'persen': None, 'label': 'Mata uang beda'}
    if lama > 0:
        return {'persen': (baru - lama) / lama * 100, 'label': 'Berbalik rugi' if baru < 0 else None}
    if baru > 0:
        return {'persen': None, 'label': 'Turnaround'}
    if baru > lama:
        return {'persen': None, 'label': 'Rugi menyempit'}
    if baru < lama:
        return {'persen': None, 'label': 'Rugi melebar'}
    return {'persen': None, 'label': 'Tetap rugi' if baru < 0 else None}


def cagr_periode(tahunan, akhir, n, kunci):
    """CAGR n tahun dari data FY: tahunan = {tahun: {kunci: nilai asli, 'mu': mata uang}}, berakhir di tahun `akhir`.
    {'persen': float|None, 'label': str|None}; None bila data kurang, nilai awal/akhir <= 0, atau mata uang berganti."""
    if akhir is None:
        return {'persen': None, 'label': None}
    a, b = tahunan.get(akhir - n), tahunan.get(akhir)
    if not a or not b or a.get(kunci) is None or b.get(kunci) is None:
        return {'persen': None, 'label': f'Data FY kurang dari {n + 1} tahun'}
    mu = {tahunan[t].get('mu', 'IDR') for t in range(akhir - n, akhir + 1) if t in tahunan}
    if len(mu) > 1:
        return {'persen': None, 'label': 'Mata uang berganti'}
    if a[kunci] <= 0 or b[kunci] <= 0:
        return {'persen': None, 'label': 'Nilai awal/akhir negatif'}
    return {'persen': cagr(a[kunci], b[kunci], n) * 100, 'label': None}


def label_potensi(potensi):
    if potensi is None:
        return None
    return 'UNDERVALUED' if potensi > 50 else ('SLIGHTLY UNDERVALUED' if potensi > 0 else 'OVERVALUED')


def _hasil(kode, nama, nilai, harga, cocok, alasan, asumsi, mos_target):
    out = {'metode': kode, 'nama': nama, 'nilai_wajar': None, 'mos_persen': None, 'potensi_persen': None,
           'label': None, 'memenuhi_mos': None, 'cocok': cocok, 'catatan': alasan, 'asumsi': asumsi}
    if nilai is None or nilai <= 0 or not harga or harga <= 0:
        return out
    mos = (nilai - harga) / nilai * 100
    pot = (nilai / harga - 1) * 100
    out.update(nilai_wajar=round(nilai, 2), mos_persen=round(mos, 2), potensi_persen=round(pot, 2),
               label=label_potensi(pot), memenuhi_mos=mos >= mos_target)
    return out


def cagr(awal, akhir, tahun):
    if awal is None or akhir is None or awal <= 0 or akhir <= 0 or tahun <= 0:
        return None
    return (akhir / awal) ** (1.0 / tahun) - 1


def hitung_nilai_wajar(*, harga, eps, bvps, laba_cagr, roe, dps, laba_3th_positif=None, ekuitas_naik_3th=None,
                       roe_3th_di_atas_10=None, param=None):
    """Hitung kelima metode. eps/bvps dalam Rp per lembar; laba_cagr & roe berupa pecahan (0.15 = 15%).
    Kembalikan {'harga', 'metode': [..5 dict..], 'rata_mos_persen', 'param'}; metode tak terhitung berisi None."""
    p = dict(DEFAULT)
    p.update({k: v for k, v in (param or {}).items() if v is not None})
    mt = p['mos_target']
    g_persen = None if laba_cagr is None else min(laba_cagr * 100, p['batas_growth'])
    roe_c = None if roe is None else min(roe, p['batas_roe'])

    # 1. EPS Growth
    v1 = None
    if eps and eps > 0 and bvps is not None and g_persen is not None:
        tumbuh, total = eps, 0.0
        for _ in range(5):
            tumbuh *= 1 + g_persen / 100
            total += tumbuh
        v1 = total / (1 + p['inflasi'] / 100) ** 5 + bvps
    m1 = _hasil('eps_growth', 'EPS Growth', v1, harga, laba_3th_positif,
                "Cocok bila laba bersih positif 3 tahun terakhir.",
                {'eps': eps, 'bvps': bvps, 'g_persen': g_persen, 'inflasi_persen': p['inflasi']}, mt)

    # 2. Book Value
    v2 = None
    if bvps and bvps > 0 and roe_c is not None and roe_c > 0:
        v2 = bvps * (1 + roe_c) ** 5
    m2 = _hasil('book_value', 'Book Value', v2, harga, ekuitas_naik_3th,
                "Cocok bila laba berfluktuasi namun ekuitas tumbuh stabil 3 tahun terakhir.",
                {'bvps': bvps, 'roe_persen': None if roe_c is None else roe_c * 100}, mt)

    # 3. ROE
    v3, pbv_wajar = None, None
    if bvps and bvps > 0 and roe_c is not None:
        pbv_wajar = roe_c * 10 if roe_c > 0.10 else 1.0
        v3 = pbv_wajar * bvps
    m3 = _hasil('roe', 'ROE', v3, harga, roe_3th_di_atas_10,
                "Cocok bila ROE stabil > 10% selama 3 tahun terakhir.",
                {'bvps': bvps, 'roe_persen': None if roe_c is None else roe_c * 100, 'pbv_wajar': pbv_wajar}, mt)

    # 4. DDM
    k = p['rf'] + p['beta'] * p['mrp']
    g = p['pertumbuhan_dividen']
    v4 = None
    if dps and dps > 0 and k > g:
        v4 = dps * (1 + g) / (k - g)
    m4 = _hasil('ddm', 'Dividend Discount Model', v4, harga, bool(dps and dps > 0),
                "Hanya untuk emiten yang membagikan dividen; sangat sensitif terhadap k - g.",
                {'dps': dps, 'k_persen': k * 100, 'g_persen': g * 100, 'rf_persen': p['rf'] * 100,
                 'beta': p['beta'], 'mrp_persen': p['mrp'] * 100}, mt)

    # 5. Graham
    v5 = None
    if eps and eps > 0 and p['yield_aaa'] > 0:
        v5 = eps * (p['graham_konstanta'] + p['graham_g']) * p['rf'] / p['yield_aaa']
    m5 = _hasil('graham', 'Benjamin Graham', v5, harga, eps is not None and eps > 0,
                "Rumus Graham versi cheat sheet: EPS x (7 + g) x Rf / Yield AAA.",
                {'eps': eps, 'g': p['graham_g'], 'rf_persen': p['rf'] * 100, 'yield_aaa_persen': p['yield_aaa'] * 100}, mt)

    metode = [m1, m2, m3, m4, m5]
    layak = [m['mos_persen'] for m in metode if m['mos_persen'] is not None and m['cocok']]
    return {
        'harga': harga, 'metode': metode,
        'rata_mos_persen': round(sum(layak) / len(layak), 2) if layak else None,
        'jumlah_metode_cocok': len(layak),
        'param': p,
    }


def skrining(m):
    """m: dict metrik emiten -> hasil 9 kriteria.

    Kunci m: laba_tumbuh (bool|None, pendapatan DAN laba naik), kas_growth, ekuitas_growth (pecahan|None),
             npm, per, pbv, pcf, der, roe (angka|None), der_berlaku (bool).
    Setiap kriteria -> {'kode','nama','lulus': True|False|None,'nilai'}; None = data tak tersedia / tak berlaku.
    """
    def ya(cond, nilai):
        return None if nilai is None else bool(cond)

    hasil = []
    hasil.append(('pertumbuhan_laba', m.get('laba_tumbuh'), m.get('laba_tumbuh')))
    kg = m.get('kas_growth')
    hasil.append(('kas_tumbuh', kg, None if kg is None else kg > 0))
    eg = m.get('ekuitas_growth')
    hasil.append(('ekuitas_tumbuh', eg, None if eg is None else eg > 0))
    v = m.get('npm')
    hasil.append(('npm', v, ya(v is not None and v > 10, v)))
    v = m.get('per')
    hasil.append(('per', v, ya(v is not None and 0 < v < 10, v)))
    v = m.get('pbv')
    hasil.append(('pbv', v, ya(v is not None and 0 < v < 2, v)))
    v = m.get('pcf')
    hasil.append(('pcf', v, ya(v is not None and 0 < v < 10, v)))
    v = m.get('der')
    if m.get('der_berlaku', True):
        hasil.append(('der', v, ya(v is not None and 0 <= v < 1, v)))
    else:
        hasil.append(('der', v, None))
    v = m.get('roe')
    hasil.append(('roe', v, ya(v is not None and v > 15, v)))

    nama = dict(KRITERIA)
    daftar = [{'kode': k, 'nama': nama[k], 'nilai': (None if isinstance(n, bool) else n), 'lulus': l}
              for k, n, l in hasil]
    lulus = sum(1 for d in daftar if d['lulus'] is True)
    berlaku = sum(1 for d in daftar if d['lulus'] is not None)
    return {'kriteria': daftar, 'jumlah_lulus': lulus, 'jumlah_dinilai': berlaku, 'jumlah_total': len(daftar)}


# ---------- PEG ----------

BATAS_GROWTH_PEG = DEFAULT['batas_growth']   # % ; default sama dengan 'Batas growth laba' di Ubah asumsi (bisa diubah per permintaan)


def label_peg(peg):
    if peg is None:
        return None
    if peg < 0.5:
        return 'SANGAT MURAH'
    if peg < 1.0:
        return 'MURAH'
    if peg <= 1.5:
        return 'WAJAR'
    if peg <= 2.0:
        return 'AGAK MAHAL'
    return 'MAHAL'


def hitung_peg(*, harga, per, eps, laba_cagr, laba_yoy, roe, dps, batas_growth=None, info_per=None):
    """PEG = PER / pertumbuhan laba tahunan (%). Mengukur apakah PER sejalan dengan growth.

    Tiga ukuran growth:
      - cagr : CAGR laba bersih historis (pecahan)
      - yoy  : pertumbuhan laba terkini vs tahun lalu (pecahan)
      - sgr  : sustainable growth = ROE x (1 - payout), kemampuan tumbuh dari laba ditahan (pecahan)
    Growth acuan = median dari growth positif yang tersedia, tiap growth dipotong maks `batas_growth` (%), yaitu
    'Batas growth laba' yang sama dengan metode EPS Growth. `per` = PER yang dipakai (rata-rata 3 tahun bila ada);
    `info_per` = rincian PER untuk ditampilkan.
    PEG < 1: PER lebih murah dari growth-nya; ~1: wajar; > 1,5: mahal terhadap growth.
    PER wajar (PEG=1) = growth acuan (dalam %) ; harga wajar PEG=1 = EPS x growth acuan.
    """
    batas = BATAS_GROWTH_PEG if batas_growth is None else float(batas_growth)
    payout = None
    if dps is not None and eps and eps > 0:
        payout = max(0.0, min(dps / eps, 1.0))
    # tanpa data dividen dianggap seluruh laba ditahan
    sgr = None
    if roe is not None and roe > 0:
        sgr = roe * (1.0 if payout is None else (1 - payout))

    def persen(g):
        return None if g is None else g * 100.0

    sumber = [('cagr', 'CAGR laba historis', persen(laba_cagr)),
              ('yoy', 'Pertumbuhan laba terkini (YoY)', persen(laba_yoy)),
              ('sgr', 'Sustainable growth (ROE x retensi)', persen(sgr))]
    baris = []
    for kode, nama, g in sumber:
        peg = None
        if per is not None and per > 0 and g is not None and g > 0:
            peg = per / min(g, batas)
        baris.append({'kode': kode, 'nama': nama, 'growth_persen': None if g is None else round(g, 2),
                      'growth_dipakai_persen': None if g is None else round(min(g, batas), 2),
                      'peg': None if peg is None else round(peg, 2), 'label': label_peg(peg)})
    valid = sorted(min(b['growth_persen'], batas) for b in baris
                   if b['growth_persen'] is not None and b['growth_persen'] > 0)
    acuan = None
    if valid:
        m = len(valid) // 2
        acuan = valid[m] if len(valid) % 2 else (valid[m - 1] + valid[m]) / 2
    peg = per / acuan if (per is not None and per > 0 and acuan) else None
    harga_wajar = eps * acuan if (eps and eps > 0 and acuan) else None
    potensi = (harga_wajar / harga - 1) * 100 if (harga_wajar and harga and harga > 0) else None
    if peg is not None:
        catatan = (f"PER {per:.1f}x{' (rata-rata 3 tahun)' if (info_per or {}).get('rata3') is not None else ''} dengan growth acuan {acuan:.1f}%/tahun -> PEG {peg:.2f}. "
                   "PEG < 1 berarti PER lebih rendah dari pertumbuhan labanya; > 1,5 berarti pasar sudah membayar growth lebih mahal.")
    elif per is None or per <= 0:
        catatan = "PEG tidak dihitung: PER tidak valid (laba negatif / harga belum ada)."
    else:
        catatan = "PEG tidak dihitung: tidak ada growth laba positif yang bisa dijadikan acuan."
    return {
        'harga': harga, 'per': None if per is None else round(per, 2),
        'growth_acuan_persen': None if acuan is None else round(acuan, 2),
        'peg': None if peg is None else round(peg, 2), 'label': label_peg(peg),
        'per_wajar': None if acuan is None else round(acuan, 2),
        'harga_wajar_peg1': None if harga_wajar is None else round(harga_wajar, 2),
        'potensi_persen': None if potensi is None else round(potensi, 2),
        'payout_persen': None if payout is None else round(payout * 100, 2),
        'batas_growth_persen': batas,
        'per_rata3': (info_per or {}).get('rata3'), 'per_sekarang': (info_per or {}).get('sekarang'),
        'per_tahun': (info_per or {}).get('tahun', []),
        'rincian': baris, 'catatan': catatan,
    }


# ---------- Riwayat tahunan ----------

def riwayat_tahunan(laporan, T, tahunan, harga, harga_th, dps_th):
    """Riwayat tahunan (Q4) + periode terkini: angka dasar, per saham, pertumbuhan, dan rasio."""
    def ann(x, k):
        v = x.get(k)
        return None if v is None else v * x['faktor']

    def bagi(a, b, kali=1.0):
        return None if (a is None or not b) else a / b * kali

    baris = []
    for x in laporan:
        if not (x['periode'] == 'Q4' or x is T):
            continue
        pr = tahunan.get(x['tahun'] - 1)
        laba, rev, ek, saham = ann(x, 'laba'), ann(x, 'rev'), x['ekuitas'], x['saham']
        eps = bagi(laba, saham)
        bvps = bagi(ek, saham)
        eps_p = bagi(ann(pr, 'laba'), pr['saham']) if pr else None
        h = harga if x is T else harga_th.get(x['tahun'])
        g = lambda a, b: None if (a is None or b is None) else _tumbuh(a, b)       # noqa: E731
        baris.append({
            'periode': f"{x['tahun']} {x['periode']}", 'pendapatan': rev, 'laba': laba, 'ekuitas': ek,
            'kas': x['kas'], 'cfo': ann(x, 'cfo'),
            'roe_persen': (laba / ek * 100) if (ek and ek > 0 and laba is not None) else None,
            'eps': eps, 'bvps': bvps, 'dps': dps_th.get(x['tahun']),
            'growth_pendapatan': g(rev, ann(pr, 'rev') if pr else None),
            'growth_laba': g(laba, ann(pr, 'laba') if pr else None),
            'growth_eps': g(eps, eps_p),
            'growth_ekuitas': g(ek, pr['ekuitas'] if pr else None),
            'npm_persen': bagi(laba, rev, 100.0) if (rev and rev > 0) else None,
            'der': bagi(x['liab'], x.get('ekuitas_tot', ek)) if (x.get('ekuitas_tot', ek) and x.get('ekuitas_tot', ek) > 0) else None,
            'per': (h / eps) if (h and eps and eps > 0) else None,
            'pbv': (h / bvps) if (h and bvps and bvps > 0) else None,
            # PER/PBV berbasis harga AKHIR TAHUN (untuk statistik historis; baris tahun penuh saja)
            'per_akhir_th': (harga_th.get(x['tahun']) / eps) if (x['periode'] == 'Q4' and harga_th.get(x['tahun']) and eps and eps > 0) else None,
            'pbv_akhir_th': (harga_th.get(x['tahun']) / bvps) if (x['periode'] == 'Q4' and harga_th.get(x['tahun']) and bvps and bvps > 0) else None,
        })
    return baris[-16:]


def _buang_pencilan(vals, min_titik):
    """Buang pencilan (pagar Tukey: di luar Q1 - 1.5 IQR .. Q3 + 1.5 IQR) bila titik >= 6 dan sisanya masih >= min_titik.
    Contoh: PER tahun dengan laba nyaris nol (mis. 1.500x) merusak rata-rata & std. Mengembalikan (dipakai, dibuang)."""
    if len(vals) < 6:
        return list(vals), []
    from statistics import quantiles
    q1, _, q3 = quantiles(vals, n=4, method='inclusive')
    iqr = q3 - q1
    bawah, atas = q1 - 1.5 * iqr, q3 + 1.5 * iqr
    dipakai = [x for x in vals if bawah <= x <= atas]
    if len(dipakai) < min_titik or len(dipakai) == len(vals):
        return list(vals), []
    return dipakai, sorted(x for x in vals if not bawah <= x <= atas)


def statistik_rasio_historis(riwayat, eps, bvps, per_now, pbv_now, min_titik=4):
    """Rata-rata dan simpangan baku (sampel) PER & PBV akhir tahun, beserta harga yang tersirat pada pita +-1/+-2 std.

    Pencilan (mis. PER ribuan kali karena laba nyaris nol) dikeluarkan lebih dulu agar rata-rata & std tidak melenceng.
    Harga tersirat = level rasio x EPS (PER) atau x BVPS (PBV) periode terkini. Level yang jatuh <= 0 (rata-rata - k x std
    dengan sebaran sangat lebar) tidak bermakna -> None. Mengembalikan {'per': {...} | None, 'pbv': {...} | None};
    None bila titik historis < min_titik."""
    from math import sqrt

    def satu(kunci, dasar, sekarang):
        semua = [r[kunci] for r in riwayat if r.get(kunci) is not None and r[kunci] > 0]
        if len(semua) < min_titik or not dasar or dasar <= 0:
            return None
        vals, dibuang = _buang_pencilan(semua, min_titik)
        n = len(vals)
        m = sum(vals) / n
        sd = sqrt(sum((x - m) ** 2 for x in vals) / (n - 1))
        level = {'minus2': m - 2 * sd, 'minus1': m - sd, 'rata': m, 'plus1': m + sd, 'plus2': m + 2 * sd}
        level = {k: (lv if lv > 0 else None) for k, lv in level.items()}
        z = None if (not sd or sekarang is None) else (sekarang - m) / sd
        return {
            'n': n, 'n_awal': len(semua), 'dibuang': dibuang, 'rata': m, 'std': sd, 'sekarang': sekarang, 'z': z,
            'minimum': min(vals), 'maksimum': max(vals),
            'level': level, 'harga': {k: (None if lv is None else lv * dasar) for k, lv in level.items()},
        }
    return {'per': satu('per_akhir_th', eps, per_now), 'pbv': satu('pbv_akhir_th', bvps, pbv_now)}
