"""Screener 9 kriteria & Nilai Wajar (metodologi Cheat Sheet) di atas data database.

Logika hitung murni ada di valuasi_cheatsheet.py; modul ini hanya mengambil data (beberapa query massal,
tanpa N+1) lalu menyusun metrik per emiten.
"""
from collections import defaultdict

from django.db.models import Max, OuterRef, Q, Subquery, Sum
from django.db.models.functions import Substr

from .eps_hitung import laba_induk_disesuaikan
from ..models import HargaSaham, LaporanKeuangan, NilaiMakro, ProfilPerusahaan, RiwayatDividen
from .valuasi_cheatsheet import (KRITERIA, cagr, hitung_nilai_wajar, hitung_peg, riwayat_tahunan, skrining,
                                 statistik_rasio_historis, _tumbuh)

BULAN = LaporanKeuangan.JUMLAH_BULAN
URUT_PERIODE = {'Q1': 1, 'Q2': 2, 'Q3': 3, 'Q4': 4}
KATA_DER_TIDAK_BERLAKU = ('construction', 'investment', 'bank')


def _f(x):
    return None if x is None else float(x)


def _bulat(x, d=2):
    return None if x is None else round(float(x), d)


def _kurs_usd():
    """[(tanggal, USDIDR)] urut naik dari indikator makro USDIDR (untuk laporan berdenominasi USD)."""
    return [(t, float(v)) for t, v in NilaiMakro.objects.filter(indikator__kode='USDIDR')
            .order_by('tanggal_data').values_list('tanggal_data', 'nilai')]


def _kurs_pada(kurs, tgl):
    if not kurs:
        return None
    pilih = kurs[0][1]
    for t, v in kurs:
        if tgl is None or t <= tgl:
            pilih = v
        else:
            break
    return pilih


def _muat_laporan(ids):
    kurs = None
    rows = LaporanKeuangan.objects.filter(emiten_id__in=ids).values(
        'emiten_id', 'tahun', 'periode', 'skala', 'mata_uang', 'periode_laporan', 'kurs_laporan',
        'laporan_laba_rugi__penjualan', 'laporan_laba_rugi__laba_bersih', 'laporan_laba_rugi__laba_bersih_induk',
        'laporan_laba_rugi__penghasilan_lainnya', 'laporan_laba_rugi__beban_lainnya',
        'neraca__kas', 'neraca__total_aset', 'neraca__total_utang', 'neraca__total_ekuitas',
        'neraca__ekuitas_induk', 'neraca__jumlah_lembar_saham', 'laporan_arus_kas__arus_kas_operasi',
    )
    per_emiten = defaultdict(list)
    for r in rows:
        skala = float(r['skala'] or 1)
        if r['mata_uang'] == 'USD':      # laporan USD dikonversi ke rupiah: kurs dari laporan, cadangan kurs USDIDR akhir periode
            k_idr = float(r['kurs_laporan']) if r['kurs_laporan'] else None
            if k_idr is None:
                if kurs is None:
                    kurs = _kurs_usd()
                k_idr = _kurs_pada(kurs, r['periode_laporan'])
            if k_idr is None:
                continue                 # tanpa kurs tidak bisa dibandingkan dengan harga (Rp): lewati
            skala *= k_idr
        laba = r['laporan_laba_rugi__laba_bersih_induk']
        if laba is None:
            laba = r['laporan_laba_rugi__laba_bersih']
        laba_adj = None if r['laporan_laba_rugi__laba_bersih'] is None else laba_induk_disesuaikan(
            r['laporan_laba_rugi__laba_bersih'], r['laporan_laba_rugi__laba_bersih_induk'],
            r['laporan_laba_rugi__penghasilan_lainnya'], r['laporan_laba_rugi__beban_lainnya'])
        ek = r['neraca__ekuitas_induk']
        if ek is None:
            ek = r['neraca__total_ekuitas']
        bulan = BULAN.get(r['periode'], 12)
        k = lambda v: None if v is None else float(v) * skala   # noqa: E731
        per_emiten[r['emiten_id']].append({
            'tahun': r['tahun'], 'periode': r['periode'], 'bulan': bulan, 'faktor': 12.0 / bulan,
            'rev': k(r['laporan_laba_rugi__penjualan']), 'laba': k(laba), 'laba_adj': k(laba_adj), 'kas': k(r['neraca__kas']),
            'aset': k(r['neraca__total_aset']), 'liab': k(r['neraca__total_utang']), 'ekuitas': k(ek),
            'ekuitas_tot': k(r['neraca__total_ekuitas']) if r['neraca__total_ekuitas'] is not None else k(ek),
            'saham': _f(r['neraca__jumlah_lembar_saham']), 'cfo': k(r['laporan_arus_kas__arus_kas_operasi']),
        })
    return per_emiten


