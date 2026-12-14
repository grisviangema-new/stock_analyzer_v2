"""Simpan hasil baca Ringkasan Saham harian dan Kepemilikan >5% (SID) ke database."""
import os
from decimal import Decimal

from django.db import transaction

from . import idx_kepemilikan, idx_ringkasan
from ..models import HargaSaham, KepemilikanLimaPersen, ProfilPerusahaan, RingkasanPerdagangan

_FIELD_RINGKASAN = [f for f, _ in idx_ringkasan.KOLOM.values()]
_FIELD_RINGKASAN = list(dict.fromkeys(_FIELD_RINGKASAN))


class Galat(Exception):
    pass


# ----------------------------------------------------------------------------------------------------------
def impor_ringkasan_dari_path(path, kering=False, tanggal=None, perbarui_harga=False):
    return simpan_ringkasan(idx_ringkasan.baca_ringkasan(path, tanggal), kering, perbarui_harga)


def simpan_ringkasan(h, kering=False, perbarui_harga=False):
    """Aman diulang: kunci = emiten + tanggal. Baris yang isinya sama dilewati."""
    r = {'tanggal': h['tanggal'], 'jumlah_baris': len(h['baris']), 'baru': 0, 'diperbarui': 0, 'sama': 0,
         'harga_diperbarui': 0, 'tidak_dikenal': [], 'peringatan': list(h['peringatan']), 'kering': kering}
    if h['tanggal'] is None or not h['baris']:
        r['peringatan'].append("Tidak ada yang disimpan.")
        return r
    peta = {e.emiten: e for e in ProfilPerusahaan.objects.filter(emiten__in=[b['kode'] for b in h['baris']])}
    ada = {o.emiten_id: o for o in RingkasanPerdagangan.objects.filter(tanggal=h['tanggal'])}
    baru, ubah = [], []
    for b in h['baris']:
        e = peta.get(b['kode'])
        if e is None:
            r['tidak_dikenal'].append(b['kode'])
            continue
        nilai = {f: b.get(f) for f in _FIELD_RINGKASAN if f in b}
        lama = ada.get(e.id)
        if lama is None:
            baru.append(RingkasanPerdagangan(emiten=e, tanggal=h['tanggal'], **nilai))
            continue
        if any(getattr(lama, f) != v for f, v in nilai.items()):
            for f, v in nilai.items():
                setattr(lama, f, v)
            ubah.append(lama)
        else:
            r['sama'] += 1
    r['baru'], r['diperbarui'] = len(baru), len(ubah)
    if kering:
        return r
    with transaction.atomic():
        RingkasanPerdagangan.objects.bulk_create(baru, batch_size=500)
        if ubah:
            RingkasanPerdagangan.objects.bulk_update(ubah, _FIELD_RINGKASAN, batch_size=500)
        if perbarui_harga:
            for b in h['baris']:
                e = peta.get(b['kode'])
                if e is None or not (b.get('frekuensi') or b.get('volume')) or not b.get('harga_penutupan'):
                    continue            # tidak ada transaksi hari itu: penutupan hanya salinan hari sebelumnya
                HargaSaham.objects.update_or_create(
                    emiten=e, tanggal=h['tanggal'],
                    defaults=dict(open=b.get('harga_buka') or None, high=b.get('harga_tertinggi') or None,
                                  low=b.get('harga_terendah') or None, close=b['harga_penutupan'], volume=b.get('volume')))
                r['harga_diperbarui'] += 1
    return r


# ----------------------------------------------------------------------------------------------------------
def impor_kepemilikan_dari_path(path, kering=False, tanggal=None, paksa=False):
    return simpan_kepemilikan(idx_kepemilikan.baca_kepemilikan(path, tanggal), kering, paksa, os.path.basename(path))


