"""FilterSet untuk endpoint list (butuh: pip install django-filter, dan 'django_filters' di INSTALLED_APPS).

Konvensi query string yang dipakai frontend:
  ?emiten_kode=BBCA            -> filter per kode saham (tidak peka huruf besar/kecil)
  ?tanggal_dari=2026-01-01&tanggal_sampai=2026-06-30
  ?terlambat=true              -> kejadian yang estimasi pulihnya sudah lewat
"""
from django.db.models import Q
from django.utils import timezone
from django_filters import rest_framework as df

from .models import (
    AnakPerusahaan,
    AnalisisBandarmologi,
    AnalisisKualitatif,
    AnalisisSektor,
    AnalisisTeknikal,
    AsetOperasional,
    BoardMember,
    DefinisiKPI,
    HargaSaham,
    IndikatorMakro,
    KejadianPerusahaan,
    KlasifikasiIndustri,
    LaporanArusKas,
    LaporanAsuransi,
    LaporanKeuangan,
    LaporanKeuanganBreakdown,
    LaporanLabaRugi,
    LaporanPembiayaan,
    LaporanPerbankan,
    MetrikAset,
    Neraca,
    NilaiKPI,
    NilaiMakro,
    PembaruanKejadian,
    PeristiwaMakro,
    PosisiPortofolio,
    ProfilPerusahaan,
    ProyeksiLabaRugi,
    RingkasanKeuangan,
    RiwayatDividen,
    Shareholder,
    SkenarioHarga,
    Valuasi,
    WatchlistSaham,
)


def q_terlambat():
    """Kejadian yang estimasi selesainya sudah lewat tetapi belum selesai (sama dengan property `terlambat`)."""
    return Q(
        tanggal_selesai_estimasi__lt=timezone.localdate(),
        tanggal_selesai_aktual__isnull=True,
        status__in=['DIRENCANAKAN', 'BERLANGSUNG'],
    )


class EmitenFilterSet(df.FilterSet):
    """Base: filter ?emiten_kode= untuk model dengan FK langsung ke emiten."""
    emiten_kode = df.CharFilter(field_name='emiten__emiten', lookup_expr='iexact')


# ---------- Profil & klasifikasi ----------

class KlasifikasiIndustriFilter(df.FilterSet):
    sektor = df.CharFilter(lookup_expr='icontains')
    subsektor = df.CharFilter(lookup_expr='icontains')
    industri = df.CharFilter(lookup_expr='icontains')
    # ?dipakai=true : hanya klasifikasi yang dipakai minimal satu emiten (pilihan sektor di Screener/Bandingkan;
    # tanpa ini daftar ikut memuat klasifikasi sisa impor lama yang tidak dipakai emiten mana pun).
    dipakai = df.BooleanFilter(method='saring_dipakai')

    def saring_dipakai(self, qs, name, value):
        return qs.filter(daftar_perusahaan__isnull=False).distinct() if value else qs

    class Meta:
        model = KlasifikasiIndustri
        fields = []


class ProfilPerusahaanFilter(df.FilterSet):
    sektor = df.CharFilter(field_name='klasifikasi__sektor', lookup_expr='iexact')
    subsektor = df.CharFilter(field_name='klasifikasi__subsektor', lookup_expr='iexact')
    # profil emiten tidak punya FK 'emiten' (kodenya field 'emiten' itu sendiri), jadi EmitenFilterSet tidak berlaku di sini
    emiten_kode = df.CharFilter(field_name='emiten', lookup_expr='iexact')

    class Meta:
        model = ProfilPerusahaan
        fields = ['kelompok_usaha', 'jenis_saham', 'is_syariah', 'is_aktif', 'papan_pencatatan']


# ---------- Harga & watchlist ----------

class HargaSahamFilter(EmitenFilterSet):
    tanggal_dari = df.DateFilter(field_name='tanggal', lookup_expr='gte')
    tanggal_sampai = df.DateFilter(field_name='tanggal', lookup_expr='lte')

    class Meta:
        model = HargaSaham
        fields = []


class WatchlistSahamFilter(EmitenFilterSet):
    prioritas_maks = df.NumberFilter(field_name='prioritas', lookup_expr='lte')

    class Meta:
        model = WatchlistSaham
        fields = ['status', 'prioritas', 'jenis']


