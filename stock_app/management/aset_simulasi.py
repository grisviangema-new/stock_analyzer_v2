"""Kinerja per aset operasional (tahap 3) dan simulator aset/proyek baru (tahap 4).

Dua bagian:
1. KINERJA ASET: baris Breakdown yang diberi tautan `aset_operasional` dijumlahkan per aset -> pendapatan, beban pokok,
   margin, aset, liabilitas, kontribusi, perputaran aset, pendapatan per kapasitas (kapasitas dari MetrikAset).
2. SIMULATOR: skenario berbasis ASUMSI (bukan prakiraan) untuk satu aset baru (mis. kapal baru): pendapatan, biaya,
   penyusutan, bunga, pajak, laba bersih, arus kas, NPV, IRR, payback, DSCR, dan dampak ke DER emiten (pro forma).
   Patokan harga/biaya/capex diambil dari median aset emiten sendiri yang sejenis.

Fungsi murni (tanpa Django) ada di bagian atas; pemuat data Django di bagian bawah. Semua uang dalam satuan penuh
mata uang laporan (nilai x skala).
"""
import math
from statistics import median

URUT = {'Q1': 1, 'Q2': 2, 'Q3': 3, 'Q4': 4}
BULAN = {'Q1': 3, 'Q2': 6, 'Q3': 9, 'Q4': 12}
PRIORITAS_KAPASITAS = ['KAPASITAS_PRODUKSI', 'KAPASITAS_TERPASANG', 'JUMLAH_FASILITAS']
KATEGORI_PRIORITAS = ['PRODUK', 'LAINNYA', 'GEOGRAFI', 'PELANGGAN', 'MATA_UANG']


def _f(x):
    try:
        return None if x is None else float(x)
    except (TypeError, ValueError):
        return None


def _bagi(a, b):
    if a is None or not b:
        return None
    return a / b


# ======================================================================
# 1. KINERJA PER ASET
# ======================================================================
def jumlah_per_item(rows, item):
    """Jumlah nominal satu item (PENJUALAN/COGS/ASET/LIABILITAS) dari baris milik satu aset.
    Satu aset bisa punya beberapa kategori (mis. PRODUK dan GEOGRAFI) yang menjumlah ke total yang sama; agar tidak
    dobel, dipakai satu kategori saja: yang totalnya terbesar (seri dengan urutan PRIORITAS)."""
    per_kat = {}
    for r in rows:
        if r['item'] != item or r.get('nominal') is None:
            continue
        per_kat[r['kategori']] = per_kat.get(r['kategori'], 0.0) + r['nominal']
    if not per_kat:
        return None
    urut = sorted(per_kat, key=lambda k: (-abs(per_kat[k]),
                                          KATEGORI_PRIORITAS.index(k) if k in KATEGORI_PRIORITAS else 99))
    return per_kat[urut[0]]


