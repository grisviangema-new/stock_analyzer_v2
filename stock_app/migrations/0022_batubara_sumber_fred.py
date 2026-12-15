"""Data: harga batubara pindah dari Yahoo MTF=F ke FRED PCOALAUUSDM.

Ticker Yahoo MTF=F (dipakai sejak awal untuk "Batubara Newcastle") sebenarnya kontrak Rotterdam API2, dan
sejak akhir Desember 2025 Yahoo tidak lagi mengembalikan datanya, sehingga sinkronisasi selalu GAGAL.
Indikator BATUBARA_NEWC kini memakai seri IMF "Global price of Coal, Australia" (patokan Newcastle, bulanan) di FRED.

Riwayat lama dari Yahoo TIDAK dihapus: dipindah ke indikator arsip BATUBARA_API2 (nonaktif) agar tidak tercampur
dengan seri Newcastle. Nilai yang Anda isi manual tetap di BATUBARA_NEWC. Hanya berjalan bila indikator masih
memakai Yahoo MTF=F, jadi perubahan sumber yang Anda buat sendiri tidak tertimpa.
"""
from django.db import migrations

DESKRIPSI = ("Harga rata-rata bulanan batubara termal Australia (patokan Newcastle) dari IMF via FRED. Angka bulan "
             "berjalan baru keluar sekitar awal bulan berikutnya; untuk harga harian isi manual (Data Manual -> Nilai makro).")


def maju(apps, schema_editor):
    Indikator = apps.get_model('stock_app', 'IndikatorMakro')
    Nilai = apps.get_model('stock_app', 'NilaiMakro')
    ind = Indikator.objects.filter(kode='BATUBARA_NEWC', sumber='YAHOO', kode_sumber__iexact='MTF=F').first()
    if ind is None:
        return
    lama = Nilai.objects.filter(indikator=ind, sumber_tipe='AUTO')
    if lama.exists():
        arsip, _ = Indikator.objects.get_or_create(kode='BATUBARA_API2', defaults=dict(
            nama='Batubara Rotterdam API2 (arsip Yahoo)', kategori=ind.kategori, satuan='USD/ton', sumber='MANUAL',
            kode_sumber='', frekuensi_asli='MINGGUAN', is_aktif=False, urutan=ind.urutan,
            deskripsi='Riwayat lama dari Yahoo MTF=F (kontrak Rotterdam API2). Yahoo berhenti menyediakan datanya '
                      'sejak akhir Desember 2025. Disimpan sebagai arsip; aktifkan bila ingin ditampilkan.'))
        sudah = set(Nilai.objects.filter(indikator=arsip).values_list('minggu_mulai', flat=True))
        lama.exclude(minggu_mulai__in=sudah).update(indikator=arsip)
        lama.filter(minggu_mulai__in=sudah).delete()  # duplikat yang sudah ada di arsip
    ind.nama = 'Batubara Australia (Newcastle, IMF)'
    ind.sumber, ind.kode_sumber, ind.frekuensi_asli = 'FRED', 'PCOALAUUSDM', 'BULANAN'
    ind.deskripsi = DESKRIPSI
    ind.status_sinkron, ind.pesan_sinkron = '', 'Sumber diganti ke FRED PCOALAUUSDM; menunggu sinkron berikutnya.'
    ind.save()


class Migration(migrations.Migration):
    dependencies = [
        ("stock_app", "0021_klasifikasi_bahasa_indonesia"),
    ]
    operations = [
        migrations.RunPython(maju, migrations.RunPython.noop),
    ]