class SkenarioHargaFilter(EmitenFilterSet):
    class Meta:
        model = SkenarioHarga
        fields = ['skenario']


class PosisiPortofolioFilter(EmitenFilterSet):
    class Meta:
        model = PosisiPortofolio
        fields = []


# ---------- Laporan keuangan ----------

class LaporanKeuanganFilter(EmitenFilterSet):
    tahun_dari = df.NumberFilter(field_name='tahun', lookup_expr='gte')
    tahun_sampai = df.NumberFilter(field_name='tahun', lookup_expr='lte')

    class Meta:
        model = LaporanKeuangan
        fields = ['tahun', 'periode', 'mata_uang', 'sudah_diaudit']


class LaporanTerkaitFilter(df.FilterSet):
    """Untuk laba rugi, neraca, arus kas, dan breakdown (semuanya menempel ke LaporanKeuangan)."""
    emiten_kode = df.CharFilter(field_name='laporan_keuangan__emiten__emiten', lookup_expr='iexact')
    tahun = df.NumberFilter(field_name='laporan_keuangan__tahun')
    periode = df.CharFilter(field_name='laporan_keuangan__periode', lookup_expr='iexact')
    laporan_keuangan = df.NumberFilter(field_name='laporan_keuangan_id')

    class Meta:
        model = LaporanLabaRugi
        fields = []


class LaporanLabaRugiFilter(LaporanTerkaitFilter):
    class Meta(LaporanTerkaitFilter.Meta):
        model = LaporanLabaRugi


class NeracaFilter(LaporanTerkaitFilter):
    class Meta(LaporanTerkaitFilter.Meta):
        model = Neraca


class LaporanArusKasFilter(LaporanTerkaitFilter):
    class Meta(LaporanTerkaitFilter.Meta):
        model = LaporanArusKas


class LaporanKeuanganBreakdownFilter(LaporanTerkaitFilter):
    class Meta(LaporanTerkaitFilter.Meta):
        model = LaporanKeuanganBreakdown
        fields = ['item_yg_dibreakdown', 'kategori', 'kode_mata_uang', 'negara', 'aset_operasional']


# ---------- Korporasi & dividen ----------

class BoardMemberFilter(EmitenFilterSet):
    class Meta:
        model = BoardMember
        fields = ['posisi', 'is_aktif']


class ShareholderFilter(EmitenFilterSet):
    class Meta:
        model = Shareholder
        fields = ['tipe_pemegang_saham', 'pengendali', 'tanggal_data']


class AnakPerusahaanFilter(EmitenFilterSet):
    class Meta:
        model = AnakPerusahaan
        fields = ['jenis', 'status_operasi']


class RiwayatDividenFilter(EmitenFilterSet):
    class Meta:
        model = RiwayatDividen
        fields = ['tahun_fiskal', 'jenis']


# ---------- Analisis, proyeksi, valuasi ----------

class AnalisisKualitatifFilter(EmitenFilterSet):
    class Meta:
        model = AnalisisKualitatif
        fields = ['is_terbaru', 'tipe_moat']


class ProyeksiLabaRugiFilter(df.FilterSet):
    emiten_kode = df.CharFilter(field_name='laporan_historis__emiten__emiten', lookup_expr='iexact')

    class Meta:
        model = ProyeksiLabaRugi
        fields = ['tahun_proyeksi', 'skenario', 'laporan_historis']


class ValuasiFilter(EmitenFilterSet):
    mos_min = df.NumberFilter(field_name='margin_of_safety', lookup_expr='gte',
                              help_text="Margin of safety minimal (%).")

    class Meta:
        model = Valuasi
        fields = ['metode', 'is_aktif']


class AnalisisTeknikalFilter(EmitenFilterSet):
    tanggal_dari = df.DateFilter(field_name='tanggal_analisis', lookup_expr='gte')
    tanggal_sampai = df.DateFilter(field_name='tanggal_analisis', lookup_expr='lte')

    class Meta:
        model = AnalisisTeknikal
        fields = ['status', 'timeframe', 'trend_mayor', 'trend_minor']