def kinerja_aset(rows_per_aset, info_aset, kapasitas, total_penjualan, bulan):
    """rows_per_aset: {aset_id: [baris Breakdown {item, kategori, nominal}]}; info_aset: {aset_id: {nama, jenis, status,
    komoditas}}; kapasitas: {aset_id: {'nilai','satuan','jenis','utilisasi'}}; total_penjualan: penjualan laporan (penuh).
    bulan: jumlah bulan periode (3/6/9/12) untuk menahunkan. Hasil diurutkan menurut pendapatan."""
    faktor = 12.0 / bulan if bulan else 1.0
    out = []
    for aid, rows in rows_per_aset.items():
        info = info_aset.get(aid, {})
        pend = jumlah_per_item(rows, 'PENJUALAN')
        cogs = jumlah_per_item(rows, 'COGS')
        aset = jumlah_per_item(rows, 'ASET')
        liab = jumlah_per_item(rows, 'LIABILITAS')
        kap = kapasitas.get(aid) or {}
        kv = kap.get('nilai')
        laba_kotor = None if pend is None or cogs is None else pend - cogs
        pend_th = None if pend is None else pend * faktor
        cogs_th = None if cogs is None else cogs * faktor
        out.append({
            'aset_id': aid, 'nama': info.get('nama', f'Aset {aid}'), 'jenis': info.get('jenis'),
            'status': info.get('status'), 'komoditas': info.get('komoditas', ''),
            'pendapatan': pend, 'cogs': cogs, 'laba_kotor': laba_kotor, 'margin_kotor': _bagi(laba_kotor, pend),
            'aset': aset, 'liabilitas': liab,
            'kontribusi_pendapatan': _bagi(pend, total_penjualan),
            'pendapatan_setahun': pend_th, 'cogs_setahun': cogs_th,
            'perputaran_aset': _bagi(pend_th, aset),
            'laba_kotor_atas_aset': _bagi(None if laba_kotor is None else laba_kotor * faktor, aset),
            'kapasitas': kv, 'kapasitas_satuan': kap.get('satuan'), 'kapasitas_jenis': kap.get('jenis'),
            'utilisasi': kap.get('utilisasi'),
            'pendapatan_per_kapasitas': _bagi(pend_th, kv),
            'cogs_per_kapasitas': _bagi(cogs_th, kv),
            'aset_per_kapasitas': _bagi(aset, kv),
            'pembiayaan_atas_aset': _bagi(liab, aset),
        })
    out.sort(key=lambda a: (a['pendapatan'] is None, -(a['pendapatan'] or 0)))
    return out


def patokan_dari_aset(daftar, jenis=None):
    """Median dari aset emiten yang sejenis & punya kapasitas. Kapasitas harus satu satuan (dipilih satuan terbanyak).
    Mengembalikan None bila tidak ada data."""
    cocok = [a for a in daftar if a.get('kapasitas') and a.get('pendapatan_per_kapasitas')
             and (jenis is None or a.get('jenis') == jenis)]
    if not cocok:
        return None
    hitung = {}
    for a in cocok:
        hitung[a['kapasitas_satuan']] = hitung.get(a['kapasitas_satuan'], 0) + 1
    satuan = max(hitung, key=lambda s: hitung[s])
    cocok = [a for a in cocok if a['kapasitas_satuan'] == satuan]

    def med(kunci):
        v = [a[kunci] for a in cocok if a.get(kunci) is not None]
        return median(v) if v else None

    util = med('utilisasi')
    pend_kap = med('pendapatan_per_kapasitas')
    cogs_kap = med('cogs_per_kapasitas')
    # harga per unit yang DIPAKAI = pendapatan per kapasitas / utilisasi (bila utilisasi diketahui)
    harga = pend_kap / util if pend_kap and util else pend_kap
    biaya = cogs_kap / util if cogs_kap and util else cogs_kap
    return {
        'jumlah_aset': len(cocok), 'aset': [a['nama'] for a in cocok], 'kapasitas_satuan': satuan, 'jenis': jenis,
        'utilisasi': util, 'harga_per_unit': harga, 'biaya_per_unit': biaya,
        'pendapatan_per_kapasitas': pend_kap, 'cogs_per_kapasitas': cogs_kap,
        'capex_per_kapasitas': med('aset_per_kapasitas'),
        'margin_kotor': med('margin_kotor'),
        'catatan': ("Patokan = median aset emiten sendiri. Capex per kapasitas memakai NILAI BUKU aset (sudah disusutkan) "
                    "sehingga biasanya lebih rendah dari harga aset baru; sesuaikan dengan harga pasar."
                    + ("" if util else " Utilisasi aset tidak tercatat, sehingga dianggap 100% saat menurunkan harga per unit.")),
    }


# ======================================================================
# 2. SIMULATOR ASET BARU
# ======================================================================
DEFAULT = dict(utilisasi=0.85, biaya_variabel=0.0, biaya_tetap=0.0, umur=20, porsi_utang=0.7, bunga=0.08, tenor=10,
               rampup=2, konstruksi=0, pajak=0.22, diskonto=0.10, kenaikan_harga=0.0, kenaikan_biaya=0.0,
               nilai_sisa=0.0, sumber_ekuitas='kas')


