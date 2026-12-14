"""Analisis segmen & eksposur kurs dari tabel Breakdown laporan keuangan.

Bagian hitung (`analisis_segmen`, `pangsa_mata_uang`, `sensitivitas`) murni Python tanpa Django agar mudah diuji.
Loader Django ada di `bangun_segmen` (paling bawah).

Konvensi data Breakdown:
- `nominal` memakai mata uang & skala laporan induk (sama dengan angka laba rugi/neraca laporan itu);
  di sini dikalikan skala sehingga semua hasil dalam satuan penuh mata uang laporan.
- `kode_mata_uang` = mata uang asli transaksi segmen. Untuk kategori MATA_UANG, bila kosong, dibaca dari `nama_item`.
"""
import re

ITEM_URUT = ['PENJUALAN', 'COGS', 'ASET', 'LIABILITAS']
KATEGORI_URUT = ['PRODUK', 'GEOGRAFI', 'PELANGGAN', 'MATA_UANG', 'LAINNYA']
NAMA_ITEM = {'PENJUALAN': 'Pendapatan', 'COGS': 'Beban pokok', 'ASET': 'Aset', 'LIABILITAS': 'Liabilitas'}

_ALIAS_MU = {
    'IDR': 'IDR', 'RP': 'IDR', 'RUPIAH': 'IDR', 'RUPIAH INDONESIA': 'IDR', 'MATA UANG RUPIAH': 'IDR',
    'USD': 'USD', 'US$': 'USD', '$': 'USD', 'DOLAR AS': 'USD', 'DOLLAR AS': 'USD', 'DOLAR AMERIKA': 'USD',
    'DOLAR AMERIKA SERIKAT': 'USD', 'US DOLLAR': 'USD', 'US DOLAR': 'USD', 'DOLLAR': 'USD', 'DOLAR': 'USD',
    'SGD': 'SGD', 'DOLAR SINGAPURA': 'SGD', 'EUR': 'EUR', 'EURO': 'EUR',
    'CNY': 'CNY', 'RMB': 'CNY', 'YUAN': 'CNY', 'RENMINBI': 'CNY', 'JPY': 'JPY', 'YEN': 'JPY',
    'MYR': 'MYR', 'RINGGIT': 'MYR', 'AUD': 'AUD', 'DOLAR AUSTRALIA': 'AUD',
}


def kode_mu(teks):
    """Normalisasi 'Dolar AS', 'US$', 'usd' -> 'USD'. None bila kosong."""
    if teks is None:
        return None
    t = ' '.join(str(teks).upper().split())
    if not t:
        return None
    if t in _ALIAS_MU:
        return _ALIAS_MU[t]
    if len(t) == 3 and t.isalpha():
        return t
    return t[:20]


def _f(x):
    try:
        return None if x is None else float(x)
    except (TypeError, ValueError):
        return None


def _bagi(a, b):
    return None if a is None or not b else a / b


def _kunci_segmen(r):
    """Untuk GEOGRAFI, negara (bila diisi) menjadi kunci agar beberapa wilayah satu negara menyatu."""
    if r['kategori'] == 'GEOGRAFI' and r.get('negara'):
        return r['negara'].strip()
    return (r['nama'] or '').strip()


def _peta(rows, item, kategori, kunci=_kunci_segmen):
    out = {}
    for r in rows:
        if r['item'] != item or r['kategori'] != kategori or r['nominal'] is None:
            continue
        k = kunci(r)
        d = out.setdefault(k, {'nominal': 0.0, 'kuantitas': None, 'satuan': None})
        d['nominal'] += r['nominal']
        if r.get('kuantitas') is not None:
            d['kuantitas'] = (d['kuantitas'] or 0.0) + r['kuantitas']
            d['satuan'] = d['satuan'] or r.get('satuan')
    return out


def label_konsentrasi(top1, hhi):
    if top1 is None:
        return None
    if top1 >= 50 or hhi >= 0.4:
        return 'TINGGI'
    if top1 >= 30 or hhi >= 0.2:
        return 'SEDANG'
    return 'RENDAH'


