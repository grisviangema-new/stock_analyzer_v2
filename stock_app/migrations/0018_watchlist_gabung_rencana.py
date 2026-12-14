"""Watchlist dan trading/investment plan digabung menjadi satu (WatchlistSaham).

- target beli -> zona_beli_atas, target jual -> target_1 (rename, data tetap)
- field rencana ditambahkan ke watchlist
- isi RencanaInvestasi dipindahkan: rencana yang berlaku (aktif, lalu rencana, lalu terbaru) mengisi kolom
  watchlist; rencana lain per emiten disalin sebagai teks ke catatan evaluasi supaya tidak ada yang hilang.
Model RencanaInvestasi dihapus di 0019.
"""
from decimal import Decimal

import django.core.validators
from django.db import migrations, models

PERSEN = [django.core.validators.MinValueValidator(Decimal('0')), django.core.validators.MaxValueValidator(Decimal('100'))]
STATUS_DARI_RENCANA = {'AKTIF': 'HOLD', 'RENCANA': 'WATCHING', 'SELESAI': 'SELESAI', 'BATAL': 'HINDARI'}
LABEL_STATUS = {'RENCANA': 'rencana', 'AKTIF': 'aktif', 'SELESAI': 'selesai', 'BATAL': 'dibatalkan'}
FIELD_HARGA = ['zona_beli_bawah', 'zona_beli_atas', 'harga_cut_loss', 'target_1', 'target_2', 'alokasi_persen']


def _angka(x):
    return '-' if x is None else f'{x:,.0f}'.replace(',', '.')


def _ringkas(r):
    bagian = [
        f"{'Trading' if r.jenis == 'TRADING' else 'Investment'} plan, {LABEL_STATUS.get(r.status, r.status)}, dibuat {r.tanggal_dibuat}",
        f"zona beli {_angka(r.zona_beli_bawah)}-{_angka(r.zona_beli_atas)}, cut loss {_angka(r.harga_cut_loss)}, "
        f"target {_angka(r.target_1)}/{_angka(r.target_2)}" + (f", porsi {r.alokasi_persen}%" if r.alokasi_persen is not None else ''),
    ]
    for label, isi in (('Alasan', r.alasan), ('Kondisi keluar', r.kondisi_keluar), ('Evaluasi', r.catatan_evaluasi), ('Jangka waktu', r.horizon)):
        if isi and isi.strip():
            bagian.append(f'{label}: {isi.strip()}')
    return '\n'.join(bagian)


def _gabung_teks(a, b):
    a, b = (a or '').strip(), (b or '').strip()
    if not b or b == a:
        return a
    return f'{a}\n\n{b}' if a else b


def pindahkan(apps, schema_editor):
    Rencana = apps.get_model('stock_app', 'RencanaInvestasi')
    Watchlist = apps.get_model('stock_app', 'WatchlistSaham')
    per_emiten = {}
    for r in Rencana.objects.order_by('-tanggal_dibuat', '-id'):
        per_emiten.setdefault(r.emiten_id, []).append(r)
    for emiten_id, daftar in per_emiten.items():
        utama = next((r for st in ('AKTIF', 'RENCANA') for r in daftar if r.status == st), daftar[0])
        w = Watchlist.objects.filter(emiten_id=emiten_id).first()
        baru = w is None
        if baru:
            w = Watchlist(emiten_id=emiten_id, status=STATUS_DARI_RENCANA.get(utama.status, 'WATCHING'),
                          tanggal_masuk=utama.tanggal_dibuat)
        elif utama.status == 'AKTIF':
            w.status = 'HOLD'
        w.jenis = utama.jenis
        for f in FIELD_HARGA:
            nilai = getattr(utama, f)
            if nilai is not None:
                setattr(w, f, nilai)
        w.alasan = _gabung_teks(w.alasan, utama.alasan)
        w.kondisi_keluar = _gabung_teks(w.kondisi_keluar, utama.kondisi_keluar)
        w.catatan_evaluasi = _gabung_teks(w.catatan_evaluasi, utama.catatan_evaluasi)
        w.horizon = w.horizon or utama.horizon
        w.tanggal_tinjau = w.tanggal_tinjau or utama.tanggal_tinjau
        lain = [r for r in daftar if r.pk != utama.pk]
        if lain:
            arsip = '\n\n'.join(_ringkas(r) for r in lain)
            w.catatan_evaluasi = _gabung_teks(w.catatan_evaluasi, f'--- Rencana lama ---\n{arsip}')
        # Data lama bisa saja tidak urut (mis. target 1 <= zona atas); disimpan apa adanya, validasi hanya saat diubah.
        w.save()