def irr(arus, lo=-0.95, hi=10.0):
    """IRR dengan bisection; None bila tidak ada pergantian tanda."""
    def npv(r):
        return sum(c / (1 + r) ** t for t, c in enumerate(arus))
    if not arus or not any(c < 0 for c in arus) or not any(c > 0 for c in arus):
        return None
    flo, fhi = npv(lo), npv(hi)
    if flo * fhi > 0:
        return None
    for _ in range(200):
        mid = (lo + hi) / 2
        fm = npv(mid)
        if abs(fm) < 1e-6:
            return mid
        if flo * fm < 0:
            hi, fhi = mid, fm
        else:
            lo, flo = mid, fm
    return (lo + hi) / 2


def payback(arus):
    """Tahun (pecahan) kumulatif arus kas pertama kali >= 0; None bila tidak pernah."""
    kum = 0.0
    for t, c in enumerate(arus):
        sebelum = kum
        kum += c
        if t > 0 and kum >= 0 > sebelum and c > 0:
            return t - 1 + (-sebelum) / c
    return None


def _inti(p):
    """Satu putaran simulasi. `p` sudah lengkap (pecahan, bukan persen). Mengembalikan (tahunan, ringkasan)."""
    kap, harga, capex = p['kapasitas'], p['harga'], p['capex']
    K, umur = int(p['konstruksi']), int(p['umur'])
    utang0 = capex * p['porsi_utang']
    ekuitas0 = capex - utang0
    sisa = utang0
    cicilan = utang0 / p['tenor'] if p['tenor'] else utang0
    susut = capex / umur if umur else 0.0
    tahunan = []
    ufcf = [-capex]
    efcf = [-ekuitas0]
    for y in range(1, K + umur + 1):
        n = y - K                                         # tahun operasi ke-n (<=0 : masa konstruksi)
        bunga = sisa * p['bunga']
        pokok = min(sisa, cicilan) if n >= 1 else 0.0
        if n >= 1:
            util = p['utilisasi'] * (min(1.0, n / p['rampup']) if p['rampup'] > 0 else 1.0)
            vol = kap * util
            ih = (1 + p['kenaikan_harga']) ** (n - 1)
            ib = (1 + p['kenaikan_biaya']) ** (n - 1)
            pend = vol * harga * ih
            var = vol * p['biaya_variabel'] * ib
            tetap = p['biaya_tetap'] * ib
        else:
            util = vol = pend = var = tetap = 0.0
        ebitda = pend - var - tetap
        dep = susut if n >= 1 else 0.0
        ebit = ebitda - dep
        ebt = ebit - bunga
        pajak = max(0.0, ebt) * p['pajak']
        bersih = ebt - pajak
        ufcf.append(ebitda - max(0.0, ebit) * p['pajak'] + (p['nilai_sisa'] if y == K + umur else 0.0))
        efcf.append(bersih + dep - pokok + (p['nilai_sisa'] if y == K + umur else 0.0))
        sisa -= pokok
        tahunan.append({
            'tahun': y, 'tahun_operasi': n if n >= 1 else 0, 'utilisasi': util, 'volume': vol, 'pendapatan': pend,
            'biaya_variabel': var, 'biaya_tetap': tetap, 'ebitda': ebitda, 'penyusutan': dep, 'ebit': ebit,
            'bunga': bunga, 'laba_sebelum_pajak': ebt, 'pajak': pajak, 'laba_bersih': bersih, 'cicilan_pokok': pokok,
            'sisa_utang': sisa, 'fcf_proyek': ufcf[-1], 'fcf_ekuitas': efcf[-1],
            'dscr': (ebitda / (bunga + pokok)) if (bunga + pokok) > 0 and n >= 1 else None,
        })
    npv = sum(c / (1 + p['diskonto']) ** t for t, c in enumerate(ufcf))
    npv_e = sum(c / (1 + p['diskonto']) ** t for t, c in enumerate(efcf))
    ns = max(1, math.ceil(p['rampup']))
    stabil = next((t for t in tahunan if t['tahun_operasi'] == ns), None)
    if stabil is None:
        stabil = tahunan[-1]
    dscr = [t['dscr'] for t in tahunan if t['dscr'] is not None and t['cicilan_pokok'] > 0]
    ring = {
        'npv_proyek': npv, 'npv_ekuitas': npv_e, 'irr_proyek': irr(ufcf), 'irr_ekuitas': irr(efcf),
        'payback_proyek_tahun': payback(ufcf), 'payback_ekuitas_tahun': payback(efcf),
        'modal_sendiri': ekuitas0, 'utang_baru': utang0, 'capex': capex,
        'tahun_stabil': stabil['tahun_operasi'], 'pendapatan_stabil': stabil['pendapatan'], 'ebitda_stabil': stabil['ebitda'],
        'laba_bersih_stabil': stabil['laba_bersih'], 'bunga_stabil': stabil['bunga'],
        'roi_ekuitas_stabil': _bagi(stabil['laba_bersih'], ekuitas0),
        'roic_stabil': _bagi(stabil['ebit'] * (1 - p['pajak']), capex),
        'margin_ebitda_stabil': _bagi(stabil['ebitda'], stabil['pendapatan']),
        'dscr_min': min(dscr) if dscr else None,
        'laba_bersih_total': sum(t['laba_bersih'] for t in tahunan),
    }
    return tahunan, ring


