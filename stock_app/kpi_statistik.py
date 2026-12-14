"""Statistik kinerja KPI dari tahun ke tahun: rata-rata, simpangan baku (std), pita +-1 dan +-2 std, z-score.

Murni Python tanpa Django agar mudah diuji. Std memakai sampel (n-1) dan baru dihitung bila titik >= MIN_TITIK.
"""
from math import sqrt
from statistics import median

MIN_TITIK = 4


def _std(nilai):
    n = len(nilai)
    if n < 2:
        return None
    m = sum(nilai) / n
    return sqrt(sum((x - m) ** 2 for x in nilai) / (n - 1))


def posisi(z, arah_baik):
    """Label posisi nilai terhadap pita std, dan kesannya menurut arah baik KPI (TINGGI/RENDAH/NETRAL)."""
    if z is None:
        return {'kode': 'tak_cukup', 'label': 'Data belum cukup', 'kesan': 'netral'}
    a = abs(z)
    if a < 1:
        return {'kode': 'normal', 'label': 'Normal (dalam +-1 std)', 'kesan': 'normal'}
    atas = z > 0
    tingkat = 'ekstrem' if a >= 2 else 'jauh'
    label = ('Di atas +2 std (ekstrem tinggi)' if atas else 'Di bawah -2 std (ekstrem rendah)') if a >= 2 else \
            ('Di atas +1 std' if atas else 'Di bawah -1 std')
    if arah_baik == 'TINGGI':
        kesan = 'baik' if atas else 'waspada'
    elif arah_baik == 'RENDAH':
        kesan = 'waspada' if atas else 'baik'
    else:
        kesan = 'netral'
    return {'kode': f"{'atas' if atas else 'bawah'}_{tingkat}", 'label': label, 'kesan': kesan}


def hitung_seri(titik, arah_baik='NETRAL'):
    """titik: list[(tanggal(date), nilai(float))] urut naik. Kembalikan statistik lengkap satu KPI."""
    titik = sorted(((t, float(v)) for t, v in titik if v is not None), key=lambda x: x[0])
    nilai = [v for _, v in titik]
    n = len(nilai)
    if n == 0:
        return None
    rata = sum(nilai) / n
    std = _std(nilai) if n >= MIN_TITIK else None
    batas = None if std is None else {
        'plus1': rata + std, 'minus1': rata - std, 'plus2': rata + 2 * std, 'minus2': rata - 2 * std,
    }
    z = lambda v: None if not std else (v - rata) / std   # noqa: E731
    terakhir_t, terakhir_v = titik[-1]
    zt = z(terakhir_v)

    tahunan = {}
    for t, v in titik:
        tahunan.setdefault(t.year, []).append(v)
    per_tahun, sebelum = [], None
    for th in sorted(tahunan):
        vs = tahunan[th]
        r = sum(vs) / len(vs)
        per_tahun.append({
            'tahun': th, 'n': len(vs), 'rata': r, 'min': min(vs), 'maks': max(vs),
            'perubahan_persen': None if (sebelum is None or sebelum == 0) else (r - sebelum) / abs(sebelum) * 100,
            'vs_rata': None if not std else (r - rata) / std,
        })
        sebelum = r
    return {
        'n': n, 'memadai': n >= MIN_TITIK,
        'rata': rata, 'median': median(nilai), 'std': std, 'batas': batas,
        'minimum': min(nilai), 'maksimum': max(nilai),
        'terakhir': {'tanggal': terakhir_t, 'nilai': terakhir_v, 'z': zt},
        'posisi': posisi(zt, arah_baik),
        'titik': [{'tanggal': t, 'nilai': v, 'z': z(v)} for t, v in titik],
        'per_tahun': per_tahun,
    }