def kontribusi(rows, rows_lalu=None):
    """Daftar blok {item, kategori, total, segmen[], konsentrasi} dengan persentase & perubahan vs periode pembanding."""
    blok = []
    for item in ITEM_URUT:
        for kat in KATEGORI_URUT:
            now = _peta(rows, item, kat)
            if not now:
                continue
            total = sum(v['nominal'] for v in now.values())
            lalu = _peta(rows_lalu or [], item, kat)
            total_lalu = sum(v['nominal'] for v in lalu.values()) if lalu else None
            segmen = []
            for nama, v in sorted(now.items(), key=lambda kv: -kv[1]['nominal']):
                persen = _bagi(v['nominal'], total)
                persen = persen * 100 if persen is not None else None
                p_lalu = None
                tumbuh = None
                if nama in lalu and total_lalu:
                    p_lalu = lalu[nama]['nominal'] / total_lalu * 100
                    tumbuh = _bagi(v['nominal'] - lalu[nama]['nominal'], abs(lalu[nama]['nominal']))
                    tumbuh = tumbuh * 100 if tumbuh is not None else None
                segmen.append({
                    'nama': nama, 'nominal': v['nominal'], 'persen': persen,
                    'kuantitas': v['kuantitas'], 'satuan': v['satuan'],
                    'harga_rata_rata': _bagi(v['nominal'], v['kuantitas']) if v['kuantitas'] else None,
                    'persen_pembanding': p_lalu,
                    'selisih_pangsa_pp': (persen - p_lalu) if (persen is not None and p_lalu is not None) else None,
                    'pertumbuhan_persen': tumbuh,
                })
            pangsa = [s['persen'] for s in segmen if s['persen'] is not None]
            hhi = sum((p / 100) ** 2 for p in pangsa) if pangsa else None
            top1 = pangsa[0] if pangsa else None
            blok.append({
                'item': item, 'kategori': kat, 'total': total, 'segmen': segmen,
                'konsentrasi': {
                    'top1_persen': top1, 'top3_persen': sum(pangsa[:3]) if pangsa else None,
                    'hhi': hhi, 'label': label_konsentrasi(top1, hhi or 0),
                },
            })
    return blok


def margin_segmen(rows):
    """Pasangkan PENJUALAN dan COGS dengan nama segmen yang sama pada kategori yang sama."""
    out = []
    for kat in KATEGORI_URUT:
        jual = _peta(rows, 'PENJUALAN', kat)
        cogs = _peta(rows, 'COGS', kat)
        baris = []
        for nama, j in jual.items():
            if nama not in cogs:
                continue
            c = cogs[nama]['nominal']
            lk = j['nominal'] - c
            m = _bagi(lk, j['nominal'])
            baris.append({'nama': nama, 'penjualan': j['nominal'], 'cogs': c, 'laba_kotor': lk,
                          'margin_persen': m * 100 if m is not None else None})
        if baris:
            baris.sort(key=lambda b: -b['penjualan'])
            out.append({'kategori': kat, 'segmen': baris})
    return out


def pangsa_mata_uang(rows, item):
    """Bagi nominal `item` menurut mata uang. Memilih satu kategori (mis. MATA_UANG) agar tidak dobel hitung.

    Mengembalikan {'peta': {kode: persen}, 'kategori', 'total', 'tidak_diketahui_persen'} atau None bila tak ada data.
    """
    per_kat = {}
    for r in rows:
        if r['item'] != item or r['nominal'] is None:
            continue
        kode = kode_mu(r.get('kode_mu')) if r.get('kode_mu') else None
        if kode is None and r['kategori'] == 'MATA_UANG':
            kode = kode_mu(r['nama'])
        d = per_kat.setdefault(r['kategori'], {'total': 0.0, 'peta': {}})
        d['total'] += r['nominal']
        if kode:
            d['peta'][kode] = d['peta'].get(kode, 0.0) + r['nominal']
    kandidat = [(sum(d['peta'].values()), k == 'MATA_UANG', k) for k, d in per_kat.items() if d['peta']]
    if not kandidat:
        return None
    kandidat.sort(reverse=True)
    kat = kandidat[0][2]
    d = per_kat[kat]
    if not d['total']:
        return None
    peta = {k: v / d['total'] * 100 for k, v in sorted(d['peta'].items(), key=lambda kv: -kv[1])}
    return {'peta': peta, 'kategori': kat, 'total': d['total'],
            'tidak_diketahui_persen': max(0.0, 100 - sum(peta.values()))}


def _faktor(mata_uang_pelapor, x):
    """Perubahan nilai (dalam mata uang pelapor) satu unit mata uang 'lawan' bila rupiah melemah x (0.1 = 10%).

    Pelapor IDR: aset/kewajiban dolar bernilai x lebih tinggi. Pelapor USD: nilai rupiah dalam dolar turun 1/(1+x)-1."""
    return x if mata_uang_pelapor == 'IDR' else (1 / (1 + x) - 1)