def pro_forma(ring, dasar, p):
    """Dampak ke emiten bila skenario terjadi. `dasar`: penjualan_setahun, ebitda_setahun, laba_bersih_setahun,
    utang_berbunga, kas, ekuitas (semua penuh, satu mata uang dengan skenario)."""
    if not dasar:
        return None
    ub, kas, eq = dasar.get('utang_berbunga'), dasar.get('kas'), dasar.get('ekuitas')
    utang_baru, modal = ring['utang_baru'], ring['modal_sendiri']
    saham = p['sumber_ekuitas'] == 'saham'
    out = {'sumber_modal_sendiri': 'saham baru' if saham else 'kas internal'}
    if ub is not None and eq:
        ub2 = ub + utang_baru
        eq2 = eq + (modal if saham else 0.0)
        kas2 = None if kas is None else kas - (0.0 if saham else modal)
        out.update({
            'der_sebelum': _bagi(ub, eq), 'der_sesudah': _bagi(ub2, eq2),
            'utang_berbunga_sebelum': ub, 'utang_berbunga_sesudah': ub2,
            'kas_sebelum': kas, 'kas_sesudah': kas2,
            'utang_neto_sebelum': None if kas is None else ub - kas,
            'utang_neto_sesudah': None if kas2 is None else ub2 - kas2,
        })
        e0 = dasar.get('ebitda_setahun')
        if e0 is not None and out.get('utang_neto_sesudah') is not None:
            out['utang_neto_per_ebitda_sebelum'] = _bagi(out['utang_neto_sebelum'], e0)
            out['utang_neto_per_ebitda_sesudah_stabil'] = _bagi(out['utang_neto_sesudah'], e0 + ring['ebitda_stabil'])
        out['der_sesudah_stabil'] = _bagi(ub2, eq2 + ring['laba_bersih_stabil'])
    for kunci in ('penjualan', 'ebitda', 'laba_bersih'):
        b = dasar.get(kunci + '_setahun')
        tambah = {'penjualan': ring['pendapatan_stabil'], 'ebitda': ring['ebitda_stabil'],
                  'laba_bersih': ring['laba_bersih_stabil']}[kunci]
        out[kunci + '_sebelum'] = b
        out[kunci + '_tambahan_stabil'] = tambah
        out[kunci + '_naik_persen'] = _bagi(tambah, abs(b)) if b else None
    return out


