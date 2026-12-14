"""Hitungan murni (tanpa Django) untuk watchlist, skenario harga, portofolio, dan rencana trading/investasi.

Semua fungsi menerima angka (int/float/Decimal/str) atau None dan mengembalikan float atau None,
supaya mudah diuji dan dipakai ulang oleh serializer.
"""
from decimal import Decimal, InvalidOperation

LEMBAR_PER_LOT = 100
AMBANG_DEKAT_CUT_LOSS = 3.0   # persen di atas cut loss yang sudah dianggap waspada


def _f(x):
    if x is None or x == '':
        return None
    try:
        return float(Decimal(str(x)))
    except (InvalidOperation, ValueError):
        return None


def jarak_persen(dari, ke):
    """Persentase perubahan dari `dari` ke `ke` terhadap `dari` (positif = naik). None bila tidak terhitung."""
    a, b = _f(dari), _f(ke)
    if a is None or b is None or a == 0:
        return None
    return round((b - a) / abs(a) * 100, 2)


def jarak_ke_cut_loss(harga, cut_loss):
    """Berapa persen harga masih di atas cut loss (terhadap harga). Negatif = sudah menembus cut loss."""
    h, c = _f(harga), _f(cut_loss)
    if h is None or c is None or h <= 0:
        return None
    return round((h - c) / h * 100, 2)


def rasio_risiko_imbalan(masuk, cut_loss, target):
    """Imbalan : risiko = (target - masuk) / (masuk - cut loss). None bila urutan harga tidak masuk akal."""
    m, c, t = _f(masuk), _f(cut_loss), _f(target)
    if m is None or c is None or t is None:
        return None
    risiko, imbalan = m - c, t - m
    if risiko <= 0 or imbalan <= 0:
        return None
    return round(imbalan / risiko, 2)


def nilai_harapan(skenario):
    """Rata-rata target harga tertimbang peluang. `skenario` = iterable pasangan (harga_target, probabilitas%).
    Skenario tanpa peluang diabaikan. Mengembalikan (nilai_harapan, total_peluang) atau (None, total)."""
    jumlah_p = 0.0
    jumlah_hp = 0.0
    for harga, p in skenario:
        h, pp = _f(harga), _f(p)
        if h is None or pp is None or pp <= 0:
            continue
        jumlah_p += pp
        jumlah_hp += h * pp
    if jumlah_p <= 0:
        return None, 0.0
    return round(jumlah_hp / jumlah_p, 2), round(jumlah_p, 2)


def peringatan_harga(harga, cut_loss, target, ambang=AMBANG_DEKAT_CUT_LOSS):
    """(tingkat, teks) bila harga menembus/mendekati cut loss atau mencapai target; selain itu (None, None).
    tingkat: 'bahaya' | 'waspada' | 'baik'."""
    h, c, t = _f(harga), _f(cut_loss), _f(target)
    if h is None:
        return None, None
    if c is not None and h <= c:
        return 'bahaya', 'Harga sudah di/bawah cut loss'
    if c is not None:
        jarak = jarak_ke_cut_loss(h, c)
        if jarak is not None and jarak <= ambang:
            return 'waspada', f'Dekat cut loss ({jarak:.1f}% di atasnya)'
    if t is not None and h >= t:
        return 'baik', 'Target tercapai'
    return None, None


def ringkas_posisi(lot, harga_rata_rata, harga_terakhir):
    """Modal, nilai pasar, dan untung/rugi satu posisi. Semua None bila lot/harga rata-rata tidak ada."""
    l, avg, h = _f(lot), _f(harga_rata_rata), _f(harga_terakhir)
    if l is None or avg is None:
        return {'jumlah_lembar': None, 'nilai_modal': None, 'nilai_pasar': None, 'untung_rugi': None, 'untung_rugi_persen': None}
    lembar = l * LEMBAR_PER_LOT
    modal = lembar * avg
    pasar = lembar * h if h is not None else None
    ur = pasar - modal if pasar is not None else None
    return {
        'jumlah_lembar': int(lembar),
        'nilai_modal': round(modal, 2),
        'nilai_pasar': round(pasar, 2) if pasar is not None else None,
        'untung_rugi': round(ur, 2) if ur is not None else None,
        'untung_rugi_persen': round(ur / modal * 100, 2) if ur is not None and modal else None,
    }


def bobot_persen(nilai, total):
    n, t = _f(nilai), _f(total)
    if n is None or not t:
        return None
    return round(n / t * 100, 2)


def harga_masuk_acuan(zona_bawah, zona_atas, harga_rata_rata=None):
    """Harga masuk untuk menghitung risiko/imbalan: rata-rata beli bila sudah punya, kalau belum titik tengah zona beli."""
    avg = _f(harga_rata_rata)
    if avg is not None:
        return avg
    a, b = _f(zona_bawah), _f(zona_atas)
    if a is not None and b is not None:
        return round((a + b) / 2, 2)
    return a if a is not None else b


def cek_urutan_rencana(zona_bawah, zona_atas, cut_loss, target_1, target_2):
    """Daftar (field, pesan) bila urutan harga rencana tidak masuk akal. Kosong = aman."""
    a, b, c, t1, t2 = _f(zona_bawah), _f(zona_atas), _f(cut_loss), _f(target_1), _f(target_2)
    galat = []
    if a is not None and b is not None and a > b:
        galat.append(('zona_beli_atas', 'Batas atas zona beli tidak boleh lebih rendah dari batas bawah.'))
    bawah = a if a is not None else b
    if c is not None and bawah is not None and c >= bawah:
        galat.append(('harga_cut_loss', 'Cut loss harus di bawah zona beli.'))
    atas = b if b is not None else a
    if t1 is not None and atas is not None and t1 <= atas:
        galat.append(('target_1', 'Target 1 harus di atas zona beli.'))
    if t1 is not None and t2 is not None and t2 <= t1:
        galat.append(('target_2', 'Target 2 harus lebih tinggi dari Target 1.'))
    if c is not None and t1 is not None and c >= t1:
        galat.append(('target_1', 'Target 1 harus di atas cut loss.'))
    return galat


URUTAN_SKENARIO = ['BEAR', 'BASE', 'BULL']


def cek_skenario(harga_per_skenario, peluang_per_skenario):
    """`harga_per_skenario` = {'BEAR': x, 'BASE': y, 'BULL': z} (yang ada saja); peluang serupa.
    Mengembalikan daftar (skenario, pesan): urutan harga harus bear < base < bull, total peluang <= 100."""
    galat = []
    ada = [(k, _f(harga_per_skenario.get(k))) for k in URUTAN_SKENARIO if _f(harga_per_skenario.get(k)) is not None]
    for (k1, h1), (k2, h2) in zip(ada, ada[1:]):
        if h2 <= h1:
            galat.append((k2, f'Target {k2.lower()} harus lebih tinggi dari target {k1.lower()}.'))
    total = sum(_f(p) or 0 for p in peluang_per_skenario.values())
    if total > 100.0001:
        galat.append(('probabilitas', f'Total peluang semua skenario {total:g}% melebihi 100%.'))
    return galat