def sensitivitas(ringkas, pangsa, mata_uang_pelapor='IDR', skenario=(5, 10), catatan_awal=None):
    """Dampak pelemahan rupiah terhadap laba sebelum pajak. `ringkas` dalam satuan penuh, biaya bernilai positif.

    Asumsi: pangsa biaya dari rincian beban pokok juga dipakai untuk beban operasional;
    pangsa utang dari rincian liabilitas dipakai untuk utang berbunga & beban bunga.
    """
    if mata_uang_pelapor not in ('IDR', 'USD'):
        return None
    lawan = 'USD' if mata_uang_pelapor == 'IDR' else 'IDR'
    pend = pangsa.get('PENJUALAN')
    if not pend or ringkas.get('penjualan') is None:
        return None

    def ambil(item):
        p = pangsa.get(item)
        return (p['peta'].get(lawan, 0.0) / 100) if p else None

    s_pend, s_biaya, s_utang = ambil('PENJUALAN'), ambil('COGS'), ambil('LIABILITAS')
    catatan = list(catatan_awal or [])
    if s_biaya is None:
        catatan.append('Rincian beban pokok per mata uang belum diisi, biaya dianggap 0% terpapar.')
    if s_utang is None:
        catatan.append('Rincian liabilitas per mata uang belum diisi, utang dianggap 0% terpapar.')
    penjualan = abs(ringkas['penjualan'] or 0)
    biaya = abs(ringkas.get('cogs') or 0) + abs(ringkas.get('beban_operasional') or 0)
    bunga = abs(ringkas.get('beban_keuangan') or 0)
    utang = abs(ringkas.get('utang_berbunga') or 0)
    lsp = ringkas.get('laba_sebelum_pajak')
    dasar = abs(lsp) if lsp else (abs(ringkas['laba_bersih']) if ringkas.get('laba_bersih') else None)

    hasil = []
    for pct in skenario:
        g = _faktor(mata_uang_pelapor, pct / 100)
        d_pend = penjualan * s_pend * g
        d_biaya = biaya * (s_biaya or 0.0) * g
        d_bunga = bunga * (s_utang or 0.0) * g
        d_laba = d_pend - d_biaya - d_bunga
        hasil.append({
            'rupiah_melemah_persen': pct,
            'delta_pendapatan': d_pend, 'delta_biaya': d_biaya, 'delta_bunga': d_bunga,
            'delta_laba_sebelum_pajak': d_laba,
            'delta_laba_persen': _bagi(d_laba, dasar) * 100 if dasar else None,
            'revaluasi_utang': utang * (s_utang or 0.0) * g,
        })
    acuan = hasil[-1]
    p = acuan['delta_laba_persen']
    # Tanda delta laba sudah memperhitungkan arah (pelapor IDR vs USD), jadi posisi cukup dibaca dari tandanya.
    posisi = 'NETRAL' if p is None else 'MENDAPAT_MANFAAT' if p >= 3 else 'TERPAPAR' if p <= -3 else 'NETRAL'
    return {
        'mata_uang_pelapor': mata_uang_pelapor, 'mata_uang_terpapar': lawan,
        'pangsa_pendapatan_persen': s_pend * 100,
        'pangsa_biaya_persen': None if s_biaya is None else s_biaya * 100,
        'pangsa_utang_persen': None if s_utang is None else s_utang * 100,
        'skenario': hasil, 'posisi': posisi, 'catatan': catatan,
        'asumsi': ('Biaya = beban pokok + beban operasional, memakai pangsa mata uang beban pokok. '
                   'Pendapatan dan biaya dianggap tetap dalam mata uang aslinya (tanpa perubahan harga/volume). '
                   'Belum memperhitungkan aset/kas dalam mata uang asing atau lindung nilai (hedging).'),
    }


def teks_posisi(posisi, s):
    if s is None:
        return None
    lawan = s['mata_uang_terpapar']
    if s['mata_uang_pelapor'] == 'IDR':
        untung = 'Pendapatan dolar lebih besar daripada biaya & utang dolar, sehingga laba naik saat rupiah melemah.'
        rugi = 'Biaya atau utang dolar lebih besar daripada pendapatan dolar, sehingga laba turun saat rupiah melemah.'
    else:
        untung = 'Biaya rupiah lebih besar daripada pendapatan rupiah, sehingga laba (dalam dolar) naik saat rupiah melemah.'
        rugi = 'Pendapatan rupiah lebih besar daripada biaya rupiah, sehingga laba (dalam dolar) turun saat rupiah melemah.'
    if posisi == 'MENDAPAT_MANFAAT':
        return f'Diuntungkan saat rupiah melemah. {untung}'
    if posisi == 'TERPAPAR':
        return f'Dirugikan saat rupiah melemah. {rugi}'
    return f'Relatif netral terhadap kurs: efek pada laba kecil (di bawah 3% dari laba sebelum pajak) pada skenario {lawan}.'