def peringatan(p, ring, pf):
    w = []
    if ring['npv_proyek'] < 0:
        w.append("NPV proyek negatif pada tingkat diskonto ini: proyek belum menutup biaya modalnya menurut asumsi yang dipakai.")
    if ring['irr_proyek'] is not None and ring['irr_proyek'] < p['diskonto']:
        w.append("IRR proyek di bawah tingkat diskonto.")
    if ring['dscr_min'] is not None and ring['dscr_min'] < 1.2:
        w.append(f"DSCR terendah {ring['dscr_min']:.2f}x (< 1,2x): arus kas operasi tipis untuk membayar bunga + cicilan.")
    if ring['payback_proyek_tahun'] is None:
        w.append("Modal proyek tidak kembali dalam umur ekonomis menurut asumsi ini.")
    if pf and pf.get('der_sesudah') is not None and pf.get('der_sebelum') is not None and pf['der_sesudah'] > pf['der_sebelum'] * 1.25:
        w.append("DER naik lebih dari 25% setelah proyek (sebelum laba proyek menambah ekuitas).")
    if p['porsi_utang'] > 0.8:
        w.append("Porsi utang di atas 80% jarang disetujui kreditur untuk satu aset.")
    if p['rampup'] <= 0:
        w.append("Tanpa masa ramp-up: aset langsung beroperasi pada utilisasi target (optimistis).")
    w.append("Ini skenario berbasis asumsi, bukan prakiraan. Pajak dihitung tanpa kompensasi rugi; modal kerja, "
             "biaya pra-operasi, kurs, dan inflasi (di luar kenaikan harga/biaya yang Anda isi) tidak dimodelkan.")
    return w


def simulasi(param, dasar=None):
    """Titik masuk murni. `param` (pecahan, bukan persen): kapasitas, harga, capex wajib; lainnya default.
    Mengembalikan dict hasil lengkap atau {'siap': False, 'pesan': ...}."""
    p = dict(DEFAULT)
    p.update({k: v for k, v in param.items() if v is not None})
    kurang = [k for k in ('kapasitas', 'harga', 'capex') if not p.get(k)]
    if kurang:
        return {'siap': False, 'pesan': "Lengkapi dulu: " + ", ".join(kurang) + "."}
    if p['umur'] < 1 or p['tenor'] < 1:
        return {'siap': False, 'pesan': "Umur ekonomis dan tenor minimal 1 tahun."}
    p['umur'] = min(int(p['umur']), 50)
    p['tenor'] = min(int(p['tenor']), p['umur'])
    p['konstruksi'] = max(0, min(int(p['konstruksi']), 10))
    p['porsi_utang'] = min(max(p['porsi_utang'], 0.0), 1.0)
    tahunan, ring = _inti(p)
    grid = []
    for fu in (0.8, 0.9, 1.0):
        baris = []
        for fh in (0.9, 1.0, 1.1):
            q = dict(p, utilisasi=min(1.0, p['utilisasi'] * fu), harga=p['harga'] * fh)
            _t, r = _inti(q)
            baris.append({'harga_faktor': fh, 'utilisasi_faktor': fu, 'npv': r['npv_proyek'], 'irr': r['irr_proyek']})
        grid.append(baris)
    pf = pro_forma(ring, dasar, p)
    return {'siap': True, 'parameter': p, 'tahunan': tahunan, 'ringkasan': ring, 'pro_forma': pf,
            'sensitivitas': grid, 'peringatan': peringatan(p, ring, pf)}


# ======================================================================
# 3. PEMUAT DJANGO
# ======================================================================
def _urut_laporan(daftar):
    return sorted(daftar, key=lambda l: (l['tahun'], URUT.get(l['periode'], 0)), reverse=True)


def _kapasitas_aset(aset_ids):
    from ..models import MetrikAset
    terbaru = {}
    for m in MetrikAset.objects.filter(aset_id__in=aset_ids).order_by('-tanggal_data', '-id'):
        terbaru.setdefault((m.aset_id, m.jenis_metrik), m)
    out = {}
    for aid in aset_ids:
        kap = next((terbaru[(aid, j)] for j in PRIORITAS_KAPASITAS if (aid, j) in terbaru), None)
        util = terbaru.get((aid, 'UTILISASI'))
        if kap is None and util is None:
            continue
        u = None
        if util is not None and util.satuan == 'PERSEN':
            u = float(util.nilai) / 100.0
        out[aid] = {'nilai': _f(kap.nilai) if kap else None, 'satuan': kap.satuan if kap else None,
                    'jenis': kap.jenis_metrik if kap else None, 'utilisasi': u}
    return out