def _muat_dps(ids):
    dps = {}
    for r in (RiwayatDividen.objects.filter(emiten_id__in=ids)
              .values('emiten_id', 'tahun_fiskal').annotate(t=Sum('dividen_per_saham')).order_by('emiten_id', 'tahun_fiskal')):
        dps[r['emiten_id']] = (r['tahun_fiskal'], float(r['t'] or 0))     # terakhir menimpa -> tahun terbesar
    return dps


def _muat_harga_tahun(ids):
    """{emiten_id: {tahun: close terakhir di tahun itu}} untuk seluruh riwayat (statistik PER/PBV historis).

    Tanggal terakhir per (emiten, tahun) dicari di database (GROUP BY), lalu hanya baris-baris itu yang dimuat;
    sebelumnya seluruh riwayat harian dimuat ke Python, yang lambat bila riwayat harga sudah panjang."""
    out = defaultdict(dict)
    akhir = set(HargaSaham.objects.filter(emiten_id__in=ids)
                .annotate(th=Substr('tanggal', 1, 4)).values('emiten_id', 'th')   # 'YYYY' (SQLite menyimpan tanggal sebagai teks)
                .annotate(t=Max('tanggal')).values_list('emiten_id', 't'))
    if not akhir:
        return out
    tanggal = {t for _, t in akhir}
    for emiten_id, tgl, close in (HargaSaham.objects.filter(emiten_id__in=ids, tanggal__in=tanggal)
                                  .values_list('emiten_id', 'tanggal', 'close')):
        if (emiten_id, tgl) in akhir:
            out[emiten_id][tgl.year] = float(close)
    return out


def _muat_dps_tahun(ids):
    """{emiten_id: {tahun_fiskal: total dividen per saham}}."""
    out = defaultdict(dict)
    for r in (RiwayatDividen.objects.filter(emiten_id__in=ids).values('emiten_id', 'tahun_fiskal')
              .annotate(t=Sum('dividen_per_saham'))):
        out[r['emiten_id']][r['tahun_fiskal']] = float(r['t'] or 0)
    return out


def _der_berlaku(e):
    if e.kelompok_usaha == 'PERBANKAN':
        return False
    kl = e.klasifikasi
    teks = ' '.join(filter(None, [kl.subsektor, kl.industri, kl.subindustri] if kl else [])).lower()
    return not any(kata in teks for kata in KATA_DER_TIDAK_BERLAKU)