AWALAN_PROKSI = {'Piutang usaha ': ('ASET', 'PENJUALAN', 'piutang usaha'), 'Utang usaha ': ('LIABILITAS', 'COGS', 'utang usaha')}


def pisah_proksi(rows):
    """Baris hasil impor catatan IDX bernama 'Piutang usaha USD' / 'Utang usaha USD' hanyalah PROKSI mata uang
    pendapatan / biaya, bukan segmen. Dipisah dari analisis utama dan dipakai hanya bila rincian asli tidak ada."""
    utama, proksi = [], []
    for r in rows:
        ada = next((v for k, v in AWALAN_PROKSI.items()
                    if r['item'] == v[0] and (r['nama'] or '').startswith(k)), None)
        if ada and r['kategori'] == 'MATA_UANG':
            proksi.append(dict(r, item=ada[1]))
        else:
            utama.append(r)
    return utama, proksi


def analisis_segmen(rows, ringkas, mata_uang='IDR', rows_lalu=None):
    """Hasil lengkap satu periode. `rows` = list dict {item,kategori,nama,nominal,kuantitas,satuan,kode_mu,negara} (satuan penuh)."""
    rows, proksi_rows = pisah_proksi(rows)
    rows_lalu, _ = pisah_proksi(rows_lalu or [])
    pangsa = {}
    for item in ITEM_URUT:
        p = pangsa_mata_uang(rows, item)
        if p:
            pangsa[item] = p
    proksi = {}
    for item in ('PENJUALAN', 'COGS'):
        p = pangsa_mata_uang(proksi_rows, item)
        if p:
            proksi[item] = p
    pakai, catatan_awal, dipakai = dict(pangsa), [], []
    for item, nama in (('PENJUALAN', 'Pendapatan'), ('COGS', 'Biaya')):
        if item not in pakai and item in proksi:
            pakai[item] = proksi[item]
            dipakai.append(item)
            catatan_awal.append(f"{nama} memakai PROKSI: komposisi mata uang "
                                f"{'piutang usaha' if item == 'PENJUALAN' else 'utang usaha'} (rincian asli belum ada).")
    total_laporan = {'PENJUALAN': ringkas.get('penjualan'), 'COGS': ringkas.get('cogs'),
                     'ASET': ringkas.get('total_aset'), 'LIABILITAS': ringkas.get('total_utang')}
    blok = kontribusi(rows, rows_lalu)
    for b in blok:
        t = total_laporan.get(b['item'])
        b['cakupan_persen'] = _bagi(b['total'], abs(t)) * 100 if t else None
    negara = next((b for b in blok if b['item'] == 'PENJUALAN' and b['kategori'] == 'GEOGRAFI'), None)
    sens = sensitivitas(ringkas, pakai, mata_uang, catatan_awal=catatan_awal)

    def ringkas_pangsa(k, v, dengan_cakupan=True):
        return {'persen': v['peta'], 'kategori': v['kategori'], 'tidak_diketahui_persen': v['tidak_diketahui_persen'],
                'cakupan_persen': (_bagi(v['total'], abs(total_laporan[k])) * 100
                                   if dengan_cakupan and total_laporan.get(k) else None)}

    return {
        'kontribusi': blok,
        'margin_segmen': margin_segmen(rows),
        'negara_terbesar': ({'nama': negara['segmen'][0]['nama'], 'persen': negara['segmen'][0]['persen'],
                             'konsentrasi': negara['konsentrasi']} if negara and negara['segmen'] else None),
        'eksposur': {
            'pangsa': {k: ringkas_pangsa(k, v) for k, v in pangsa.items()},
            'proksi': {k: ringkas_pangsa(k, v, False) for k, v in proksi.items()},
            'proksi_dipakai': dipakai,
            'sensitivitas': sens,
            'kesimpulan': teks_posisi(sens['posisi'], sens) if sens else None,
        },
    }


# ---------------------------------------------------------------- Django loader

def _baris(qs, skala):
    out = []
    for b in qs:
        out.append({
            'item': b['item_yg_dibreakdown'], 'kategori': b['kategori'], 'nama': b['nama_item'],
            'nominal': None if b['nominal'] is None else float(b['nominal']) * skala,
            'kuantitas': _f(b['kuantitas']), 'satuan': b['kuantitas_satuan'],
            'kode_mu': b['kode_mata_uang'], 'negara': b['negara'],
        })
    return out