def bangun_aset_kinerja(emiten, laporan_id=None, jenis=None):
    from ..models import AsetOperasional, LaporanKeuangan, LaporanKeuanganBreakdown

    lap = [l for l in LaporanKeuangan.objects.filter(emiten=emiten, breakdown__aset_operasional__isnull=False)
           .distinct().values('id', 'tahun', 'periode', 'mata_uang', 'skala')]
    semua_aset = list(AsetOperasional.objects.filter(emiten=emiten))
    if not lap:
        n_kap = len(_kapasitas_aset([a.id for a in semua_aset])) if semua_aset else 0
        return {'tersedia': False, 'periode_tersedia': [], 'jumlah_aset': len(semua_aset), 'aset_berkapasitas': n_kap,
                'pesan': ("Belum ada baris Breakdown yang ditautkan ke aset operasional. Di Data Manual → Rincian laporan, "
                          "isi kolom 'Aset terkait' pada baris pendapatan/beban pokok/aset/liabilitas milik aset itu "
                          "(mis. satu kapal, satu tambang, satu pabrik).")}
    lap = _urut_laporan(lap)
    tersedia = [{'id': l['id'], 'label': f"{l['periode']} {l['tahun']}", 'tahun': l['tahun'], 'periode': l['periode'],
                 'mata_uang': l['mata_uang']} for l in lap]
    pilih = next((l for l in lap if str(l['id']) == str(laporan_id)), lap[0]) if laporan_id else lap[0]
    bulan = BULAN.get(pilih['periode'], 12)

    info = {a.id: {'nama': a.nama, 'jenis': a.jenis, 'status': a.status, 'komoditas': a.komoditas} for a in semua_aset}
    ids = [l['id'] for l in lap[:12]]
    if pilih['id'] not in ids:
        ids.append(pilih['id'])
    skala = {l['id']: float(l['skala']) for l in lap}
    per_lap = {}
    for b in LaporanKeuanganBreakdown.objects.filter(laporan_keuangan_id__in=ids, aset_operasional__isnull=False).values(
            'laporan_keuangan_id', 'aset_operasional_id', 'item_yg_dibreakdown', 'kategori', 'nominal'):
        n = None if b['nominal'] is None else float(b['nominal']) * skala[b['laporan_keuangan_id']]
        per_lap.setdefault(b['laporan_keuangan_id'], {}).setdefault(b['aset_operasional_id'], []).append(
            {'item': b['item_yg_dibreakdown'], 'kategori': b['kategori'], 'nominal': n})

    total = LaporanKeuangan.objects.filter(id=pilih['id']).values('laporan_laba_rugi__penjualan').first() or {}
    total_penjualan = _f(total.get('laporan_laba_rugi__penjualan'))
    total_penjualan = None if total_penjualan is None else total_penjualan * skala[pilih['id']]

    rows_pilih = per_lap.get(pilih['id'], {})
    kap = _kapasitas_aset(list(set(info) | set(rows_pilih)))
    daftar = kinerja_aset(rows_pilih, info, kap, total_penjualan, bulan)

    riwayat = {}
    for l in reversed(lap[:12]):
        for aid, rows in per_lap.get(l['id'], {}).items():
            riwayat.setdefault(aid, []).append({
                'label': f"{l['periode']} {l['tahun']}", 'pendapatan': jumlah_per_item(rows, 'PENJUALAN'),
                'cogs': jumlah_per_item(rows, 'COGS'), 'aset': jumlah_per_item(rows, 'ASET')})
    for a in daftar:
        a['riwayat'] = riwayat.get(a['aset_id'], [])

    tertaut = sum(a['pendapatan'] or 0 for a in daftar)
    tanpa = [info[i]['nama'] for i in info if i not in rows_pilih]
    return {
        'tersedia': True, 'periode_tersedia': tersedia, 'periode': {'id': pilih['id'], 'label': f"{pilih['periode']} {pilih['tahun']}",
                                                                   'bulan': bulan, 'mata_uang': pilih['mata_uang']},
        'total_penjualan': total_penjualan, 'pendapatan_tertaut': tertaut,
        'cakupan_pendapatan': _bagi(tertaut, total_penjualan),
        'aset': daftar, 'aset_tanpa_keuangan': tanpa,
        'patokan': patokan_dari_aset(daftar, jenis), 'patokan_semua': patokan_dari_aset(daftar, None),
        'catatan': ("Pendapatan, beban pokok, aset, dan liabilitas per aset berasal dari baris Breakdown yang Anda tautkan "
                    "ke aset. Nilai periode berjalan ditahunkan (x12/bulan) untuk rasio per kapasitas dan perputaran aset."),
    }


