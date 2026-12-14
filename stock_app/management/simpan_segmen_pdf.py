"""Simpan hasil baca catatan segmen PDF ke tabel Breakdown, hanya bila aman.

Syarat: laporan keuangan periode itu sudah ada di database, mata uang PDF sama dengan laporan, dan pendapatan
konsolidasi di catatan cocok dengan penjualan laporan (menentukan skala angka). Baris yang diisi dari Excel IDX
atau manual tidak pernah ditimpa: bila suatu item+kategori sudah punya baris non-PDF, baris PDF untuk itu dilewati.
"""
from django.core.exceptions import ObjectDoesNotExist

from . import pdf_segmen as P


def _laporan(dok):
    from ..models import LaporanKeuangan
    if dok.laporan_keuangan_id:
        return dok.laporan_keuangan
    if dok.tahun and dok.periode:
        return LaporanKeuangan.objects.filter(emiten=dok.emiten, tahun=dok.tahun, periode=dok.periode).order_by('-is_konsolidasi').first()
    return None


def simpan_segmen_pdf(dok, kering=False):
    """Mengembalikan (jumlah_baris_dibuat, pesan)."""
    from django.db import transaction
    from ..models import CatatanLaporan, LaporanKeuangan, LaporanKeuanganBreakdown

    label = f"{dok.periode} {dok.tahun}".strip()
    lap = _laporan(dok)
    if lap is None:
        return 0, (f"laporan {label} belum ada di database, jadi tidak disimpan ke Breakdown "
                   "(segmen tetap tampil langsung dari catatan PDF)")
    cat = CatatanLaporan.objects.filter(dokumen=dok, kategori='segmen').order_by('nomor').first()
    if cat is None:
        return 0, 'tidak ada catatan segmen di PDF ini'
    h = P.parse_segmen(cat.teks)
    if not h:
        return 0, f'tabel catatan {cat.nomor} tidak dikenali formatnya (tetap tampil sebagai teks)'
    if h['mata_uang'] and h['mata_uang'] != lap.mata_uang:
        return 0, f"mata uang PDF ({h['mata_uang']}) berbeda dengan laporan ({lap.mata_uang}); dilewati"
    # Skala angka: angka PDF dicocokkan dengan angka laporan di database; satuan tercetak (penuh/ribuan/jutaan) dicari otomatis.
    kons = h['konsolidasi'] or {}
    lr = LaporanKeuangan.objects.filter(pk=lap.pk).values('laporan_laba_rugi__penjualan', 'neraca__total_aset').first() or {}
    satuan, jangkar = P.cari_satuan(
        kons, {'pendapatan': lr.get('laporan_laba_rugi__penjualan'), 'aset': lr.get('neraca__total_aset')}, lap.skala)
    if not jangkar:
        return 0, 'angka konsolidasi atau angka laporan tidak tersedia untuk memastikan skala; dilewati'
    if satuan is None:
        return 0, 'angka konsolidasi PDF tidak cocok dengan laporan (' + ', '.join(f'{k} {r:.2f}x' for k, r in jangkar) + '); dilewati'
    catatan_cakupan = ''
    for k, r in jangkar:
        if k == 'pendapatan' and not 0.9 <= r <= 1.1:
            catatan_cakupan = f' (pendapatan segmen = {r * 100:.0f}% dari penjualan laporan)'
    nama_satuan = {1: '', 1000: ', angka PDF dalam ribuan', 1000000: ', angka PDF dalam jutaan', 1000000000: ', angka PDF dalam miliaran'}[satuan]
    catatan_cakupan += nama_satuan

    rows = P.ke_breakdown(h, float(lap.skala) / satuan)
    notes = f'{P.MARK}: catatan {cat.nomor} segmen'
    lain = set(LaporanKeuanganBreakdown.objects.filter(laporan_keuangan=lap).exclude(notes__startswith=P.MARK)
               .values_list('item_yg_dibreakdown', 'kategori'))
    baru = [r for r in rows if (r['item'], r['kategori']) not in lain]
    dilewati = len(rows) - len(baru)
    ket = f', {dilewati} dilewati (item itu sudah diisi dari Excel/manual)' if dilewati else ''
    if kering:
        return len(baru), f'{len(baru)} baris siap disimpan{ket}{catatan_cakupan} (simulasi)'
    with transaction.atomic():
        LaporanKeuanganBreakdown.objects.filter(laporan_keuangan=lap, notes__startswith=P.MARK).delete()
        for r in baru:
            LaporanKeuanganBreakdown.objects.create(
                laporan_keuangan=lap, item_yg_dibreakdown=r['item'], kategori=r['kategori'], nama_item=r['nama'],
                nominal=round(r['nominal'], 2), negara=r['negara'], notes=notes)
    return len(baru), f'{len(baru)} baris Breakdown{ket}{catatan_cakupan}'