_URUT_PERIODE = {'Q1': 1, 'Q2': 2, 'Q3': 3, 'Q4': 4}


def periode_dari_tanggal(tgl):
    """date akhir periode -> (tahun, 'Q1'..'Q4'); None bila tidak jatuh di akhir kuartal."""
    if tgl is None:
        return None
    q = {3: 'Q1', 6: 'Q2', 9: 'Q3', 12: 'Q4'}.get(tgl.month)
    return (tgl.year, q) if q else None


def pdf_lebih_baru(pdf, terbaru_breakdown):
    """pdf & terbaru_breakdown = (tahun, 'Qn') atau None. True bila PDF lebih baru daripada Breakdown terakhir
    (atau Breakdown belum ada sama sekali)."""
    if not pdf:
        return False
    if not terbaru_breakdown:
        return True
    return (pdf[0], _URUT_PERIODE.get(pdf[1], 0)) > (terbaru_breakdown[0], _URUT_PERIODE.get(terbaru_breakdown[1], 0))


def _modul_pdf():
    try:
        from . import pdf_segmen as P, pdf_catatan as C
    except ImportError:
        import pdf_segmen as P
        import pdf_catatan as C
    return P, C


def _skala_moneter(h, f):
    """Hasil parse_mata_uang_asing berformat 'baris'/'kolom' memuat ekuivalen dalam satuan tercetak PDF; kalikan f agar satuan penuh.
    Format 'kolom_eq' sudah satuan penuh (satuannya dibaca dari header tabel)."""
    if not h or h.get('format') == 'kolom_eq' or f in (None, 1, 1.0):
        return h
    for m in h.get('mata_uang', []):
        for k in ('aset_eq', 'liab_eq', 'neto_eq'):
            if m.get(k) is not None:
                m[k] = m[k] * f
    h['total'] = {k: (v * f if v is not None else v) for k, v in (h.get('total') or {}).items()}
    if h.get('terpapar'):
        h['terpapar'] = {k: (v * f if isinstance(v, (int, float)) else v) for k, v in h['terpapar'].items()}
    h['skala_dikali'] = f
    return h


def _baca_catatan(kategori, teks, satuan=None):
    """Parse terstruktur catatan PDF; None bila formatnya tidak dikenali atau parser gagal (tampil sebagai teks saja)."""
    try:
        P, C = _modul_pdf()
        if kategori == 'mata_uang_asing':
            h = C.parse_posisi_moneter(teks) or P.parse_mata_uang_asing(teks)
            if h:
                _skala_moneter(h, satuan)
                h['sensitivitas'] = P.sensitivitas_moneter(h)
            return h
        return P.parse_segmen(teks)
    except Exception:
        return None


def _skala_segmen(h, f):
    """Kalikan angka hasil parse_segmen dengan f (satuan tercetak PDF -> satuan penuh)."""
    if not h or f in (None, 1, 1.0):
        return h
    for p in h.get('produk', []):
        for k in ('pendapatan', 'beban_pokok', 'aset', 'liabilitas', 'laba'):
            if p.get(k) is not None:
                p[k] = p[k] * f
    for g in h.get('geografi', []):
        if g.get('pendapatan') is not None:
            g['pendapatan'] = g['pendapatan'] * f
    h['konsolidasi'] = {k: (v * f if v is not None else v) for k, v in (h.get('konsolidasi') or {}).items()}
    h['skala_dikali'] = f
    return h


def _skala_pendapatan(pend, f):
    """Salinan hasil parse_pendapatan dengan semua nominal dikali f (satuan tercetak PDF -> satuan penuh)."""
    def kali(v):
        return v * f if isinstance(v, (int, float)) else v
    out = dict(pend)
    out['baris'] = [dict(b, nominal=kali(b['nominal']), pembanding=kali(b.get('pembanding'))) for b in pend['baris']]
    for k in ('total', 'total_pembanding', 'jumlah_baris'):
        out[k] = kali(pend.get(k))
    r = pend['ringkas']
    out['ringkas'] = {
        g: {n: dict(v, nominal=kali(v['nominal']), pembanding=kali(v.get('pembanding'))) for n, v in r[g].items()}
        for g in ('wilayah', 'produk', 'pihak')
    }
    out['ringkas']['produk_wilayah'] = [dict(x, nominal=kali(x['nominal'])) for x in r['produk_wilayah']]
    out['ringkas']['cakupan_wilayah_persen'] = r['cakupan_wilayah_persen']
    return out


