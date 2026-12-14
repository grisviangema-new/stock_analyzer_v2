"""Respons laporan sektoral per emiten untuk endpoint `/api/emiten/<KODE>/sektoral/`.

Sektor non-keuangan: nilai dari tabel sektoral (lihat sektoral_katalog.SEKTOR) + rasio turunan yang memakai angka
laba rugi/neraca standar. Sektor keuangan (perbankan, asuransi, pembiayaan): nilai & rasio dari tabel yang sudah ada.
Semua nilai 'uang' dikembalikan dalam satuan penuh mata uang laporan (nilai x skala).
"""
from django.core.exceptions import ObjectDoesNotExist

from . import sektoral_katalog as K

URUT = {'Q1': 1, 'Q2': 2, 'Q3': 3, 'Q4': 4}
BULAN = {'Q1': 3, 'Q2': 6, 'Q3': 9, 'Q4': 12}


def _f(x):
    try:
        return None if x is None else float(x)
    except (TypeError, ValueError):
        return None


def _aman(obj, nama):
    try:
        return getattr(obj, nama)
    except (ObjectDoesNotExist, AttributeError, TypeError, ZeroDivisionError):
        return None


def _meta(emiten, judul, slug, grup, turunan, contoh=''):
    return {
        'kelompok': emiten.kelompok_usaha, 'kelompok_label': emiten.get_kelompok_usaha_display(),
        'judul': judul, 'resource': slug, 'jenis_contoh': contoh,
        'grup': [{'judul': g, 'item': [{'kunci': k, 'label': l, 'jenis': j, 'satuan': s} for k, l, j, s in daftar]}
                 for g, daftar in grup],
        'turunan_def': turunan,
    }


def _label(l):
    return f"{l.periode} {l.tahun}"


def bangun_sektoral(emiten, limit=16):
    from ..models import LaporanKeuangan

    kel = emiten.kelompok_usaha
    if kel in K.SEKTOR:
        s = K.SEKTOR[kel]
        related, grup = s['related'], s['grup']
        turunan_def = [{'kunci': k, 'label': l, 'satuan': u, 'arah_baik': a, 'penjelasan': p}
                       for k, l, u, a, p, _fn in s['turunan']]
        meta = _meta(emiten, s['judul'], s['slug'], grup, turunan_def, s['jenis_contoh'])
        nonkeu = True
    elif kel in K.KEUANGAN:
        s = K.KEUANGAN[kel]
        related, grup = s['related'], s['grup']
        turunan_def = [{'kunci': k, 'label': l, 'satuan': u, 'arah_baik': a, 'penjelasan': p}
                       for k, l, u, a, p in s['turunan']]
        meta = _meta(emiten, s['judul'], s['slug'], grup, turunan_def)
        nonkeu = False
    else:
        return {
            'tersedia': False, 'kelompok': kel, 'kelompok_label': emiten.get_kelompok_usaha_display(), 'periode': [],
            'pesan': ("Kelompok usaha emiten ini belum diatur, sehingga laporan sektoralnya belum diketahui. "
                      "Jalankan  python manage.py atur_kelompok_usaha  atau ubah di Data Manual → Emiten."),
        }

    qs = (LaporanKeuangan.objects.filter(emiten=emiten, **{f'{related}__isnull': False})
          .select_related(related, 'laporan_laba_rugi', 'neraca', 'ringkasan'))
    laporan = sorted(qs, key=lambda l: (l.tahun, URUT.get(l.periode, 0)))[-limit:]
    kolom = [(k, j) for _g, daftar in grup for k, _l, j, *_ in daftar]

    periode = []
    for l in laporan:
        obj = getattr(l, related)
        skala = float(l.skala)
        bulan = BULAN.get(l.periode)
        nilai = {}
        for k, j in kolom:
            v = _f(_aman(obj, k))
            nilai[k] = None if v is None else (v * skala if j == 'uang' else v)
        if nonkeu:
            lr = _aman(l, 'laporan_laba_rugi')
            nr = _aman(l, 'neraca')
            rs = _aman(l, 'ringkasan')
            ang = {
                'penjualan': _f(_aman(lr, 'penjualan')) if lr else None,
                'cogs': _f(_aman(lr, 'cogs')) if lr else None,
                'laba_usaha': _f(_aman(lr, 'laba_usaha')) if lr else None,
                'penyusutan_amortisasi': _f(_aman(lr, 'penyusutan_amortisasi')) if lr else None,
                'laba_bersih': _f(_aman(lr, 'laba_bersih')) if lr else None,
            }
            ang = {k: (None if v is None else v * skala) for k, v in ang.items()}
            if ang['penjualan'] is None and rs is not None:       # emiten RINGKASAN (mis. sekuritas)
                p = _f(_aman(rs, 'pendapatan_total'))
                ang['penjualan'] = None if p is None else p * skala
            pers = _f(_aman(nr, 'persediaan')) if nr else None
            ktx = K.konteks_dari_laporan(ang, bulan, None if pers is None else pers * skala)
            turunan = K.hitung_turunan(kel, nilai, ktx)
        else:
            turunan = {d['kunci']: _f(_aman(obj, d['kunci'])) for d in turunan_def}
        periode.append({
            'id': l.id, 'label': _label(l), 'tahun': l.tahun, 'periode': l.periode, 'bulan': bulan,
            'mata_uang': l.mata_uang, 'skala': l.skala, 'nilai': nilai, 'turunan': turunan,
            'catatan': getattr(obj, 'catatan', '') or '',
        })

    meta.update({'tersedia': True, 'periode': periode})
    if not periode:
        meta['pesan'] = (f"Belum ada data {meta['judul']} untuk {emiten.emiten}. "
                         "Tambahkan lewat Data Manual (menu Laporan sektoral).")
    return meta
