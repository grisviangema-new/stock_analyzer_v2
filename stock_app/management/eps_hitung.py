"""Laba pemilik induk yang DISESUAIKAN (untuk EPS/PER yang lebih mencerminkan earning power). Murni, tanpa Django.

Laba bersih disesuaikan (konsolidasi) = laba bersih - penghasilan lain-lain + beban lain-lain
(selisih kurs, untung/rugi nilai wajar, bagian laba entitas asosiasi, dst; dianggap sebelum pajak, sama dengan LaporanLabaRugi).
Untuk EPS, porsi pemilik induk dari penyesuaian itu dihitung proporsional: laba induk / laba bersih (dibatasi 0..1).
"""


def _f(x):
    if x is None or x == '':
        return None
    try:
        return float(x)
    except (TypeError, ValueError):
        return None


def laba_induk_disesuaikan(laba_bersih, laba_induk, penghasilan_lain, beban_lain):
    """Laba pemilik induk setelah mengeluarkan pos non-operasional. None bila laba tidak diketahui."""
    lb, li = _f(laba_bersih), _f(laba_induk)
    pl, bl = _f(penghasilan_lain) or 0.0, _f(beban_lain) or 0.0
    if li is None:
        li = lb
    if li is None:
        return None
    porsi = 1.0
    if lb is not None and lb > 0 and _f(laba_induk) is not None:
        porsi = min(max(li / lb, 0.0), 1.0)
    return li - (pl - bl) * porsi