def _laporan_dokumen(dok):
    from ..models import LaporanKeuangan
    if dok.laporan_keuangan_id:
        return dok.laporan_keuangan
    if dok.tahun and dok.periode:
        return LaporanKeuangan.objects.filter(emiten=dok.emiten, tahun=dok.tahun, periode=dok.periode).order_by('-is_konsolidasi').first()
    return None


def _posisi_dari_baris(h, f):
    """Posisi valas dari tabel gaya 'aset moneter per mata uang + ekuivalen' (mis. ADES): hanya untuk pelapor rupiah; aset saja bila liabilitas tak ada."""
    if not h or h.get('mata_uang_pelapor') != 'IDR' or not h.get('total') or h['total'].get('aset_eq') is None:
        return None
    t = h['total']
    aset, liab = t['aset_eq'], t.get('liab_eq') or 0.0
    return {'format': 'baris', 'mata_uang_pelapor': 'IDR', 'periode': h.get('periode'), 'mata_uang': [],
            'cocok': h.get('cocok'), 'peringatan': h.get('peringatan', []),
            'terpapar': {'nama': 'mata uang asing', 'aset_eq': aset, 'liab_eq': liab, 'neto_eq': aset - liab, 'hanya_aset': not liab}}


def _kurs_dari_catatan(dok):
    """Ringkasan eksposur kurs & rincian pendapatan dari seluruh catatan PDF: (kurs_pdf, pendapatan_pdf, satuan)."""
    from django.db.models import Q
    from ..models import CatatanLaporan, LaporanKeuangan
    P, C = _modul_pdf()
    lain = list(CatatanLaporan.objects.filter(dokumen=dok).filter(
        Q(kategori__in=('risiko', 'pendapatan_beban', 'segmen', 'mata_uang_asing')) | Q(judul_id__iregex=r'pendapatan|penjualan|revenue|sales'))
        .order_by('nomor').values('nomor', 'judul_id', 'kategori', 'teks'))
    sens = pern = pend = posisi = seg = mu_baris = None
    for c in lain:
        judul = c['judul_id'] or ''
        try:
            if c['kategori'] in ('risiko', 'mata_uang_asing'):
                sens = sens or C.parse_sensitivitas_perusahaan(c['teks'])
                pern = pern or C.parse_pernyataan_kurs(c['teks'])
            if c['kategori'] == 'mata_uang_asing' and posisi is None:
                posisi = C.parse_posisi_moneter(c['teks'])
                if posisi is None and mu_baris is None:
                    mu_baris = P.parse_mata_uang_asing(c['teks'])
            if (pend is None and re.search(r'(?i)pendapatan|penjualan|revenue|sales', judul)
                    and not re.search(r'(?i)lain|beban|diterima|diakui\s+dimuka|dimuka|di\s+muka|uang\s+muka|kontrak\s+asuransi|reasuransi', judul)
                    and c['kategori'] != 'segmen'):
                pend = C.parse_pendapatan(c['teks'])
            if c['kategori'] == 'segmen' and seg is None:
                seg = P.parse_segmen(c['teks'])
        except Exception:
            continue
    lap = _laporan_dokumen(dok)
    satuan, laba_bersih = None, None
    if lap is not None:
        lr = LaporanKeuangan.objects.filter(pk=lap.pk).values(
            'laporan_laba_rugi__penjualan', 'laporan_laba_rugi__laba_bersih', 'neraca__total_aset').first() or {}
        kons = {}
        if pend:
            kons['pendapatan'] = pend['total']
        elif seg and (seg.get('konsolidasi') or {}).get('pendapatan'):
            kons['pendapatan'] = seg['konsolidasi']['pendapatan']
        if seg and (seg.get('konsolidasi') or {}).get('aset'):
            kons['aset'] = seg['konsolidasi']['aset']
        satuan, _ = P.cari_satuan(kons, {'pendapatan': lr.get('laporan_laba_rugi__penjualan'),
                                         'aset': lr.get('neraca__total_aset')}, lap.skala)
        lb = lr.get('laporan_laba_rugi__laba_bersih')
        laba_bersih = float(lb) * float(lap.skala) if lb is not None else None
        if satuan is not None:
            satuan = float(satuan)
    if satuan is None and posisi and posisi.get('skala_ekuivalen'):
        satuan = float(posisi['skala_ekuivalen'])
    pelapor = lap.mata_uang if lap is not None else None
    if posisi is None and mu_baris is not None and satuan:
        posisi = _posisi_dari_baris(_skala_moneter(mu_baris, satuan), satuan)
    kurs = C.ringkas_kurs(posisi, sens, pern, pend, satuan=satuan or 1.0, laba_bersih=laba_bersih, pelapor=pelapor)
    if kurs is not None:
        kurs['satuan_pdf'] = satuan
        kurs['laba_bersih'] = laba_bersih
    pend_out = dict(_skala_pendapatan(pend, satuan or 1.0), satuan_pdf=satuan or 1.0, mata_uang=pelapor) if pend else None
    return kurs, pend_out, satuan


