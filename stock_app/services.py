"""Logika analitik lintas sektor (dipakai view; tanpa dependensi DRF).

Alur baca-bandingkan:
  1. 'umum'     : angka generik dari RingkasanKeuangan (sama untuk semua sektor)  -> bisa dibandingkan antar sektor
  2. 'spesifik' : rasio khas tipe laporan (bank / asuransi / pembiayaan / standar) -> bandingkan dalam satu tipe
  3. 'kpi'      : indikator sektoral dari NilaiKPI (SSSG, cash cost, ARPU, dst.)   -> bandingkan dalam satu kelompok usaha
  4. 'pasar'    : PER, PBV, dividend yield dari harga terakhir
"""
from datetime import timedelta
from decimal import Decimal

from django.core.exceptions import ObjectDoesNotExist
from django.db.models import Sum
from django.utils import timezone

from .models import IndikatorMakro, NilaiKPI, NilaiMakro, RingkasanKeuangan, _anual, _pct

BATAS_EMITEN_BANDING = 50

# ---------- konfigurasi metrik ----------

# Rasio spesifik per tipe laporan keuangan (nama = property pada model spesifik).
SPESIFIK_METRIK = {
    'PERBANKAN': [
        'nim_persen', 'npl_gross_persen', 'npl_net_persen', 'car_persen', 'ldr_persen', 'casa_persen',
        'cost_to_income_persen', 'bopo_persen', 'cost_of_credit_persen', 'coverage_persen', 'fee_based_income_persen',
    ],
    'ASURANSI': [
        'loss_ratio_persen', 'expense_ratio_persen', 'combined_ratio_persen', 'retensi_premi_persen',
        'yield_investasi_persen', 'rbc_persen',
    ],
    'PEMBIAYAAN': ['npf_persen', 'coverage_persen', 'der', 'nim_persen', 'cost_of_credit_persen', 'opex_ratio_persen'],
}
RELASI_SPESIFIK = {
    'PERBANKAN': 'laporan_perbankan',
    'ASURANSI': 'laporan_asuransi',
    'PEMBIAYAAN': 'laporan_pembiayaan',
}

# Arah "lebih baik" untuk peringkat. Metrik tanpa arah tegas (mis. LDR) tidak diperingkat.
ARAH_UMUM = {
    'roe_tahunan_persen': 'desc', 'roa_tahunan_persen': 'desc', 'net_margin_persen': 'desc',
    'yoy_pendapatan_persen': 'desc', 'yoy_laba_persen': 'desc',
    'per': 'asc', 'pbv': 'asc', 'dividend_yield_persen': 'desc',
}
ARAH_SPESIFIK = {
    'STANDAR': {
        'gross_margin_persen': 'desc', 'operating_margin_persen': 'desc', 'ebitda_margin_persen': 'desc',
        'der': 'asc', 'der_berbunga': 'asc', 'current_ratio': 'desc', 'net_debt_ebitda': 'asc',
    },
    'PERBANKAN': {
        'nim_persen': 'desc', 'npl_gross_persen': 'asc', 'npl_net_persen': 'asc', 'car_persen': 'desc',
        'casa_persen': 'desc', 'cost_to_income_persen': 'asc', 'bopo_persen': 'asc',
        'cost_of_credit_persen': 'asc', 'coverage_persen': 'desc', 'fee_based_income_persen': 'desc',
    },
    'ASURANSI': {
        'loss_ratio_persen': 'asc', 'expense_ratio_persen': 'asc', 'combined_ratio_persen': 'asc',
        'yield_investasi_persen': 'desc', 'rbc_persen': 'desc',
    },
    'PEMBIAYAAN': {
        'npf_persen': 'asc', 'coverage_persen': 'desc', 'der': 'asc', 'nim_persen': 'desc',
        'cost_of_credit_persen': 'asc', 'opex_ratio_persen': 'asc',
    },
}


# ---------- utilitas ----------

def aman(getter):
    """Panggil getter; None bila relasi OneToOne balik belum ada."""
    try:
        return getter()
    except ObjectDoesNotExist:
        return None


def _f(nilai, digit=2):
    return round(float(nilai), digit) if nilai is not None else None


def _s(nilai):
    return str(nilai) if nilai is not None else None


# ---------- pasar (PER, PBV, dividend yield) ----------