class Migration(migrations.Migration):

    dependencies = [
        ("stock_app", "0017_gabung_aset_lain_kurs_laporan"),
    ]

    operations = [
        migrations.RenameField('watchlistsaham', 'harga_target_beli', 'zona_beli_atas'),
        migrations.RenameField('watchlistsaham', 'harga_target_jual', 'target_1'),
        migrations.AlterField(
            model_name='watchlistsaham', name='zona_beli_atas',
            field=models.DecimalField(blank=True, decimal_places=2, help_text='Harga tertinggi yang masih mau dibeli.',
                                      max_digits=12, null=True, verbose_name='Zona beli atas / target beli'),
        ),
        migrations.AlterField(
            model_name='watchlistsaham', name='target_1',
            field=models.DecimalField(blank=True, decimal_places=2, max_digits=12, null=True, verbose_name='Target 1 / target jual'),
        ),
        migrations.AlterField(
            model_name='watchlistsaham', name='status',
            field=models.CharField(choices=[('RISET', 'Sedang Diriset'), ('WATCHING', 'Dipantau, Menunggu Harga'), ('SIAP_BELI', 'Siap Beli'),
                                            ('HOLD', 'Sudah Dimiliki (rencana aktif)'), ('SELESAI', 'Selesai (sudah keluar)'), ('HINDARI', 'Dihindari')],
                                   default='RISET', max_length=15),
        ),
        migrations.AlterField(
            model_name='watchlistsaham', name='alasan',
            field=models.TextField(blank=True, verbose_name='Alasan / tesis'),
        ),
        migrations.AddField('watchlistsaham', 'jenis', models.CharField(
            choices=[('TRADING', 'Trading plan'), ('INVESTASI', 'Investment plan')], default='INVESTASI', max_length=10, verbose_name='Jenis rencana')),
        migrations.AddField('watchlistsaham', 'zona_beli_bawah', models.DecimalField(
            blank=True, decimal_places=2, max_digits=12, null=True, verbose_name='Zona beli bawah')),
        migrations.AddField('watchlistsaham', 'target_2', models.DecimalField(
            blank=True, decimal_places=2, max_digits=12, null=True, verbose_name='Target 2')),
        migrations.AddField('watchlistsaham', 'alokasi_persen', models.DecimalField(
            blank=True, decimal_places=2, max_digits=5, null=True, validators=PERSEN, verbose_name='Porsi dari portofolio (%)')),
        migrations.AddField('watchlistsaham', 'horizon', models.CharField(
            blank=True, help_text='Contoh: 1-2 minggu, 6-12 bulan, 3-5 tahun', max_length=60, verbose_name='Jangka waktu')),
        migrations.AddField('watchlistsaham', 'kondisi_keluar', models.TextField(
            blank=True, help_text='Selain menyentuh cut loss/target: tesis rusak, laporan jelek, dsb.', verbose_name='Kondisi keluar')),
        migrations.AddField('watchlistsaham', 'catatan_evaluasi', models.TextField(blank=True, verbose_name='Catatan evaluasi')),
        migrations.AddField('watchlistsaham', 'tanggal_tinjau', models.DateField(blank=True, null=True, verbose_name='Tinjau ulang pada')),
        migrations.AlterModelOptions('watchlistsaham', {
            'ordering': ['prioritas', 'emiten__emiten'], 'verbose_name': 'Watchlist & Rencana', 'verbose_name_plural': 'Watchlist & Rencana'}),
        migrations.RunPython(pindahkan, migrations.RunPython.noop),
    ]