def catatan_pdf_segmen(emiten, terbaru_breakdown=None):
    """Catatan 'Segmen operasi' & 'Aset/liabilitas moneter dalam mata uang asing' dari PDF laporan keuangan terbaru, plus
    ringkasan eksposur kurs (`kurs_pdf`) dan rincian pendapatan (`pendapatan_pdf`) yang dibaca dari catatan lain.
    Tidak diubah menjadi Breakdown (format tabel antar emiten terlalu beragam); ditampilkan apa adanya agar tidak ada
    yang hilang. None bila tidak ada PDF atau catatannya."""
    from ..models import CatatanLaporan, DokumenPdf
    dok = (DokumenPdf.objects.filter(emiten=emiten, jenis='laporan_keuangan')
           .order_by('-tanggal_periode', '-tahun', '-id').first())
    if not dok:
        return None
    cat = list(CatatanLaporan.objects.filter(dokumen=dok, kategori__in=('segmen', 'mata_uang_asing'))
               .order_by('nomor').values('id', 'nomor', 'judul_id', 'kategori', 'halaman_awal', 'halaman_akhir', 'teks'))
    galat_kurs = None
    try:
        kurs_pdf, pendapatan_pdf, satuan = _kurs_dari_catatan(dok)
    except Exception as e:                       # halaman segmen tidak boleh ikut gagal; galat ditampilkan agar bisa dilacak
        kurs_pdf, pendapatan_pdf, satuan, galat_kurs = None, None, None, f'{type(e).__name__}: {e}'
    for c in cat:
        c['parsed'] = _baca_catatan(c['kategori'], c['teks'], satuan)
        if c['kategori'] == 'segmen' and c['parsed']:
            _skala_segmen(c['parsed'], satuan)
    per = periode_dari_tanggal(dok.tanggal_periode) or ((dok.tahun, dok.periode) if dok.tahun and dok.periode else None)
    return {
        'dokumen_id': dok.id,
        'periode': f"{per[1]} {per[0]}" if per else (dok.judul or 'PDF'),
        'tanggal': dok.tanggal_periode,
        'lebih_baru_dari_breakdown': pdf_lebih_baru(per, terbaru_breakdown),
        'catatan': cat,
        'kurs_pdf': kurs_pdf,
        'pendapatan_pdf': pendapatan_pdf,
        'galat_kurs_pdf': galat_kurs,
    }