def hitung_pasar(emiten, harga, laporan):
    """Metrik berbasis harga. Memakai RingkasanKeuangan sehingga berlaku untuk semua sektor."""
    pasar = {
        'harga': _s(harga.close) if harga else None,
        'tanggal_harga': harga.tanggal if harga else None,
        'per': None, 'pbv': None, 'dividend_yield_persen': None,
        'basis_laporan': None, 'dianualisasi': None, 'eps_tahunan': None, 'bvps': None, 'jumlah_saham': None,
        'eps_disesuaikan': None, 'per_disesuaikan': None,
        'catatan': "PER memakai EPS yang dianualisasi dari laporan terbaru (laba bersih pemilik induk; versi \"disesuaikan\" mengeluarkan penghasilan/beban lain-lain non-operasional dan lebih mencerminkan earning power; kasar untuk bisnis musiman).",
    }
    if not harga or not harga.close:
        return pasar

    ringkasan = aman(lambda: laporan.ringkasan) if laporan else None
    if ringkasan:
        eps = ringkasan.eps_tahunan
        eps_adj = ringkasan.eps_tahunan_disesuaikan
        bvps = ringkasan.bvps
        if laporan.mata_uang != 'IDR':     # laporan USD: ubah ke rupiah dengan kurs dari laporan; cadangan kurs makro akhir periode
            k = laporan.kurs_idr()
            if k is None:
                from .management.analisis_cheatsheet import _kurs_pada, _kurs_usd
                k = _kurs_pada(_kurs_usd(), laporan.periode_laporan)
            eps = eps * Decimal(str(k)) if (eps is not None and k) else None
            eps_adj = eps_adj * Decimal(str(k)) if (eps_adj is not None and k) else None
            bvps = bvps * Decimal(str(k)) if (bvps is not None and k) else None
        pasar['basis_laporan'] = f"{laporan.tahun} {laporan.periode}"
        pasar['dianualisasi'] = laporan.periode != 'Q4'
        pasar['eps_tahunan'] = _f(eps)
        pasar['eps_disesuaikan'] = _f(eps_adj)
        pasar['bvps'] = _f(bvps)
        pasar['jumlah_saham'] = _f(ringkasan.jumlah_lembar_saham)
        if eps and eps > 0:
            pasar['per'] = _f(harga.close / eps)
        if eps_adj and eps_adj > 0:
            pasar['per_disesuaikan'] = _f(harga.close / eps_adj)
        if bvps and bvps > 0:
            pasar['pbv'] = _f(harga.close / bvps)

    terakhir = emiten.riwayat_dividen.first()
    if terakhir:
        total_dps = (
            emiten.riwayat_dividen.filter(tahun_fiskal=terakhir.tahun_fiskal)
            .aggregate(t=Sum('dividen_per_saham'))['t']
        )
        if total_dps:
            pasar['dividend_yield_persen'] = _f(total_dps / harga.close * 100)
    return pasar


# ---------- rasio spesifik per tipe laporan ----------

def ringkas_spesifik(laporan):
    """Rasio khas tipe laporan. Mengembalikan dict {nama_metrik: float|None}."""
    tipe = laporan.tipe_laporan

    if tipe == 'STANDAR':
        lr = aman(lambda: laporan.laporan_laba_rugi)
        nr = aman(lambda: laporan.neraca)
        d = {}
        if lr:
            ebitda = lr.ebitda
            d['gross_margin_persen'] = _f(lr.gross_margin)
            d['operating_margin_persen'] = _f(lr.operating_margin)
            d['ebitda_margin_persen'] = _f(_pct(ebitda, lr.penjualan))
            if nr and ebitda is not None:
                ebitda_tahunan = _anual(ebitda, laporan.jumlah_bulan)
                d['net_debt_ebitda'] = _f(nr.utang_bersih / ebitda_tahunan) if ebitda_tahunan and ebitda_tahunan > 0 else None
        if nr:
            ek_total = nr.total_ekuitas if nr.total_ekuitas else nr._ekuitas_pemilik
            d['der'] = _f(nr.total_utang / ek_total) if (ek_total and ek_total > 0 and nr.total_utang is not None) else None
            d['der_berbunga'] = _f(nr.der)     # utang berbunga / total ekuitas
            d['current_ratio'] = _f(nr.current_ratio)
        return d

    nama_relasi = RELASI_SPESIFIK.get(tipe)
    if not nama_relasi:
        return {}
    lap = aman(lambda: getattr(laporan, nama_relasi))
    if not lap:
        return {}
    return {nama: _f(getattr(lap, nama, None)) for nama in SPESIFIK_METRIK[tipe]}


# ---------- KPI sektoral ----------