def simpan_kepemilikan(h, kering=False, paksa=False, nama_berkas=''):
    """Catat HANYA perubahan terhadap posisi terakhir tiap investor (lihat KepemilikanLimaPersen)."""
    tgl = h['tanggal']
    r = {'tanggal': tgl, 'jumlah_investor': len(h['investor']), 'tanpa_perubahan': 0, 'dicatat': 0, 'per_jenis': {},
         'tidak_dikenal': [], 'peringatan': list(h['peringatan']), 'contoh': [], 'kering': kering}
    if tgl is None or not h['investor']:
        r['peringatan'].append("Tidak ada yang disimpan.")
        return r
    from django.db.models import Max
    terbaru = KepemilikanLimaPersen.objects.aggregate(m=Max('tanggal_data'))['m']
    if terbaru and tgl < terbaru and not paksa:
        raise Galat(f"Data kepemilikan yang sudah tersimpan lebih baru ({terbaru}) daripada file ini ({tgl}). "
                    "Impor berurutan dari yang paling lama; atau pakai --paksa bila yakin.")
    peta = {e.emiten: e for e in ProfilPerusahaan.objects.filter(emiten__in={i['kode'] for i in h['investor']})}
    investor = []
    for i in h['investor']:
        if i['kode'] in peta:
            investor.append(i)
        elif i['kode'] not in r['tidak_dikenal']:
            r['tidak_dikenal'].append(i['kode'])
    id_ke_kode = {e.id: k for k, e in peta.items()}

    # posisi terakhir tiap investor (baris dengan tanggal terbaru yang tidak lebih baru dari file ini)
    terakhir, kode_berdata = {}, set()
    qs = KepemilikanLimaPersen.objects.filter(emiten_id__in=id_ke_kode.keys(), tanggal_data__lte=tgl).order_by('tanggal_data', 'id')
    for o in qs.iterator(chunk_size=2000):
        k = (id_ke_kode[o.emiten_id], o.kunci)
        terakhir[k] = {'jumlah': o.jumlah_saham, 'persen': o.persentase, 'nama': o.nama, 'tanggal': o.tanggal_data, 'id': o.id,
                       'status': o.status_investor, 'kebangsaan': o.kebangsaan, 'domisili': o.domisili}
        kode_berdata.add(k[0])

    perubahan, sama = idx_kepemilikan.hitung_perubahan(
        terakhir, investor, kode_berdata, kode_dalam_file={i['kode'] for i in investor})
    r['tanpa_perubahan'] = sama
    for p in perubahan:
        r['per_jenis'][p['jenis']] = r['per_jenis'].get(p['jenis'], 0) + 1
    r['dicatat'] = len(perubahan)
    r['contoh'] = [(p['kode'], (p['investor'] or {}).get('nama') or terakhir[(p['kode'], p['kunci'])]['nama'], p['jenis'],
                    p['jumlah_sebelumnya'], p['jumlah']) for p in perubahan if p['jenis'] not in ('AWAL',)][:40]
    if kering:
        return r

    with transaction.atomic():
        baru = []
        for p in perubahan:
            e = peta[p['kode']]
            inv, lama = p['investor'], terakhir.get((p['kode'], p['kunci']))
            if inv is not None:
                isi = dict(nama=inv['nama'][:300], jumlah_saham=p['jumlah'], persentase=p['persen'], jenis_perubahan=p['jenis'],
                           jumlah_sebelumnya=p['jumlah_sebelumnya'], persentase_sebelumnya=p['persen_sebelumnya'],
                           status_investor=inv['status'], kebangsaan=inv['kebangsaan'][:60], domisili=inv['domisili'][:60],
                           rincian=inv['rincian'], sumber_berkas=nama_berkas[:200])
            else:       # keluar dari daftar >5%: identitas dipinjam dari catatan terakhir
                isi = dict(nama=lama['nama'][:300], jumlah_saham=0, persentase=Decimal('0'), jenis_perubahan='KELUAR',
                           jumlah_sebelumnya=p['jumlah_sebelumnya'], persentase_sebelumnya=p['persen_sebelumnya'],
                           status_investor=lama['status'], kebangsaan=lama['kebangsaan'], domisili=lama['domisili'],
                           rincian=[], sumber_berkas=nama_berkas[:200])
            if lama is not None and lama['tanggal'] == tgl:      # impor ulang tanggal yang sama dengan isi berbeda
                KepemilikanLimaPersen.objects.update_or_create(emiten=e, kunci=p['kunci'], tanggal_data=tgl, defaults=isi)
            else:
                baru.append(KepemilikanLimaPersen(emiten=e, kunci=p['kunci'], tanggal_data=tgl, **isi))
        KepemilikanLimaPersen.objects.bulk_create(baru, batch_size=500)
    return r