def bangun_segmen(emiten, laporan_id=None):
    from ..models import LaporanKeuangan, LaporanKeuanganBreakdown
    from .keuangan_tren import _kurs_terbaru

    urut = {'Q1': 1, 'Q2': 2, 'Q3': 3, 'Q4': 4}
    lap = [l for l in LaporanKeuangan.objects.filter(emiten=emiten, breakdown__isnull=False).distinct()
           .values('id', 'tahun', 'periode', 'mata_uang', 'skala')]
    lap.sort(key=lambda l: (l['tahun'], urut.get(l['periode'], 0)), reverse=True)
    tersedia = [{'id': l['id'], 'label': f"{l['periode']} {l['tahun']}", 'tahun': l['tahun'], 'periode': l['periode'],
                 'mata_uang': l['mata_uang']} for l in lap]
    if not lap:
        return {'tersedia': False, 'periode_tersedia': [], 'catatan_pdf': catatan_pdf_segmen(emiten),
                'pesan': 'Belum ada data Breakdown untuk emiten ini. Breakdown diisi dari file Excel IDX (menu Impor Data) '
                         'atau manual lewat kotak "Isi / ubah rincian laporan" di bawah; impor PDF hanya mengisi Catatan.'}

    pilih = next((l for l in lap if str(l['id']) == str(laporan_id)), lap[0]) if laporan_id else lap[0]
    ids = [l['id'] for l in lap[:16]]
    if pilih['id'] not in ids:
        ids.append(pilih['id'])
    semua = {}
    for b in LaporanKeuanganBreakdown.objects.filter(laporan_keuangan_id__in=ids).values(
            'laporan_keuangan_id', 'item_yg_dibreakdown', 'kategori', 'nama_item', 'kuantitas', 'kuantitas_satuan',
            'nominal', 'kode_mata_uang', 'negara'):
        semua.setdefault(b['laporan_keuangan_id'], []).append(b)
    skala_id = {l['id']: l['skala'] for l in lap}
    rows_id = {i: _baris(semua.get(i, []), float(skala_id[i])) for i in ids}

    lr = LaporanKeuangan.objects.filter(id=pilih['id']).values(
        'laporan_laba_rugi__penjualan', 'laporan_laba_rugi__cogs', 'laporan_laba_rugi__beban_operasional',
        'laporan_laba_rugi__beban_keuangan', 'laporan_laba_rugi__laba_sebelum_pajak', 'laporan_laba_rugi__laba_bersih',
        'neraca__total_aset', 'neraca__total_utang', 'neraca__utang_berbunga').first() or {}
    sk = float(pilih['skala'])

    def ambil(k):
        v = lr.get(k)
        return None if v is None else float(v) * sk

    ringkas = {
        'penjualan': ambil('laporan_laba_rugi__penjualan'), 'cogs': ambil('laporan_laba_rugi__cogs'),
        'beban_operasional': ambil('laporan_laba_rugi__beban_operasional'),
        'beban_keuangan': ambil('laporan_laba_rugi__beban_keuangan'),
        'laba_sebelum_pajak': ambil('laporan_laba_rugi__laba_sebelum_pajak'),
        'laba_bersih': ambil('laporan_laba_rugi__laba_bersih'),
        'total_aset': ambil('neraca__total_aset'), 'total_utang': ambil('neraca__total_utang'),
        'utang_berbunga': ambil('neraca__utang_berbunga'),
    }
    # pembanding: periode yang sama tahun lalu, hanya bila mata uangnya sama
    lalu = next((l for l in lap if l['tahun'] == pilih['tahun'] - 1 and l['periode'] == pilih['periode']
                 and l['mata_uang'] == pilih['mata_uang']), None)
    rows_lalu = rows_id.get(lalu['id']) if lalu and lalu['id'] in rows_id else None
    if lalu and rows_lalu is None:
        rows_lalu = _baris(LaporanKeuanganBreakdown.objects.filter(laporan_keuangan_id=lalu['id']).values(
            'item_yg_dibreakdown', 'kategori', 'nama_item', 'kuantitas', 'kuantitas_satuan', 'nominal',
            'kode_mata_uang', 'negara'), float(lalu['skala']))

    hasil = analisis_segmen(rows_id[pilih['id']], ringkas, pilih['mata_uang'], rows_lalu)

    riwayat = []
    for l in reversed(lap[:16]):
        r, pr = pisah_proksi(rows_id.get(l['id'], []))
        pend = pangsa_mata_uang(r, 'PENJUALAN') or pangsa_mata_uang(pr, 'PENJUALAN')
        biaya = pangsa_mata_uang(r, 'COGS') or pangsa_mata_uang(pr, 'COGS')
        utang = pangsa_mata_uang(r, 'LIABILITAS')
        geo = _peta(r, 'PENJUALAN', 'GEOGRAFI')
        tot_geo = sum(v['nominal'] for v in geo.values())
        top = max(geo.items(), key=lambda kv: kv[1]['nominal']) if geo else None
        riwayat.append({
            'id': l['id'], 'label': f"{l['periode']} {l['tahun']}", 'mata_uang': l['mata_uang'],
            'pendapatan_usd_persen': pend['peta'].get('USD') if pend else None,
            'pendapatan_idr_persen': pend['peta'].get('IDR') if pend else None,
            'biaya_usd_persen': biaya['peta'].get('USD') if biaya else None,
            'biaya_idr_persen': biaya['peta'].get('IDR') if biaya else None,
            'utang_usd_persen': utang['peta'].get('USD') if utang else None,
            'negara_terbesar': top[0] if top else None,
            'negara_terbesar_persen': (top[1]['nominal'] / tot_geo * 100) if top and tot_geo else None,
        })

    hasil.update({
        'tersedia': True, 'periode_tersedia': tersedia,
        'periode': {'id': pilih['id'], 'label': f"{pilih['periode']} {pilih['tahun']}", 'mata_uang': pilih['mata_uang'],
                    'skala': pilih['skala'], 'pembanding': f"{lalu['periode']} {lalu['tahun']}" if lalu else None},
        'ringkas': ringkas, 'riwayat': riwayat, 'kurs': _kurs_terbaru(),
        'catatan_pdf': catatan_pdf_segmen(emiten, (lap[0]['tahun'], lap[0]['periode'])),
    })
    return hasil