def kpi_terbaru(emiten, sampai=None, kode=None):
    """KPI level perusahaan terbaru per kode (tanggal data <= `sampai` bila diberikan)."""
    qs = NilaiKPI.objects.filter(emiten=emiten, aset__isnull=True).select_related('kpi')
    if sampai:
        qs = qs.filter(tanggal_data__lte=sampai)
    if kode:
        qs = qs.filter(kpi__kode__in=kode)
    hasil = {}
    for n in qs.order_by('kpi_id', '-tanggal_data'):
        if n.kpi.kode not in hasil:
            hasil[n.kpi.kode] = {
                'nama': n.kpi.nama, 'satuan': n.kpi.satuan, 'arah_baik': n.kpi.arah_baik,
                'nilai': _f(n.nilai, 4), 'tanggal_data': n.tanggal_data,
            }
    return hasil


# ---------- tren satu emiten ----------

def bangun_tren(emiten, limit=24):
    """Riwayat ringkasan generik per periode (lama -> baru) dengan pertumbuhan YoY.
    Satu query; YoY dihitung dari data yang sama di memori."""
    data = list(
        RingkasanKeuangan.objects.filter(laporan_keuangan__emiten=emiten)
        .select_related('laporan_keuangan')
        .order_by('laporan_keuangan__tahun', 'laporan_keuangan__periode')
    )
    peta = {(r.laporan_keuangan.tahun, r.laporan_keuangan.periode): r for r in data}
    hasil = []
    for r in data:
        lap = r.laporan_keuangan
        lalu = peta.get((lap.tahun - 1, lap.periode))
        hasil.append({
            'laporan_id': lap.id, 'tahun': lap.tahun, 'periode': lap.periode,
            'periode_laporan': lap.periode_laporan, 'mata_uang': lap.mata_uang, 'skala': lap.skala,
            'sumber': r.sumber,
            'pendapatan_total': _s(r.pendapatan_total),
            'laba_bersih_induk': _s(r.laba_bersih_induk),
            'total_aset': _s(r.total_aset),
            'total_ekuitas_induk': _s(r.total_ekuitas_induk),
            'net_margin_persen': _f(r.net_margin_persen),
            'roe_tahunan_persen': _f(r.roe_tahunan_persen),
            'roa_tahunan_persen': _f(r.roa_tahunan_persen),
            'eps_tahunan': _f(r.eps_tahunan),
            'bvps': _f(r.bvps),
            'yoy_pendapatan_persen': _f(RingkasanKeuangan.pertumbuhan(
                r.pendapatan_total, lalu.pendapatan_total if lalu else None)),
            'yoy_laba_persen': _f(RingkasanKeuangan.pertumbuhan(
                r.laba_bersih_induk, lalu.laba_bersih_induk if lalu else None)),
        })
    return hasil[-limit:]


# ---------- perbandingan lintas emiten ----------

def _nilai_metrik(baris, metrik):
    if metrik.startswith('kpi:'):
        k = (baris.get('kpi') or {}).get(metrik[4:])
        return k['nilai'] if k else None
    for blok in ('umum', 'pasar', 'spesifik'):
        d = baris.get(blok) or {}
        if d.get(metrik) is not None:
            return d[metrik]
    return None


def _peringkat(baris_list, arah_map):
    hasil = {}
    for metrik, arah in arah_map.items():
        nilai = [(b['emiten'], _nilai_metrik(b, metrik)) for b in baris_list]
        nilai = [(kode, v) for kode, v in nilai if v is not None]
        if len(nilai) >= 2:
            hasil[metrik] = [kode for kode, _ in sorted(nilai, key=lambda x: x[1], reverse=(arah == 'desc'))]
    return hasil