def dasar_emiten(emiten):
    """Angka dasar setahun untuk pro forma: dari laporan terbaru yang punya laba rugi & neraca."""
    from ..models import LaporanKeuangan
    lap = [l for l in LaporanKeuangan.objects.filter(emiten=emiten, laporan_laba_rugi__isnull=False, neraca__isnull=False)
           .values('id', 'tahun', 'periode', 'mata_uang', 'skala')]
    if not lap:
        return None
    l = _urut_laporan(lap)[0]
    faktor = 12.0 / BULAN.get(l['periode'], 12)
    sk = float(l['skala'])
    v = LaporanKeuangan.objects.filter(id=l['id']).values(
        'laporan_laba_rugi__penjualan', 'laporan_laba_rugi__laba_usaha', 'laporan_laba_rugi__penyusutan_amortisasi',
        'laporan_laba_rugi__laba_bersih', 'neraca__utang_berbunga', 'neraca__kas', 'neraca__total_ekuitas').first()

    def a(k, th=False):
        x = _f(v.get(k))
        return None if x is None else x * sk * (faktor if th else 1.0)

    lu, dep = a('laporan_laba_rugi__laba_usaha', True), a('laporan_laba_rugi__penyusutan_amortisasi', True)
    return {
        'label': f"{l['periode']} {l['tahun']}", 'mata_uang': l['mata_uang'],
        'penjualan_setahun': a('laporan_laba_rugi__penjualan', True),
        'ebitda_setahun': None if lu is None else lu + (dep or 0.0),
        'laba_bersih_setahun': a('laporan_laba_rugi__laba_bersih', True),
        'utang_berbunga': a('neraca__utang_berbunga'), 'kas': a('neraca__kas'), 'ekuitas': a('neraca__total_ekuitas'),
    }


def bangun_simulasi(emiten, param, jenis=None):
    """`param` sudah berupa pecahan; nilai None diisi dari patokan aset emiten bila bisa."""
    kin = bangun_aset_kinerja(emiten, None, jenis)
    pat = (kin.get('patokan') or kin.get('patokan_semua')) if kin.get('tersedia') else None
    dasar = dasar_emiten(emiten)
    p = dict(param)
    diisi = []
    if pat:
        kap = p.get('kapasitas')
        isi = [('utilisasi', pat.get('utilisasi')), ('harga', pat.get('harga_per_unit')),
               ('biaya_variabel', pat.get('biaya_per_unit'))]
        for k, v in isi:
            if p.get(k) is None and v:
                p[k] = v
                diisi.append(k)
        if p.get('capex') is None and kap and pat.get('capex_per_kapasitas'):
            p['capex'] = pat['capex_per_kapasitas'] * kap
            diisi.append('capex')
    hasil = simulasi(p, dasar)
    hasil.update({'patokan': pat, 'dasar': dasar, 'diisi_dari_patokan': diisi,
                  'mata_uang': (dasar or {}).get('mata_uang') or ((kin.get('periode') or {}).get('mata_uang'))})
    if not kin.get('tersedia'):
        hasil['pesan_patokan'] = ("Belum ada aset yang ditautkan ke Breakdown, sehingga tidak ada patokan otomatis. "
                                  "Isi semua asumsi secara manual.")
    return hasil
