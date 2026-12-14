"""Radar Pasar: ringkasan mikro (harga, sektor, laporan) + kesehatan data."""
from datetime import timedelta

from django.db.models import Count, Max

from ..models import (HargaSaham, KlasifikasiIndustri, KonsentrasiKepemilikan, LaporanKeuangan,
                     NilaiMakro, ProfilPerusahaan)
from .radar_hitung import cakupan_laporan, hitung_radar, panas_sektor, pertumbuhan_yoy


def _muat_harga(mulai):
    harga = {}
    qs = (HargaSaham.objects.filter(tanggal__gte=mulai)
          .order_by('emiten__emiten', 'tanggal')
          .values_list('emiten__emiten', 'tanggal', 'close', 'volume'))
    for kode, t, c, v in qs.iterator(chunk_size=5000):
        harga.setdefault(kode, []).append((t, c, v))
    return harga


def _laporan_terbaru(batas=12):
    hasil = []
    qs = (LaporanKeuangan.objects.filter(tanggal_rilis__isnull=False, laporan_laba_rugi__isnull=False)
          .select_related('emiten', 'laporan_laba_rugi').order_by('-tanggal_rilis', '-id')[:batas])
    for lap in qs:
        # mata uang harus sama (mis. laporan berganti IDR -> USD): beda mata uang tidak bisa dibandingkan YoY
        lalu = (LaporanKeuangan.objects.filter(emiten=lap.emiten, periode=lap.periode, tahun=lap.tahun - 1,
                                               mata_uang=lap.mata_uang, laporan_laba_rugi__isnull=False)
                .select_related('laporan_laba_rugi').first())
        lr = lap.laporan_laba_rugi
        laba = lr.laba_bersih_induk if lr.laba_bersih_induk is not None else lr.laba_bersih
        laba_lalu = None
        pend_lalu = None
        if lalu:
            # samakan satuan: laporan tahun lalu bisa memakai skala berbeda (ribuan vs jutaan)
            l2, rasio = lalu.laporan_laba_rugi, (lalu.skala or 1) / (lap.skala or 1)
            laba_lalu = l2.laba_bersih_induk if l2.laba_bersih_induk is not None else l2.laba_bersih
            laba_lalu = None if laba_lalu is None else float(laba_lalu) * rasio
            pend_lalu = None if l2.penjualan is None else float(l2.penjualan) * rasio
        hasil.append({
            'kode': lap.emiten.emiten, 'nama': lap.emiten.nama, 'tahun': lap.tahun, 'periode': lap.periode,
            'tanggal_rilis': lap.tanggal_rilis.isoformat(), 'mata_uang': lap.mata_uang,
            'laba': float(laba) * lap.skala if laba is not None else None,
            'laba_yoy': pertumbuhan_yoy(laba, laba_lalu),
            'pendapatan': float(lr.penjualan) * lap.skala if lr.penjualan is not None else None,
            'pendapatan_yoy': pertumbuhan_yoy(lr.penjualan, pend_lalu),
        })
    return hasil


def _kesehatan():
    aktif = ProfilPerusahaan.objects.filter(is_aktif=True)
    n_aktif = aktif.count()
    tgl_hsc = KonsentrasiKepemilikan.objects.aggregate(m=Max('tanggal_data'))['m']
    hsc = {'tanggal_data': tgl_hsc.isoformat() if tgl_hsc else None, 'jumlah': 0, 'baru': 0}
    if tgl_hsc:
        q = KonsentrasiKepemilikan.objects.filter(tanggal_data=tgl_hsc)
        hsc['jumlah'] = q.count()
        hsc['baru'] = q.filter(baru=True).count()
    tgl_makro = NilaiMakro.objects.aggregate(m=Max('tanggal_data'))['m']
    return hsc, {
        'emiten_aktif': n_aktif,
        'dengan_klasifikasi': aktif.filter(klasifikasi__isnull=False).count(),
        'kelompok_terisi': aktif.exclude(kelompok_usaha='UMUM').count(),
        'dengan_jenis_saham': aktif.exclude(jenis_saham='').count(),
        'dengan_laporan': aktif.filter(laporan_keuangan__isnull=False).distinct().count(),
        'harga_terakhir': None,
        'makro_terakhir': tgl_makro.isoformat() if tgl_makro else None,
        'hsc_terakhir': hsc['tanggal_data'],
    }


def _cakupan_laporan():
    aktif = set(ProfilPerusahaan.objects.filter(is_aktif=True).values_list('emiten', flat=True))
    baris = LaporanKeuangan.objects.values_list('emiten__emiten', 'tahun', 'periode')
    return cakupan_laporan(baris.iterator(chunk_size=5000), aktif)


def bangun_radar():
    tgl = HargaSaham.objects.aggregate(m=Max('tanggal'))['m']
    hsc, sehat = _kesehatan()
    sehat['cakupan_laporan'] = _cakupan_laporan()
    if not tgl:
        return {'tanggal_harga': None, 'jumlah_emiten': 0, 'naik_turun': {}, 'gainers': {}, 'losers': {},
                'sektor': [], 'laporan_terbaru': _laporan_terbaru(), 'hsc': hsc, 'kesehatan': sehat}
    sehat['harga_terakhir'] = tgl.isoformat()
    harga = _muat_harga(tgl.replace(year=tgl.year - 1, month=12, day=1) - timedelta(days=7))
    r = hitung_radar(harga, tgl)
    sektor_kode = dict(ProfilPerusahaan.objects.filter(klasifikasi__isnull=False)
                       .values_list('emiten', 'klasifikasi__sektor'))
    return {
        'tanggal_harga': tgl.isoformat(), 'jumlah_emiten': r['jumlah_emiten'],
        'naik_turun': r['naik_turun'], 'gainers': r['gainers'], 'losers': r['losers'],
        'sektor': panas_sektor(r['per_emiten'], sektor_kode),
        'laporan_terbaru': _laporan_terbaru(), 'hsc': hsc, 'kesehatan': sehat,
    }