def bangun_banding(emiten_qs, tahun=None, periode=None, urut=None, arah=None, kpi_kode=None):
    """Bandingkan beberapa emiten dalam satu response.

    - tahun/periode diisi  -> semua emiten dibandingkan pada periode yang sama (disarankan)
    - tidak diisi          -> laporan terbaru tiap emiten (periode bisa berbeda; lihat `periode_sama`)
    Peringkat spesifik hanya dihitung bila seluruh emiten bertipe laporan sama; peringkat KPI hanya
    untuk KPI yang tersedia pada >= 2 emiten."""
    baris_list = []
    for e in emiten_qs.select_related('klasifikasi')[:BATAS_EMITEN_BANDING]:
        lap_qs = e.laporan_keuangan.select_related(
            'emiten', 'ringkasan', 'laporan_laba_rugi', 'neraca',
            'laporan_perbankan', 'laporan_asuransi', 'laporan_pembiayaan',
        )
        if tahun:
            lap_qs = lap_qs.filter(tahun=tahun)
        if periode:
            lap_qs = lap_qs.filter(periode=periode)
        lap = lap_qs.first()
        harga = e.harga_harian.first()
        ringkasan = aman(lambda: lap.ringkasan) if lap else None

        umum = None
        if ringkasan:
            lalu = RingkasanKeuangan.objects.filter(
                laporan_keuangan__emiten=e,
                laporan_keuangan__tahun=lap.tahun - 1,
                laporan_keuangan__periode=lap.periode,
            ).first()
            umum = {
                'pendapatan_total': _s(ringkasan.pendapatan_total),
                'laba_bersih_induk': _s(ringkasan.laba_bersih_induk),
                'total_aset': _s(ringkasan.total_aset),
                'total_ekuitas_induk': _s(ringkasan.total_ekuitas_induk),
                'net_margin_persen': _f(ringkasan.net_margin_persen),
                'roe_tahunan_persen': _f(ringkasan.roe_tahunan_persen),
                'roa_tahunan_persen': _f(ringkasan.roa_tahunan_persen),
                'der_total': _f(ringkasan.der_total),
                'eps_tahunan': _f(ringkasan.eps_tahunan),
                'bvps': _f(ringkasan.bvps),
                'yoy_pendapatan_persen': _f(RingkasanKeuangan.pertumbuhan(
                    ringkasan.pendapatan_total, lalu.pendapatan_total if lalu else None)),
                'yoy_laba_persen': _f(RingkasanKeuangan.pertumbuhan(
                    ringkasan.laba_bersih_induk, lalu.laba_bersih_induk if lalu else None)),
            }

        baris_list.append({
            'emiten': e.emiten,
            'nama': e.nama,
            'kelompok_usaha': e.kelompok_usaha,
            'tipe_laporan': e.tipe_laporan,
            'sektor': e.klasifikasi.sektor if e.klasifikasi else None,
            'laporan': {
                'id': lap.id, 'tahun': lap.tahun, 'periode': lap.periode, 'periode_laporan': lap.periode_laporan,
                'mata_uang': lap.mata_uang, 'skala': lap.skala,
            } if lap else None,
            'umum': umum,
            'pasar': hitung_pasar(e, harga, lap),
            'spesifik': ringkas_spesifik(lap) if lap else {},
            'kpi': kpi_terbaru(e, sampai=lap.periode_laporan if lap else None, kode=kpi_kode),
        })

    # --- peringkat ---
    peringkat = {'umum': _peringkat(baris_list, ARAH_UMUM)}
    tipe_set = {b['tipe_laporan'] for b in baris_list}
    if len(tipe_set) == 1:
        tipe = next(iter(tipe_set))
        peringkat['spesifik'] = _peringkat(baris_list, ARAH_SPESIFIK.get(tipe, {}))
    arah_kpi = {}
    for b in baris_list:
        for kode, k in (b['kpi'] or {}).items():
            if k['arah_baik'] in ('TINGGI', 'RENDAH'):
                arah_kpi[f'kpi:{kode}'] = 'desc' if k['arah_baik'] == 'TINGGI' else 'asc'
    peringkat['kpi'] = _peringkat(baris_list, arah_kpi)

    # --- urutan baris ---
    urut = urut or 'roe_tahunan_persen'
    if arah not in ('asc', 'desc'):
        semua_arah = {**ARAH_UMUM, **arah_kpi}
        if len(tipe_set) == 1:
            semua_arah.update(ARAH_SPESIFIK.get(next(iter(tipe_set)), {}))
        arah = semua_arah.get(urut, 'desc')
    ada = [b for b in baris_list if _nilai_metrik(b, urut) is not None]
    kosong = [b for b in baris_list if _nilai_metrik(b, urut) is None]
    ada.sort(key=lambda b: _nilai_metrik(b, urut), reverse=(arah == 'desc'))

    periode_set = {(b['laporan']['tahun'], b['laporan']['periode']) for b in baris_list if b['laporan']}
    return {
        'filter': {'tahun': tahun, 'periode': periode, 'urut': urut, 'arah': arah},
        'periode_sama': len(periode_set) <= 1,
        'tipe_laporan': sorted(tipe_set),
        'peringkat': peringkat,
        'baris': ada + kosong,
    }


# ---------- indikator makro (mingguan) ----------

PERIODE_PERUBAHAN = {'1w': 1, '4w': 4, '13w': 13, '52w': 52}
BATAS_USANG_HARI = {'HARIAN': 14, 'MINGGUAN': 14, 'BULANAN': 50}