class AnalisisBandarmologiFilter(EmitenFilterSet):
    tanggal_dari = df.DateFilter(field_name='tanggal_analisis', lookup_expr='gte')
    tanggal_sampai = df.DateFilter(field_name='tanggal_analisis', lookup_expr='lte')

    class Meta:
        model = AnalisisBandarmologi
        fields = ['fase_bandar', 'status_asing', 'kategori_broksum']


# ---------- Makro & sektor ----------

class PeristiwaMakroFilter(df.FilterSet):
    emiten_kode = df.CharFilter(field_name='emiten_terkait__emiten', lookup_expr='iexact', distinct=True)
    tanggal_dari = df.DateFilter(field_name='tanggal_peristiwa', lookup_expr='gte')
    tanggal_sampai = df.DateFilter(field_name='tanggal_peristiwa', lookup_expr='lte')

    class Meta:
        model = PeristiwaMakro
        fields = ['kategori', 'status', 'horizon_waktu', 'tingkat_dampak']


class AnalisisSektorFilter(df.FilterSet):
    emiten_kode = df.CharFilter(field_name='top_picks__emiten', lookup_expr='iexact', distinct=True)
    sektor_idx = df.NumberFilter(field_name='klasifikasi_idx__id', distinct=True)

    class Meta:
        model = AnalisisSektor
        fields = ['fase_siklus', 'outlook']


# ---------- Aset & kejadian ----------

class AsetOperasionalFilter(EmitenFilterSet):
    komoditas = df.CharFilter(lookup_expr='icontains')

    class Meta:
        model = AsetOperasional
        fields = ['jenis', 'status']


class MetrikAsetFilter(df.FilterSet):
    emiten_kode = df.CharFilter(field_name='aset__emiten__emiten', lookup_expr='iexact')
    tanggal_dari = df.DateFilter(field_name='tanggal_data', lookup_expr='gte')
    tanggal_sampai = df.DateFilter(field_name='tanggal_data', lookup_expr='lte')

    class Meta:
        model = MetrikAset
        fields = ['aset', 'jenis_metrik', 'klasifikasi', 'sumber_tipe']


class KejadianPerusahaanFilter(EmitenFilterSet):
    terlambat = df.BooleanFilter(method='filter_terlambat')
    mulai_dari = df.DateFilter(field_name='tanggal_mulai', lookup_expr='gte')
    mulai_sampai = df.DateFilter(field_name='tanggal_mulai', lookup_expr='lte')

    class Meta:
        model = KejadianPerusahaan
        fields = ['aset', 'kategori', 'status', 'arah_dampak', 'tingkat_dampak']

    def filter_terlambat(self, queryset, name, value):
        if value is None:
            return queryset
        q = q_terlambat()
        return queryset.filter(q) if value else queryset.exclude(q)


class PembaruanKejadianFilter(df.FilterSet):
    emiten_kode = df.CharFilter(field_name='kejadian__emiten__emiten', lookup_expr='iexact')

    class Meta:
        model = PembaruanKejadian
        fields = ['kejadian']


# ---------- Layer generik & spesifik (lintas sektor) ----------

class RingkasanKeuanganFilter(df.FilterSet):
    emiten_kode = df.CharFilter(field_name='laporan_keuangan__emiten__emiten', lookup_expr='iexact')
    kelompok_usaha = df.CharFilter(field_name='laporan_keuangan__emiten__kelompok_usaha', lookup_expr='iexact')
    tahun = df.NumberFilter(field_name='laporan_keuangan__tahun')
    tahun_dari = df.NumberFilter(field_name='laporan_keuangan__tahun', lookup_expr='gte')
    tahun_sampai = df.NumberFilter(field_name='laporan_keuangan__tahun', lookup_expr='lte')
    periode = df.CharFilter(field_name='laporan_keuangan__periode', lookup_expr='iexact')

    class Meta:
        model = RingkasanKeuangan
        fields = ['sumber']


class LaporanSpesifikFilter(df.FilterSet):
    """Base untuk laporan perbankan / asuransi / pembiayaan."""
    emiten_kode = df.CharFilter(field_name='laporan_keuangan__emiten__emiten', lookup_expr='iexact')
    tahun = df.NumberFilter(field_name='laporan_keuangan__tahun')
    tahun_dari = df.NumberFilter(field_name='laporan_keuangan__tahun', lookup_expr='gte')
    periode = df.CharFilter(field_name='laporan_keuangan__periode', lookup_expr='iexact')


