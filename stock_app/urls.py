"""Routing API. Di urls.py proyek: path('api/', include('<nama_app>.urls'))."""
from django.urls import include, path
from rest_framework.routers import DefaultRouter

from . import views as v
from . import views_impor as vi

router = DefaultRouter()

# Profil, harga, watchlist
router.register('klasifikasi', v.KlasifikasiIndustriViewSet, basename='klasifikasi')
router.register('emiten', v.ProfilPerusahaanViewSet, basename='emiten')
router.register('harga-saham', v.HargaSahamViewSet, basename='harga-saham')
router.register('watchlist', v.WatchlistSahamViewSet, basename='watchlist')
router.register('skenario-harga', v.SkenarioHargaViewSet, basename='skenario-harga')
router.register('posisi-portofolio', v.PosisiPortofolioViewSet, basename='posisi-portofolio')
router.register('rencana-investasi', v.RencanaInvestasiViewSet, basename='rencana-investasi')

# Laporan keuangan
router.register('laporan-keuangan', v.LaporanKeuanganViewSet, basename='laporan-keuangan')
router.register('laba-rugi', v.LaporanLabaRugiViewSet, basename='laba-rugi')
router.register('neraca', v.NeracaViewSet, basename='neraca')
router.register('arus-kas', v.LaporanArusKasViewSet, basename='arus-kas')
router.register('breakdown', v.LaporanKeuanganBreakdownViewSet, basename='breakdown')

# Korporasi & dividen
router.register('direksi-komisaris', v.BoardMemberViewSet, basename='direksi-komisaris')
router.register('pemegang-saham', v.ShareholderViewSet, basename='pemegang-saham')
router.register('anak-perusahaan', v.AnakPerusahaanViewSet, basename='anak-perusahaan')
router.register('dividen', v.RiwayatDividenViewSet, basename='dividen')
router.register('hsc', v.KonsentrasiKepemilikanViewSet, basename='hsc')
router.register('ringkasan-saham', v.RingkasanPerdaganganViewSet, basename='ringkasan-saham')
router.register('kepemilikan-5persen', v.KepemilikanLimaPersenViewSet, basename='kepemilikan-5persen')
router.register('dokumen-pdf', v.DokumenPdfViewSet, basename='dokumen-pdf')
router.register('catatan-laporan', v.CatatanLaporanViewSet, basename='catatan-laporan')
router.register('halaman-dokumen', v.HalamanDokumenViewSet, basename='halaman-dokumen')
router.register('temuan-ai', v.TemuanAIViewSet, basename='temuan-ai')

# Analisis, proyeksi, valuasi
router.register('analisis-kualitatif', v.AnalisisKualitatifViewSet, basename='analisis-kualitatif')
router.register('lampiran-kualitatif', v.LampiranAnalisisKualitatifViewSet, basename='lampiran-kualitatif')
router.register('proyeksi', v.ProyeksiLabaRugiViewSet, basename='proyeksi')
router.register('valuasi', v.ValuasiViewSet, basename='valuasi')
router.register('teknikal', v.AnalisisTeknikalViewSet, basename='teknikal')
router.register('bandarmologi', v.AnalisisBandarmologiViewSet, basename='bandarmologi')

# Makro & sektor
router.register('makro', v.PeristiwaMakroViewSet, basename='makro')
router.register('sektor', v.AnalisisSektorViewSet, basename='sektor')
router.register('lampiran-sektor', v.LampiranAnalisisSektorViewSet, basename='lampiran-sektor')

# Aset & kejadian
router.register('aset', v.AsetOperasionalViewSet, basename='aset')
router.register('metrik-aset', v.MetrikAsetViewSet, basename='metrik-aset')
router.register('kejadian', v.KejadianPerusahaanViewSet, basename='kejadian')
router.register('pembaruan-kejadian', v.PembaruanKejadianViewSet, basename='pembaruan-kejadian')

# Layer generik (lintas sektor) & layer spesifik (sektor keuangan) + KPI sektoral
router.register('ringkasan-keuangan', v.RingkasanKeuanganViewSet, basename='ringkasan-keuangan')
router.register('laporan-perbankan', v.LaporanPerbankanViewSet, basename='laporan-perbankan')
router.register('laporan-asuransi', v.LaporanAsuransiViewSet, basename='laporan-asuransi')
router.register('laporan-pembiayaan', v.LaporanPembiayaanViewSet, basename='laporan-pembiayaan')
# Laporan sektoral non-keuangan (dibangkitkan dari sektoral_katalog)
router.register('laporan-pertambangan', v.LaporanPertambanganViewSet, basename='laporan-pertambangan')
router.register('laporan-perkebunan', v.LaporanPerkebunanViewSet, basename='laporan-perkebunan')
router.register('laporan-properti', v.LaporanPropertiViewSet, basename='laporan-properti')
router.register('laporan-retail', v.LaporanRetailViewSet, basename='laporan-retail')
router.register('laporan-manufaktur', v.LaporanManufakturViewSet, basename='laporan-manufaktur')
router.register('laporan-energi-infra', v.LaporanEnergiInfraViewSet, basename='laporan-energi-infra')
router.register('laporan-telko-teknologi', v.LaporanTelkoTeknologiViewSet, basename='laporan-telko-teknologi')
router.register('laporan-kesehatan', v.LaporanKesehatanViewSet, basename='laporan-kesehatan')
router.register('laporan-logistik', v.LaporanLogistikViewSet, basename='laporan-logistik')
router.register('laporan-jasa', v.LaporanJasaViewSet, basename='laporan-jasa')
router.register('laporan-sekuritas', v.LaporanSekuritasViewSet, basename='laporan-sekuritas')

router.register('kpi-definisi', v.DefinisiKPIViewSet, basename='kpi-definisi')
router.register('kpi-nilai', v.NilaiKPIViewSet, basename='kpi-nilai')

# Indikator makro mingguan (yield, kurs, komoditas, indeks)
router.register('indikator-makro', v.IndikatorMakroViewSet, basename='indikator-makro')
router.register('nilai-makro', v.NilaiMakroViewSet, basename='nilai-makro')

urlpatterns = [
    path('impor/tugas/', vi.TugasImporView.as_view(), name='impor-tugas'),
    path('impor/berkas/', vi.BerkasImporView.as_view(), name='impor-berkas'),
    path('impor/unggah/', vi.UnggahImporView.as_view(), name='impor-unggah'),
    path('impor/unduh-idx/', vi.UnduhIdxView.as_view(), name='impor-unduh-idx'),
    path('dashboard/', v.DashboardView.as_view(), name='dashboard'),
    path('banding/', v.BandingView.as_view(), name='banding'),
    path('screener/', v.ScreenerView.as_view(), name='screener'),
    path('nilai-wajar/<str:kode>/', v.NilaiWajarView.as_view(), name='nilai-wajar'),
    path('radar/', v.RadarView.as_view(), name='radar'),
    path('makro-ringkasan/', v.RingkasanMakroView.as_view(), name='makro-ringkasan'),
    path('', include(router.urls)),
]