def hitung_perubahan(titik, minggu):
    """Perubahan nilai terkini terhadap nilai `minggu` minggu sebelumnya (pengamatan terdekat yang sudah ada).
    titik: [(minggu_mulai, tanggal_data, nilai)] urut menaik. Mengembalikan {'selisih', 'persen'} atau None."""
    if len(titik) < 2:
        return None
    akhir = titik[-1]
    batas = akhir[0] - timedelta(weeks=minggu)
    acuan = None
    for t in titik:
        if t[0] <= batas:
            acuan = t
        else:
            break
    if acuan is None:
        return None
    selisih = float(akhir[2]) - float(acuan[2])
    persen = selisih / abs(float(acuan[2])) * 100 if float(acuan[2]) != 0 else None
    return {'selisih': round(selisih, 4), 'persen': round(persen, 2) if persen is not None else None}


def ringkas_satu(info, titik, hari_ini, jumlah_seri=26):
    """Ringkasan satu indikator dari deret mingguannya (fungsi murni, mudah diuji).
    info: dict atribut indikator; titik: [(minggu_mulai, tanggal_data, nilai)] urut menaik."""
    hasil = dict(info)
    if not titik:
        hasil.update(ada_data=False, nilai=None, tanggal_data=None, minggu_mulai=None, hari_sejak_data=None,
                     usang=True, perubahan={}, tertinggi_52w=None, terendah_52w=None, posisi_52w_persen=None, seri=[])
        return hasil
    akhir = titik[-1]
    hari = (hari_ini - akhir[1]).days
    setahun = [float(t[2]) for t in titik if t[0] >= akhir[0] - timedelta(weeks=52)]
    tinggi, rendah = max(setahun), min(setahun)
    posisi = round((float(akhir[2]) - rendah) / (tinggi - rendah) * 100, 1) if tinggi != rendah else None
    hasil.update(
        ada_data=True,
        nilai=round(float(akhir[2]), 4),
        tanggal_data=akhir[1].isoformat(),
        minggu_mulai=akhir[0].isoformat(),
        hari_sejak_data=hari,
        usang=hari > BATAS_USANG_HARI.get(info.get('frekuensi_asli'), 14),
        perubahan={nama: hitung_perubahan(titik, n) for nama, n in PERIODE_PERUBAHAN.items()},
        tertinggi_52w=round(tinggi, 4),
        terendah_52w=round(rendah, 4),
        posisi_52w_persen=posisi,
        seri=[{'minggu': t[0].isoformat(), 'nilai': round(float(t[2]), 4)} for t in titik[-jumlah_seri:]] if jumlah_seri else [],
    )
    return hasil


def ringkas_makro(kategori=None, jumlah_seri=26, sertakan_nonaktif=False, hari_ini=None):
    """Nilai terkini + perubahan + mini-grafik untuk semua indikator makro, dari database (1-2 query)."""
    hari_ini = hari_ini or timezone.localdate()
    qs = IndikatorMakro.objects.all()
    if not sertakan_nonaktif:
        qs = qs.filter(is_aktif=True)
    if kategori:
        qs = qs.filter(kategori=kategori)
    indikator = list(qs)
    if not indikator:
        return {'tanggal': hari_ini.isoformat(), 'indikator': []}

    # ambil ~1 tahun + cadangan; indikator yang datanya lebih tua dari itu diambil terpisah
    deret = {i.id: [] for i in indikator}
    batas = hari_ini - timedelta(weeks=60)
    baris = (NilaiMakro.objects.filter(indikator__in=indikator, minggu_mulai__gte=batas)
             .order_by('indikator_id', 'minggu_mulai')
             .values_list('indikator_id', 'minggu_mulai', 'tanggal_data', 'nilai'))
    for iid, minggu, tgl, nilai in baris:
        deret[iid].append((minggu, tgl, nilai))
    for i in indikator:
        if not deret[i.id]:
            lama = list(NilaiMakro.objects.filter(indikator=i).order_by('-minggu_mulai')
                        .values_list('minggu_mulai', 'tanggal_data', 'nilai')[:60])
            deret[i.id] = lama[::-1]

    hasil = []
    for i in indikator:
        info = dict(
            id=i.id, kode=i.kode, nama=i.nama, kategori=i.kategori, kategori_display=i.get_kategori_display(),
            satuan=i.satuan, sumber=i.sumber, frekuensi_asli=i.frekuensi_asli, deskripsi=i.deskripsi,
            is_aktif=i.is_aktif,
            terakhir_sinkron=i.terakhir_sinkron.isoformat() if i.terakhir_sinkron else None,
            status_sinkron=i.status_sinkron, pesan_sinkron=i.pesan_sinkron,
        )
        hasil.append(ringkas_satu(info, deret[i.id], hari_ini, jumlah_seri))
    return {'tanggal': hari_ini.isoformat(), 'indikator': hasil}