class LaporanPerbankanFilter(LaporanSpesifikFilter):
    class Meta:
        model = LaporanPerbankan
        fields = []


class LaporanAsuransiFilter(LaporanSpesifikFilter):
    class Meta:
        model = LaporanAsuransi
        fields = ['jenis_asuransi']


class LaporanPembiayaanFilter(LaporanSpesifikFilter):
    class Meta:
        model = LaporanPembiayaan
        fields = ['jenis_pembiayaan']


class DefinisiKPIFilter(df.FilterSet):
    class Meta:
        model = DefinisiKPI
        fields = ['kelompok_usaha', 'arah_baik', 'is_aktif']


class NilaiKPIFilter(EmitenFilterSet):
    kpi_kode = df.CharFilter(field_name='kpi__kode', lookup_expr='iexact')
    kelompok_usaha = df.CharFilter(field_name='kpi__kelompok_usaha', lookup_expr='iexact')
    tanggal_dari = df.DateFilter(field_name='tanggal_data', lookup_expr='gte')
    tanggal_sampai = df.DateFilter(field_name='tanggal_data', lookup_expr='lte')
    level_aset = df.BooleanFilter(field_name='aset', lookup_expr='isnull', exclude=True,
                                  help_text="true = hanya KPI level aset; false = hanya level perusahaan.")

    class Meta:
        model = NilaiKPI
        fields = ['kpi', 'aset']


# ---------- Indikator makro (mingguan) ----------

class IndikatorMakroFilter(df.FilterSet):
    class Meta:
        model = IndikatorMakro
        fields = ['kategori', 'sumber', 'frekuensi_asli', 'is_aktif']


class NilaiMakroFilter(df.FilterSet):
    indikator_kode = df.CharFilter(field_name='indikator__kode', lookup_expr='iexact')
    kategori = df.CharFilter(field_name='indikator__kategori', lookup_expr='iexact')
    dari = df.DateFilter(field_name='minggu_mulai', lookup_expr='gte')
    sampai = df.DateFilter(field_name='minggu_mulai', lookup_expr='lte')

    class Meta:
        model = NilaiMakro
        fields = ['indikator', 'sumber_tipe']


# ---------- Layer spesifik: sektor non-keuangan (dibangkitkan dari sektoral_katalog) ----------

from .models import (
    LaporanPertambangan,
    LaporanPerkebunan,
    LaporanProperti,
    LaporanRetail,
    LaporanManufaktur,
    LaporanEnergiInfra,
    LaporanTelkoTeknologi,
    LaporanKesehatan,
    LaporanLogistik,
    LaporanJasa,
    LaporanSekuritas,
)


class LaporanPertambanganFilter(LaporanSpesifikFilter):
    class Meta:
        model = LaporanPertambangan
        fields = []


class LaporanPerkebunanFilter(LaporanSpesifikFilter):
    class Meta:
        model = LaporanPerkebunan
        fields = []


class LaporanPropertiFilter(LaporanSpesifikFilter):
    class Meta:
        model = LaporanProperti
        fields = []


class LaporanRetailFilter(LaporanSpesifikFilter):
    class Meta:
        model = LaporanRetail
        fields = []


class LaporanManufakturFilter(LaporanSpesifikFilter):
    class Meta:
        model = LaporanManufaktur
        fields = []


class LaporanEnergiInfraFilter(LaporanSpesifikFilter):
    class Meta:
        model = LaporanEnergiInfra
        fields = []


class LaporanTelkoTeknologiFilter(LaporanSpesifikFilter):
    class Meta:
        model = LaporanTelkoTeknologi
        fields = []


class LaporanKesehatanFilter(LaporanSpesifikFilter):
    class Meta:
        model = LaporanKesehatan
        fields = []


class LaporanLogistikFilter(LaporanSpesifikFilter):
    class Meta:
        model = LaporanLogistik
        fields = []


class LaporanJasaFilter(LaporanSpesifikFilter):
    class Meta:
        model = LaporanJasa
        fields = []