def _ringkas_emiten(e, laporan, harga, tgl_harga, dps_info, param=None, harga_th=None, dps_th=None):
    """Hitung metrik + skrining + nilai wajar satu emiten. None bila belum ada laporan."""
    if not laporan:
        return None
    laporan = sorted(laporan, key=lambda x: (x['tahun'], URUT_PERIODE.get(x['periode'], 0)))
    T = laporan[-1]
    tahunan = {x['tahun']: x for x in laporan if x['periode'] == 'Q4'}
    prior = tahunan.get(T['tahun'] - 1)
    ft = T['faktor']

    def ann(x, k):
        v = x.get(k)
        return None if v is None else v * x['faktor']

    laba_t, rev_t, cfo_t = ann(T, 'laba'), ann(T, 'rev'), ann(T, 'cfo')
    saham = T['saham'] or None
    eps = laba_t / saham if (laba_t is not None and saham) else None
    laba_adj_t = ann(T, 'laba_adj')
    eps_adj = laba_adj_t / saham if (laba_adj_t is not None and saham) else None
    bvps = T['ekuitas'] / saham if (T['ekuitas'] is not None and saham) else None
    cfps = cfo_t / saham if (cfo_t is not None and saham) else None
    npm = laba_t / rev_t * 100 if (laba_t is not None and rev_t and rev_t > 0) else None
    roe = laba_t / T['ekuitas'] * 100 if (laba_t is not None and T['ekuitas'] and T['ekuitas'] > 0) else None
    ek_tot = T.get('ekuitas_tot', T['ekuitas'])     # DER sama dengan tab Keuangan: total liabilitas / total ekuitas
    der = T['liab'] / ek_tot if (T['liab'] is not None and ek_tot and ek_tot > 0) else None

    rev_g = _tumbuh(rev_t, prior['rev'] * prior['faktor']) if prior and prior['rev'] is not None else None
    laba_g = _tumbuh(laba_t, prior['laba'] * prior['faktor']) if prior and prior['laba'] is not None else None
    kas_g = _tumbuh(T['kas'], prior['kas']) if prior else None
    ek_g = _tumbuh(T['ekuitas'], prior['ekuitas']) if prior else None
    laba_tumbuh = None if (rev_g is None or laba_g is None) else (rev_g > 0 and laba_g > 0)

    metrik = {
        'per': None if not (harga and eps and eps > 0) else harga / eps,
        'pbv': None if not (harga and bvps and bvps > 0) else harga / bvps,
        'pcf': None if not (harga and cfps and cfps > 0) else harga / cfps,
        'der': der, 'roe': roe, 'npm': npm,
        'laba_tumbuh': laba_tumbuh, 'kas_growth': kas_g, 'ekuitas_growth': ek_g,
        'der_berlaku': _der_berlaku(e),
    }
    sk = skrining(metrik)

    # 3 periode tahunan terakhir (tahun-1, tahun-2 penuh + periode terkini setahun)
    seri3 = [tahunan.get(T['tahun'] - 2), prior, T] if T['periode'] != 'Q4' else [tahunan.get(T['tahun'] - 2), tahunan.get(T['tahun'] - 1), T]
    seri3 = [x for x in seri3 if x]
    laba_3 = [ann(x, 'laba') for x in seri3]
    ek_3 = [x['ekuitas'] for x in seri3]
    roe_3 = [(ann(x, 'laba') / x['ekuitas']) if (x['ekuitas'] and x['ekuitas'] > 0 and ann(x, 'laba') is not None) else None for x in seri3]
    punya3 = len(seri3) == 3
    laba_3th_pos = punya3 and all(v is not None and v > 0 for v in laba_3)
    ek_naik = punya3 and all(v is not None for v in ek_3) and ek_3[0] <= ek_3[1] <= ek_3[2]
    roe_10 = punya3 and all(v is not None and v > 0.10 for v in roe_3)

    # CAGR laba: dari tahun pertama dengan laba positif hingga periode terkini (dianualisasi)
    pos = sorted((th, x['laba']) for th, x in tahunan.items() if x['laba'] and x['laba'] > 0 and th < T['tahun'])
    laba_cagr = None
    if pos and laba_t and laba_t > 0:
        laba_cagr = cagr(pos[0][1], laba_t, T['tahun'] - pos[0][0])

    dps = None
    if dps_info and dps_info[1] > 0:
        dps = dps_info[1]
    valu = hitung_nilai_wajar(
        harga=harga, eps=eps, bvps=bvps, laba_cagr=laba_cagr, roe=(roe / 100 if roe is not None else None), dps=dps,
        laba_3th_positif=laba_3th_pos, ekuitas_naik_3th=ek_naik, roe_3th_di_atas_10=roe_10, param=param,
    )
    # PER rata-rata 3 tahun: harga akhir tiap tahun / EPS tahun itu (periode terkini memakai harga sekarang)
    harga_th = harga_th or {}
    per_tahun = []
    for x in seri3:
        eps_x = (ann(x, 'laba') / x['saham']) if (x['saham'] and ann(x, 'laba') is not None) else None
        h_x = harga if x is T else harga_th.get(x['tahun'])
        per_x = (h_x / eps_x) if (h_x and eps_x and eps_x > 0) else None
        per_tahun.append({'periode': f"{x['tahun']} {x['periode']}", 'harga': h_x, 'eps': eps_x, 'per': _bulat(per_x)})
    per_valid = [r['per'] for r in per_tahun if r['per'] is not None]
    per_rata3 = _bulat(sum(per_valid) / len(per_valid)) if per_valid else None
    per_pakai = per_rata3 if per_rata3 is not None else metrik['per']
    peg = hitung_peg(
        harga=harga, per=per_pakai, eps=eps, laba_cagr=laba_cagr, laba_yoy=laba_g,
        roe=(roe / 100 if roe is not None else None), dps=dps,
        batas_growth=valu['param']['batas_growth'],      # sama dengan 'Batas growth laba' di Ubah asumsi
        info_per={'rata3': per_rata3, 'sekarang': _bulat(metrik['per']), 'tahun': per_tahun},
    )
    riwayat_hasil = riwayat_tahunan(laporan, T, tahunan, harga, harga_th, dps_th or {})
    return {
        'peg': peg,
        'periode_acuan': f"{T['tahun']} {T['periode']}", 'dianualisasi': T['periode'] != 'Q4',
        'eps': eps, 'bvps': bvps, 'cfps': cfps, 'dps': dps, 'laba_cagr': laba_cagr, 'saham': saham,
        'eps_disesuaikan': eps_adj, 'per_disesuaikan': None if not (harga and eps_adj and eps_adj > 0) else harga / eps_adj,
        'pertumbuhan': {'pendapatan': rev_g, 'laba': laba_g, 'kas': kas_g, 'ekuitas': ek_g},
        'metrik': metrik, 'skrining': sk, 'nilai_wajar': valu,
        'riwayat': riwayat_hasil,
        'rasio_historis': statistik_rasio_historis(riwayat_hasil, eps, bvps, metrik['per'], metrik['pbv']),
    }