class LaporanSekuritasFilter(LaporanSpesifikFilter):
    class Meta:
        model = LaporanSekuritas
        fields = []


# ---------- Konsentrasi kepemilikan (HSC) ----------
from .models import KonsentrasiKepemilikan  # noqa: E402


class KonsentrasiKepemilikanFilter(EmitenFilterSet):
    terbaru = df.BooleanFilter(method='filter_terbaru', label="Hanya pengumuman terbaru")

    class Meta:
        model = KonsentrasiKepemilikan
        fields = ['baru', 'tanggal_data', 'tanda']

    def filter_terbaru(self, qs, name, value):
        if not value:
            return qs
        from django.db.models import Max
        m = KonsentrasiKepemilikan.objects.aggregate(m=Max('tanggal_data'))['m']
        return qs.filter(tanggal_data=m) if m else qs.none()


# ---------- Ringkasan perdagangan & kepemilikan >5% ----------
from .models import KepemilikanLimaPersen, RingkasanPerdagangan  # noqa: E402


class RingkasanPerdaganganFilter(EmitenFilterSet):
    terbaru = df.BooleanFilter(method='filter_terbaru', label="Hanya tanggal terbaru")

    class Meta:
        model = RingkasanPerdagangan
        fields = ['tanggal']

    def filter_terbaru(self, qs, name, value):
        if not value:
            return qs
        from django.db.models import Max
        m = RingkasanPerdagangan.objects.aggregate(m=Max('tanggal'))['m']
        return qs.filter(tanggal=m) if m else qs.none()


class KepemilikanLimaPersenFilter(EmitenFilterSet):
    posisi_terkini = df.BooleanFilter(method='filter_terkini', label="Hanya posisi terkini tiap investor (tanpa yang sudah keluar)")

    class Meta:
        model = KepemilikanLimaPersen
        fields = ['tanggal_data', 'jenis_perubahan', 'status_investor']

    def filter_terkini(self, qs, name, value):
        if not value:
            return qs
        from django.db.models import Max
        terbaru = (KepemilikanLimaPersen.objects.values('emiten_id', 'kunci').annotate(t=Max('tanggal_data')))
        pasangan = {(x['emiten_id'], x['kunci']): x['t'] for x in terbaru}
        ids = [o['id'] for o in qs.values('id', 'emiten_id', 'kunci', 'tanggal_data')
               if pasangan.get((o['emiten_id'], o['kunci'])) == o['tanggal_data']]
        return qs.filter(id__in=ids).exclude(jenis_perubahan='KELUAR')


# ---------- Dokumen PDF ----------
from .models import CatatanLaporan, DokumenPdf, HalamanDokumen  # noqa: E402


class DokumenPdfFilter(EmitenFilterSet):
    class Meta:
        model = DokumenPdf
        fields = ['jenis', 'tahun', 'periode']


class CatatanLaporanFilter(EmitenFilterSet):
    tahun = df.NumberFilter(field_name='dokumen__tahun')
    periode = df.CharFilter(field_name='dokumen__periode', lookup_expr='iexact')

    class Meta:
        model = CatatanLaporan
        fields = ['dokumen', 'kategori', 'penting', 'nomor']


class HalamanDokumenFilter(df.FilterSet):
    emiten_kode = df.CharFilter(field_name='dokumen__emiten__emiten', lookup_expr='iexact')

    class Meta:
        model = HalamanDokumen
        fields = ['dokumen', 'bab', 'nomor']


from .models import DokumenRiset  # noqa: E402


class DokumenRisetFilter(df.FilterSet):
    """?emiten_kode=BBCA&cakupan=sektor&sektor=Energi&kategori=riset_sekuritas&tahun=2026"""
    emiten_kode = df.CharFilter(field_name='emiten__emiten', lookup_expr='iexact')
    sektor = df.CharFilter(lookup_expr='iexact')
    tahun = df.NumberFilter(field_name='tanggal_dokumen__year')
    tanpa_emiten = df.BooleanFilter(field_name='emiten', lookup_expr='isnull')

    class Meta:
        model = DokumenRiset
        fields = ['cakupan', 'kategori', 'emiten', 'status_teks']