def _harga_terakhir(qs):
    sub = HargaSaham.objects.filter(emiten=OuterRef('pk')).order_by('-tanggal')
    return qs.annotate(_harga=Subquery(sub.values('close')[:1]), _tgl=Subquery(sub.values('tanggal')[:1]))


def bangun_screener(qs, p):
    """qs: queryset ProfilPerusahaan. p: query params (QueryDict-like)."""
    qs = _harga_terakhir(qs.select_related('klasifikasi'))
    emiten = list(qs)
    ids = [e.id for e in emiten]
    lap, dps = _muat_laporan(ids), _muat_dps(ids)
    hth, dth = _muat_harga_tahun(ids), _muat_dps_tahun(ids)
    wajib = [k.strip() for k in (p.get('wajib') or '').split(',') if k.strip()]
    kode_valid = {k for k, _ in KRITERIA}
    wajib = [k for k in wajib if k in kode_valid]
    min_lulus = int(p.get('min_lulus') or 0)
    mos_min = float(p['mos_min']) if p.get('mos_min') not in (None, '') else None

    baris = []
    for e in emiten:
        harga = _f(e._harga)
        r = _ringkas_emiten(e, lap.get(e.id), harga, e._tgl, dps.get(e.id), harga_th=hth.get(e.id), dps_th=dth.get(e.id))
        if r is None:
            continue
        sk, nw = r['skrining'], r['nilai_wajar']
        status = {k['kode']: k['lulus'] for k in sk['kriteria']}
        if sk['jumlah_lulus'] < min_lulus:
            continue
        if any(status.get(k) is not True for k in wajib):
            continue
        if mos_min is not None and (nw['rata_mos_persen'] is None or nw['rata_mos_persen'] < mos_min):
            continue
        m = r['metrik']
        baris.append({
            'emiten': e.emiten, 'nama': e.nama, 'kelompok_usaha': e.kelompok_usaha,
            'sektor': e.klasifikasi.sektor if e.klasifikasi else None,
            'subsektor': e.klasifikasi.subsektor if e.klasifikasi else None,
            'harga': harga, 'tanggal_harga': e._tgl, 'periode_acuan': r['periode_acuan'],
            'peg': r['peg']['peg'], 'peg_label': r['peg']['label'], 'growth_acuan_persen': r['peg']['growth_acuan_persen'],
            'per': _bulat(m['per']), 'pbv': _bulat(m['pbv']), 'pcf': _bulat(m['pcf']), 'der': _bulat(m['der']),
            'roe_persen': _bulat(m['roe']), 'npm_persen': _bulat(m['npm']),
            'pertumbuhan_laba_persen': None if r['pertumbuhan']['laba'] is None else _bulat(r['pertumbuhan']['laba'] * 100),
            'kriteria': status, 'jumlah_lulus': sk['jumlah_lulus'], 'jumlah_dinilai': sk['jumlah_dinilai'],
            'mos_rata_persen': nw['rata_mos_persen'], 'jumlah_metode_cocok': nw['jumlah_metode_cocok'],
        })

    urut = (p.get('urut') or 'jumlah_lulus').strip()
    boleh = {'emiten', 'jumlah_lulus', 'mos_rata_persen', 'peg', 'per', 'pbv', 'roe_persen', 'npm_persen', 'der', 'harga'}
    if urut not in boleh:
        urut = 'jumlah_lulus'
    arah_asc = (p.get('arah') or ('asc' if urut in ('emiten', 'per', 'pbv', 'der', 'peg') else 'desc')).lower() == 'asc'
    ada = [b for b in baris if b[urut] is not None]
    kosong = [b for b in baris if b[urut] is None]
    ada.sort(key=lambda b: (b[urut], b['emiten']) if urut != 'jumlah_lulus' else (b['jumlah_lulus'], b['mos_rata_persen'] or -1e9), reverse=not arah_asc)
    hasil = ada + kosong
    limit = max(1, min(int(p.get('limit') or 200), 1000))
    return {
        'jumlah_dianalisis': len(emiten), 'jumlah_cocok': len(hasil), 'ditampilkan': min(limit, len(hasil)),
        'kriteria': [{'kode': k, 'nama': n} for k, n in KRITERIA],
        'data': hasil[:limit],
    }


def bangun_nilai_wajar(emiten, param=None):
    """Detail nilai wajar & skrining satu emiten (param: override asumsi dari query)."""
    qs = _harga_terakhir(ProfilPerusahaan.objects.filter(pk=emiten.pk).select_related('klasifikasi'))
    e = qs.get()
    lap, dps = _muat_laporan([e.id]), _muat_dps([e.id])
    hth, dth = _muat_harga_tahun([e.id]), _muat_dps_tahun([e.id])
    r = _ringkas_emiten(e, lap.get(e.id), _f(e._harga), e._tgl, dps.get(e.id), param=param,
                        harga_th=hth.get(e.id), dps_th=dth.get(e.id))
    if r is None:
        return {'emiten': e.emiten, 'nama': e.nama, 'tersedia': False,
                'detail': "Belum ada laporan keuangan. Jalankan import_cheatsheet atau isi Data Manual."}
    r.update({'emiten': e.emiten, 'nama': e.nama, 'tersedia': True,
              'harga': _f(e._harga), 'tanggal_harga': e._tgl, 'kriteria_daftar': [{'kode': k, 'nama': n} for k, n in KRITERIA]})
    return r
