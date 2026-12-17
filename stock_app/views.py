"""ViewSet + endpoint dashboard untuk aplikasi monitoring saham.

Autentikasi/izin mengikuti DEFAULT_PERMISSION_CLASSES di settings (disarankan IsAuthenticated).
Semua queryset sudah memakai select_related / prefetch_related sesuai kebutuhan serializer.
"""
from django.core.exceptions import ObjectDoesNotExist
from django.db import transaction
from django.db.models import Case, Count, IntegerField, OuterRef, Q, Subquery, When
from django.utils import timezone
from django.utils.dateparse import parse_date
from django_filters.rest_framework import DjangoFilterBackend
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.filters import OrderingFilter, SearchFilter
from rest_framework.parsers import FormParser, JSONParser, MultiPartParser
from rest_framework.response import Response
from rest_framework.views import APIView

from . import filters as f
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
    LampiranAnalisisKualitatif,
    LampiranAnalisisSektor,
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
from .serializers import (
    AnakPerusahaanSerializer,
    AnalisisBandarmologiSerializer,
    AnalisisKualitatifSerializer,
    AnalisisSektorSerializer,
    AnalisisTeknikalSerializer,
    AsetOperasionalDetailSerializer,
    AsetOperasionalSerializer,
    BoardMemberSerializer,
    DefinisiKPISerializer,
    HargaSahamSerializer,
    IndikatorMakroSerializer,
    KejadianPerusahaanDetailSerializer,
    KejadianPerusahaanSerializer,
    KlasifikasiIndustriSerializer,
    LampiranAnalisisKualitatifSerializer,
    LampiranAnalisisSektorSerializer,
    LaporanArusKasSerializer,
    LaporanAsuransiSerializer,
    LaporanKeuanganBreakdownSerializer,
    LaporanKeuanganDetailSerializer,
    LaporanKeuanganSerializer,
    LaporanLabaRugiSerializer,
    LaporanPembiayaanSerializer,
    LaporanPerbankanSerializer,
    MetrikAsetSerializer,
    NeracaSerializer,
    NilaiKPISerializer,
    NilaiMakroSerializer,
    PembaruanKejadianSerializer,
    PeristiwaMakroSerializer,
    PosisiPortofolioSerializer,
    ProfilPerusahaanDetailSerializer,
    ProfilPerusahaanRingkasSerializer,
    ProfilPerusahaanSerializer,
    ProyeksiLabaRugiSerializer,
    RingkasanKeuanganSerializer,
    RiwayatDividenSerializer,
    ShareholderSerializer,
    SkenarioHargaSerializer,
    SkenarioSetSerializer,
    TimelineItemSerializer,
    ValuasiSerializer,
    WatchlistSahamSerializer,
    bangun_timeline_emiten,
)
from .management.analisis_cheatsheet import bangun_nilai_wajar, bangun_screener
from .management.keuangan_tren import bangun_keuangan
from .management.aset_simulasi import bangun_aset_kinerja, bangun_simulasi
from .management.segmen import bangun_segmen
from .management.sektoral import bangun_sektoral
from .services import bangun_banding, bangun_tren, hitung_pasar, kpi_terbaru, ringkas_makro, ringkas_spesifik

BULK_MAKS = 5000


# ==========================================
# BASE
# ==========================================

class BaseViewSet(viewsets.ModelViewSet):
    """CRUD + filter (?field=), pencarian (?search=), pengurutan (?ordering=-field).
    Parser multipart diaktifkan agar upload gambar (grafik, lampiran) bisa lewat form-data."""
    filter_backends = [DjangoFilterBackend, SearchFilter, OrderingFilter]
    parser_classes = [JSONParser, MultiPartParser, FormParser]


def _aman(relasi_getter):
    """Ambil relasi OneToOne balik; None bila belum ada datanya."""
    try:
        return relasi_getter()
    except ObjectDoesNotExist:
        return None


def watchlist_queryset():
    """Watchlist + harga terakhir (anotasi, menghindari 1 query per baris)."""
    harga_terbaru = (
        HargaSaham.objects.filter(emiten=OuterRef('emiten')).order_by('-tanggal').values('close')[:1]
    )
    return (
        WatchlistSaham.objects.select_related('emiten', 'emiten__posisi')
        .prefetch_related('emiten__skenario_harga')
        .annotate(harga_terakhir_anotasi=Subquery(harga_terbaru))
    )


def _anotasi_harga(qs):
    """Tambahkan harga_terakhir_anotasi (close terbaru emiten baris itu) ke queryset berfield `emiten`."""
    return qs.annotate(harga_terakhir_anotasi=Subquery(
        HargaSaham.objects.filter(emiten=OuterRef('emiten')).order_by('-tanggal').values('close')[:1]
    ))


# ==========================================
# 1. PROFIL & KLASIFIKASI
# ==========================================

class KlasifikasiIndustriViewSet(BaseViewSet):
    queryset = KlasifikasiIndustri.objects.all()
    serializer_class = KlasifikasiIndustriSerializer
    filterset_class = f.KlasifikasiIndustriFilter
    search_fields = ['sektor', 'subsektor', 'industri', 'subindustri']


class ProfilPerusahaanViewSet(BaseViewSet):
    """Lookup memakai KODE EMITEN: /emiten/BBCA/ (huruf kecil juga diterima)."""
    queryset = ProfilPerusahaan.objects.select_related('klasifikasi')
    lookup_field = 'emiten'
    lookup_value_regex = '[A-Za-z0-9]{4}'
    filterset_class = f.ProfilPerusahaanFilter
    search_fields = ['emiten', 'nama', 'bidang_usaha_utama']
    ordering_fields = ['emiten', 'nama', 'tanggal_pencatatan']

    def get_queryset(self):
        qs = super().get_queryset()
        if self.action == 'retrieve':
            qs = qs.prefetch_related(
                'anak_perusahaan', 'board_members', 'shareholders', 'aset_operasional__anak_perusahaan',
            )
        return qs

    def get_serializer_class(self):
        if self.action == 'list':
            return ProfilPerusahaanRingkasSerializer
        if self.action == 'retrieve':
            return ProfilPerusahaanDetailSerializer
        return ProfilPerusahaanSerializer

    def get_object(self):
        kunci = self.lookup_url_kwarg or self.lookup_field
        self.kwargs[kunci] = self.kwargs[kunci].upper()
        return super().get_object()

    @action(detail=True, methods=['get'])
    def timeline(self, request, emiten=None):
        """Kejadian + pembaruannya dalam satu urutan waktu. Parameter: ?dari=YYYY-MM-DD&sampai=YYYY-MM-DD"""
        obj = self.get_object()
        dari = parse_date(request.query_params.get('dari', '')) if request.query_params.get('dari') else None
        sampai = parse_date(request.query_params.get('sampai', '')) if request.query_params.get('sampai') else None
        if (request.query_params.get('dari') and dari is None) or (request.query_params.get('sampai') and sampai is None):
            return Response({'detail': "Format tanggal harus YYYY-MM-DD."}, status=status.HTTP_400_BAD_REQUEST)
        return Response(TimelineItemSerializer(bangun_timeline_emiten(obj, dari, sampai), many=True).data)

    @action(detail=True, methods=['get'])
    def aset(self, request, emiten=None):
        """Semua aset operasional emiten lengkap dengan metrik terbaru, umur cadangan, dan nilai lahan."""
        obj = self.get_object()
        qs = obj.aset_operasional.select_related('emiten', 'anak_perusahaan').prefetch_related('metrik')
        return Response(AsetOperasionalDetailSerializer(qs, many=True, context=self.get_serializer_context()).data)

    @action(detail=True, methods=['get'], url_path='aset-kinerja')
    def aset_kinerja(self, request, emiten=None):
        """Kinerja per aset operasional dari baris Breakdown yang ditautkan ke aset (pendapatan, margin, aset,
        pendapatan per kapasitas) + patokan untuk simulator. ?laporan=<id>&jenis=ARMADA"""
        obj = self.get_object()
        return Response(bangun_aset_kinerja(obj, request.query_params.get('laporan'), request.query_params.get('jenis') or None))

    @action(detail=True, methods=['get'], url_path='simulasi-aset')
    def simulasi_aset(self, request, emiten=None):
        """Simulasi dampak aset/proyek baru (skenario berbasis asumsi). Uang dalam satuan penuh mata uang laporan.
        Parameter: kapasitas, harga, capex, biaya_variabel, biaya_tetap, nilai_sisa (angka);
        utilisasi, porsi_utang, bunga, pajak, diskonto, kenaikan_harga, kenaikan_biaya (persen, mis. 85);
        umur, tenor, rampup, konstruksi (tahun); sumber_ekuitas=kas|saham; jenis=<jenis aset untuk patokan>.
        Yang kosong diisi dari patokan aset emiten sendiri bila ada."""
        obj = self.get_object()
        q = request.query_params
        angka = ('kapasitas', 'harga', 'capex', 'biaya_variabel', 'biaya_tetap', 'nilai_sisa', 'umur', 'tenor', 'rampup', 'konstruksi')
        persen = ('utilisasi', 'porsi_utang', 'bunga', 'pajak', 'diskonto', 'kenaikan_harga', 'kenaikan_biaya')
        param = {}
        try:
            for k in angka:
                if q.get(k) not in (None, ''):
                    param[k] = float(q[k])
            for k in persen:
                if q.get(k) not in (None, ''):
                    param[k] = float(q[k]) / 100.0
        except ValueError:
            return Response({'detail': "Semua parameter harus berupa angka."}, status=status.HTTP_400_BAD_REQUEST)
        param['sumber_ekuitas'] = 'saham' if q.get('sumber_ekuitas') == 'saham' else 'kas'
        return Response(bangun_simulasi(obj, param, q.get('jenis') or None))

    @action(detail=True, methods=['get'])
    def tren(self, request, emiten=None):
        """Riwayat angka generik per periode + YoY, siap untuk tabel/grafik tren. ?limit=24"""
        obj = self.get_object()
        try:
            limit = max(1, min(int(request.query_params.get('limit', 24)), 100))
        except ValueError:
            return Response({'detail': "limit harus angka."}, status=status.HTTP_400_BAD_REQUEST)
        return Response(bangun_tren(obj, limit))

    @action(detail=True, methods=['get'])
    def keuangan(self, request, emiten=None):
        """Data grafik keuangan lengkap: laba rugi, neraca, arus kas, rasio kesehatan & skor. ?limit=40"""
        obj = self.get_object()
        try:
            limit = max(1, min(int(request.query_params.get('limit', 40)), 120))
        except ValueError:
            return Response({'detail': "limit harus angka."}, status=status.HTTP_400_BAD_REQUEST)
        return Response(bangun_keuangan(obj, limit))

    @action(detail=True, methods=['get'])
    def segmen(self, request, emiten=None):
        """Kontribusi segmen (produk/negara/pelanggan/mata uang), margin per segmen, eksposur kurs & sensitivitas.
        ?laporan=<id laporan keuangan> untuk memilih periode (default: terbaru yang punya data Breakdown)."""
        obj = self.get_object()
        return Response(bangun_segmen(obj, request.query_params.get('laporan')))

    @action(detail=True, methods=['get'])
    def sektoral(self, request, emiten=None):
        """Laporan sektoral sesuai kelompok usaha emiten (pertambangan, perkebunan, properti, retail, perbankan, dst)
        beserta rasio turunannya per periode. ?limit=16"""
        obj = self.get_object()
        try:
            limit = max(1, min(int(request.query_params.get('limit', 16)), 60))
        except ValueError:
            return Response({'detail': "limit harus angka."}, status=status.HTTP_400_BAD_REQUEST)
        return Response(bangun_sektoral(obj, limit))

    @action(detail=True, methods=['get'])
    def kpi(self, request, emiten=None):
        """Deret waktu KPI sektoral emiten, dikelompokkan per KPI. Filter: ?kode=SSSG"""
        obj = self.get_object()
        qs = obj.nilai_kpi.select_related('kpi', 'aset')
        kode = request.query_params.get('kode')
        if kode:
            qs = qs.filter(kpi__kode__iexact=kode)
        grup = {}
        for n in qs.order_by('kpi__kode', 'tanggal_data'):
            g = grup.setdefault(n.kpi.kode, {'kpi': DefinisiKPISerializer(n.kpi).data, 'seri': []})
            g['seri'].append({
                'tanggal_data': n.tanggal_data, 'nilai': str(n.nilai),
                'aset': n.aset.nama if n.aset else None, 'sumber_tipe': n.sumber_tipe,
            })
        return Response(list(grup.values()))

    @action(detail=True, methods=['get'], url_path='kpi-statistik')
    def kpi_statistik(self, request, emiten=None):
        """Kinerja KPI dari tahun ke tahun: rata-rata, std, pita +-1/+-2 std, z-score, rata-rata per tahun.
        Satu entri per KPI (dan per aset bila KPI level aset). Filter: ?kode=SSSG"""
        from .management.kpi_statistik import hitung_seri
        obj = self.get_object()
        qs = obj.nilai_kpi.select_related('kpi', 'aset')
        kode = request.query_params.get('kode')
        if kode:
            qs = qs.filter(kpi__kode__iexact=kode)
        grup = {}
        for n in qs.order_by('kpi__kode', 'tanggal_data'):
            kunci = (n.kpi.kode, n.aset_id)
            g = grup.setdefault(kunci, {'kpi': n.kpi, 'aset': n.aset.nama if n.aset else None, 'titik': []})
            g['titik'].append((n.tanggal_data, float(n.nilai)))
        hasil = []
        for g in grup.values():
            st = hitung_seri(g['titik'], g['kpi'].arah_baik)
            if not st:
                continue
            hasil.append({
                'kode': g['kpi'].kode, 'nama': g['kpi'].nama, 'satuan': g['kpi'].satuan,
                'arah_baik': g['kpi'].arah_baik, 'deskripsi': g['kpi'].deskripsi, 'aset': g['aset'], **st,
            })
        hasil.sort(key=lambda r: (r['aset'] is not None, r['kode'], r['aset'] or ''))
        return Response({'emiten': obj.emiten, 'nama': obj.nama, 'kelompok_usaha': obj.kelompok_usaha, 'kpi': hasil})

    @action(detail=True, methods=['get'], url_path='kpi-tersedia')
    def kpi_tersedia(self, request, emiten=None):
        """KPI yang relevan untuk kelompok usaha emiten ini (bahan dropdown form input KPI)."""
        obj = self.get_object()
        qs = DefinisiKPI.objects.filter(is_aktif=True).filter(Q(kelompok_usaha='UMUM') | Q(kelompok_usaha=obj.kelompok_usaha))
        return Response(DefinisiKPISerializer(qs, many=True).data)

    @action(detail=True, methods=['get'])
    def ringkasan(self, request, emiten=None):
        """Satu panggilan untuk halaman detail saham: harga, laporan terbaru, PER/PBV/yield,
        valuasi aktif, kejadian aktif, analisis terbaru, dan status watchlist."""
        e = self.get_object()
        ctx = self.get_serializer_context()

        harga = e.harga_harian.first()
        laporan = (
            e.laporan_keuangan
            .select_related(
                'ringkasan', 'laporan_laba_rugi', 'neraca', 'laporan_arus_kas',
                'laporan_perbankan', 'laporan_asuransi', 'laporan_pembiayaan',
            )
            .prefetch_related('breakdown')
            .first()
        )

        pasar = hitung_pasar(e, harga, laporan)
        dividen_terakhir = e.riwayat_dividen.first()

        watchlist = _aman(lambda: e.watchlist)
        # selalu yang bertanggal paling baru (bukan bergantung pada penanda 'is_terbaru' atau urutan bawaan)
        urut = ('-tanggal_analisis', '-id')
        kualitatif = e.analisis_kualitatif.prefetch_related('lampiran').order_by(*urut).first()
        teknikal = e.analisis_teknikal.order_by(*urut).first()
        bandar = e.analisis_bandarmologi.order_by(*urut).first()

        return Response({
            'profil': ProfilPerusahaanSerializer(e, context=ctx).data,
            'harga_terakhir': {'tanggal': harga.tanggal, 'close': harga.close} if harga else None,
            'laporan_terbaru': LaporanKeuanganDetailSerializer(laporan, context=ctx).data if laporan else None,
            'pasar': pasar,
            'spesifik': ringkas_spesifik(laporan) if laporan else {},
            'kpi_terbaru': kpi_terbaru(e, sampai=laporan.periode_laporan if laporan else None),
            'dividen_terakhir': RiwayatDividenSerializer(dividen_terakhir, context=ctx).data if dividen_terakhir else None,
            'valuasi_aktif': ValuasiSerializer(e.riwayat_valuasi.filter(is_aktif=True)[:5], many=True, context=ctx).data,
            'kejadian_aktif': KejadianPerusahaanSerializer(
                e.kejadian.filter(status__in=['DIRENCANAKAN', 'BERLANGSUNG']).select_related('aset')
                .prefetch_related('laporan_terdampak'),
                many=True, context=ctx,
            ).data,
            'jumlah_aset_operasional': e.aset_operasional.count(),
            'analisis_kualitatif_terbaru': AnalisisKualitatifSerializer(kualitatif, context=ctx).data if kualitatif else None,
            'analisis_teknikal_terbaru': AnalisisTeknikalSerializer(teknikal, context=ctx).data if teknikal else None,
            'bandarmologi_terbaru': AnalisisBandarmologiSerializer(bandar, context=ctx).data if bandar else None,
            'watchlist': WatchlistSahamSerializer(watchlist, context=ctx).data if watchlist else None,
            'hsc': _hsc_aktif(e),
        })


# ==========================================
# 2. HARGA & WATCHLIST
# ==========================================

class HargaSahamViewSet(BaseViewSet):
    queryset = HargaSaham.objects.select_related('emiten')
    serializer_class = HargaSahamSerializer
    filterset_class = f.HargaSahamFilter
    ordering_fields = ['tanggal', 'close', 'volume']

    @action(detail=False, methods=['post'])
    def bulk(self, request):
        """Impor/perbarui banyak harga sekaligus (upsert per emiten + tanggal). Body: list objek harga.
        Semua-atau-tidak-sama-sekali: bila ada satu baris tidak valid, tidak ada yang disimpan."""
        data = request.data
        if not isinstance(data, list):
            return Response({'detail': "Body harus berupa list objek."}, status=status.HTTP_400_BAD_REQUEST)
        if len(data) > BULK_MAKS:
            return Response({'detail': f"Maksimal {BULK_MAKS} baris per permintaan."}, status=status.HTTP_400_BAD_REQUEST)

        ctx = self.get_serializer_context()
        serializers_siap, galat, terlihat = [], [], set()
        for i, item in enumerate(data):
            if not isinstance(item, dict):
                galat.append({'baris': i, 'galat': {'detail': "Setiap baris harus berupa objek."}})
                continue
            kunci = (str(item.get('emiten')), str(item.get('tanggal')))
            if kunci in terlihat:
                galat.append({'baris': i, 'galat': {'tanggal': "Duplikat emiten + tanggal di dalam payload."}})
                continue
            terlihat.add(kunci)
            try:
                ada = HargaSaham.objects.filter(emiten_id=item.get('emiten'), tanggal=item.get('tanggal')).first()
            except Exception:  # nilai emiten/tanggal tak valid -> biarkan serializer yang melaporkan
                ada = None
            s = HargaSahamSerializer(ada, data=item, context=ctx)
            if s.is_valid():
                serializers_siap.append((s, ada is not None))
            else:
                galat.append({'baris': i, 'galat': s.errors})

        if galat:
            return Response({'disimpan': 0, 'galat': galat}, status=status.HTTP_400_BAD_REQUEST)

        with transaction.atomic():
            for s, _ in serializers_siap:
                s.save()
        diperbarui = sum(1 for _, ada in serializers_siap if ada)
        return Response({'dibuat': len(serializers_siap) - diperbarui, 'diperbarui': diperbarui, 'galat': []})


class WatchlistSahamViewSet(BaseViewSet):
    serializer_class = WatchlistSahamSerializer
    filterset_class = f.WatchlistSahamFilter
    search_fields = ['emiten__emiten', 'emiten__nama', 'alasan', 'kondisi_keluar']
    ordering_fields = ['prioritas', 'tanggal_masuk', 'tanggal_tinjau', 'emiten__emiten']

    def get_queryset(self):
        return watchlist_queryset()


class SkenarioHargaViewSet(BaseViewSet):
    """Skenario bear/base/bull per emiten. `POST /skenario-harga/simpan-set/` menyimpan ketiganya sekaligus."""
    queryset = SkenarioHarga.objects.select_related('emiten')
    serializer_class = SkenarioHargaSerializer
    filterset_class = f.SkenarioHargaFilter
    search_fields = ['emiten__emiten', 'emiten__nama', 'asumsi']
    ordering_fields = ['harga_target', 'skenario', 'emiten__emiten']

    @action(detail=False, methods=['post'], url_path='simpan-set')
    def simpan_set(self, request):
        """Ganti seluruh skenario satu emiten: {emiten: id, skenario: [{skenario, harga_target, probabilitas, horizon_bulan, asumsi}]}.
        Skenario yang tidak dikirim dihapus; urutan harga (bear < base < bull) dan total peluang (<= 100%) divalidasi bersama."""
        ser = SkenarioSetSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        emiten, daftar = ser.validated_data['emiten'], ser.validated_data['skenario']
        with transaction.atomic():
            SkenarioHarga.objects.filter(emiten=emiten).exclude(skenario__in=[x['skenario'] for x in daftar]).delete()
            for x in daftar:
                SkenarioHarga.objects.update_or_create(
                    emiten=emiten, skenario=x['skenario'],
                    defaults={'harga_target': x['harga_target'], 'probabilitas': x.get('probabilitas'),
                              'horizon_bulan': x.get('horizon_bulan'), 'asumsi': x.get('asumsi', '')},
                )
        hasil = SkenarioHarga.objects.filter(emiten=emiten).select_related('emiten')
        return Response(SkenarioHargaSerializer(hasil, many=True).data)


class PosisiPortofolioViewSet(BaseViewSet):
    """Kepemilikan saat ini. List menyertakan bobot tiap posisi terhadap total nilai pasar portofolio."""
    serializer_class = PosisiPortofolioSerializer
    filterset_class = f.PosisiPortofolioFilter
    search_fields = ['emiten__emiten', 'emiten__nama', 'catatan']
    ordering_fields = ['emiten__emiten', 'jumlah_lot', 'harga_rata_rata', 'tanggal_beli']

    def get_queryset(self):
        qs = PosisiPortofolio.objects.select_related('emiten', 'emiten__klasifikasi', 'emiten__watchlist')
        return _anotasi_harga(qs)

    def get_serializer_context(self):
        ctx = super().get_serializer_context()
        if self.action == 'list':
            total = 0.0
            for p in self.get_queryset():
                if p.harga_terakhir_anotasi is not None:
                    total += float(p.harga_terakhir_anotasi) * p.jumlah_lembar
            ctx['total_nilai_pasar'] = total
        return ctx


# ==========================================
# 3. LAPORAN KEUANGAN
# ==========================================

class LaporanKeuanganViewSet(BaseViewSet):
    queryset = LaporanKeuangan.objects.select_related('emiten', 'ringkasan')
    filterset_class = f.LaporanKeuanganFilter
    search_fields = ['emiten__emiten', 'emiten__nama']
    ordering_fields = ['tahun', 'periode', 'tanggal_rilis']

    def get_queryset(self):
        qs = super().get_queryset()
        if self.action == 'retrieve':
            qs = qs.select_related(
                'laporan_laba_rugi', 'neraca', 'laporan_arus_kas',
                'laporan_perbankan', 'laporan_asuransi', 'laporan_pembiayaan',
            ).prefetch_related('breakdown')
        return qs

    def get_serializer_class(self):
        return LaporanKeuanganDetailSerializer if self.action == 'retrieve' else LaporanKeuanganSerializer

    @action(detail=True, methods=['post'], url_path='sinkron-ringkasan')
    def sinkron_ringkasan(self, request, pk=None):
        """Bangun ulang ringkasan generik dari laporan spesifik (menimpa isian manual)."""
        laporan = self.get_object()
        hasil = RingkasanKeuangan.sinkronkan(laporan, paksa=True)
        if hasil is None:
            return Response(
                {'detail': "Belum ada laporan spesifik yang bisa dinormalisasi untuk periode ini."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        return Response(RingkasanKeuanganSerializer(hasil, context=self.get_serializer_context()).data)


class LaporanLabaRugiViewSet(BaseViewSet):
    queryset = LaporanLabaRugi.objects.select_related('laporan_keuangan__emiten')
    serializer_class = LaporanLabaRugiSerializer
    filterset_class = f.LaporanLabaRugiFilter


class NeracaViewSet(BaseViewSet):
    queryset = Neraca.objects.select_related('laporan_keuangan__emiten')
    serializer_class = NeracaSerializer
    filterset_class = f.NeracaFilter


class LaporanArusKasViewSet(BaseViewSet):
    queryset = LaporanArusKas.objects.select_related('laporan_keuangan__emiten')
    serializer_class = LaporanArusKasSerializer
    filterset_class = f.LaporanArusKasFilter


class LaporanKeuanganBreakdownViewSet(BaseViewSet):
    queryset = LaporanKeuanganBreakdown.objects.select_related('laporan_keuangan__emiten')
    serializer_class = LaporanKeuanganBreakdownSerializer
    filterset_class = f.LaporanKeuanganBreakdownFilter
    search_fields = ['nama_item']


# ==========================================
# 4. KORPORASI & DIVIDEN
# ==========================================

class BoardMemberViewSet(BaseViewSet):
    queryset = BoardMember.objects.select_related('emiten')
    serializer_class = BoardMemberSerializer
    filterset_class = f.BoardMemberFilter
    search_fields = ['nama', 'latar_belakang_dan_pengalaman']


class ShareholderViewSet(BaseViewSet):
    queryset = Shareholder.objects.select_related('emiten')
    serializer_class = ShareholderSerializer
    filterset_class = f.ShareholderFilter
    search_fields = ['nama']


class AnakPerusahaanViewSet(BaseViewSet):
    queryset = AnakPerusahaan.objects.select_related('emiten')
    serializer_class = AnakPerusahaanSerializer
    filterset_class = f.AnakPerusahaanFilter
    search_fields = ['nama', 'bidang_usaha', 'lokasi']


class RiwayatDividenViewSet(BaseViewSet):
    queryset = RiwayatDividen.objects.select_related('emiten')
    serializer_class = RiwayatDividenSerializer
    filterset_class = f.RiwayatDividenFilter
    ordering_fields = ['tahun_fiskal', 'tanggal_cum_date', 'dividen_per_saham']


# ==========================================
# 5. ANALISIS KUALITATIF, PROYEKSI, VALUASI
# ==========================================

class AnalisisKualitatifViewSet(BaseViewSet):
    queryset = AnalisisKualitatif.objects.select_related('emiten').prefetch_related('lampiran')
    serializer_class = AnalisisKualitatifSerializer
    filterset_class = f.AnalisisKualitatifFilter
    search_fields = ['tesis_investasi', 'sumber_moat', 'katalis']


class LampiranAnalisisKualitatifViewSet(BaseViewSet):
    queryset = LampiranAnalisisKualitatif.objects.all()
    serializer_class = LampiranAnalisisKualitatifSerializer
    filterset_fields = ['analisis_kualitatif']


class ProyeksiLabaRugiViewSet(BaseViewSet):
    queryset = ProyeksiLabaRugi.objects.select_related(
        'laporan_historis__emiten', 'laporan_historis__ringkasan',
    )
    serializer_class = ProyeksiLabaRugiSerializer
    filterset_class = f.ProyeksiLabaRugiFilter
    ordering_fields = ['tahun_proyeksi']


class ValuasiViewSet(BaseViewSet):
    queryset = Valuasi.objects.select_related('emiten')
    serializer_class = ValuasiSerializer
    filterset_class = f.ValuasiFilter
    search_fields = ['nama_skenario', 'catatan']
    ordering_fields = ['tanggal_valuasi', 'margin_of_safety']


# ==========================================
# 6. TEKNIKAL & BANDARMOLOGI
# ==========================================

class AnalisisTeknikalViewSet(BaseViewSet):
    queryset = AnalisisTeknikal.objects.select_related('emiten')
    serializer_class = AnalisisTeknikalSerializer
    filterset_class = f.AnalisisTeknikalFilter
    ordering_fields = ['tanggal_analisis', 'risk_reward_ratio']


class AnalisisBandarmologiViewSet(BaseViewSet):
    queryset = AnalisisBandarmologi.objects.select_related('emiten')
    serializer_class = AnalisisBandarmologiSerializer
    filterset_class = f.AnalisisBandarmologiFilter
    ordering_fields = ['tanggal_analisis']


# ==========================================
# 7. MAKRO & SEKTOR
# ==========================================

class PeristiwaMakroViewSet(BaseViewSet):
    queryset = PeristiwaMakro.objects.prefetch_related('sektor_diuntungkan', 'sektor_dirugikan', 'emiten_terkait')
    serializer_class = PeristiwaMakroSerializer
    filterset_class = f.PeristiwaMakroFilter
    search_fields = ['judul_peristiwa', 'narasi_utama']
    ordering_fields = ['tanggal_peristiwa', 'created_at']


class AnalisisSektorViewSet(BaseViewSet):
    queryset = AnalisisSektor.objects.prefetch_related('klasifikasi_idx', 'top_picks', 'peristiwa_makro', 'lampiran')
    serializer_class = AnalisisSektorSerializer
    filterset_class = f.AnalisisSektorFilter
    search_fields = ['nama_sektor', 'kesimpulan']
    ordering_fields = ['tanggal_analisis', 'nama_sektor']


class LampiranAnalisisSektorViewSet(BaseViewSet):
    queryset = LampiranAnalisisSektor.objects.all()
    serializer_class = LampiranAnalisisSektorSerializer
    filterset_fields = ['analisis_sektor']


# ==========================================
# 8. ASET, METRIK, KEJADIAN
# ==========================================

class AsetOperasionalViewSet(BaseViewSet):
    queryset = AsetOperasional.objects.select_related('emiten', 'anak_perusahaan')
    filterset_class = f.AsetOperasionalFilter
    search_fields = ['nama', 'komoditas', 'lokasi']

    def get_queryset(self):
        qs = super().get_queryset()
        return qs.prefetch_related('metrik') if self.action == 'retrieve' else qs

    def get_serializer_class(self):
        return AsetOperasionalDetailSerializer if self.action == 'retrieve' else AsetOperasionalSerializer

    @action(detail=True, methods=['get', 'post'])
    def metrik(self, request, pk=None):
        """GET: riwayat metrik aset ini. POST: tambah metrik baru (aset diisi otomatis dari URL)."""
        aset = self.get_object()
        ctx = self.get_serializer_context()
        if request.method == 'GET':
            qs = aset.metrik.select_related('aset')
            return Response(MetrikAsetSerializer(qs, many=True, context=ctx).data)
        data = request.data.dict() if hasattr(request.data, 'dict') else dict(request.data)
        data['aset'] = aset.pk
        s = MetrikAsetSerializer(data=data, context=ctx)
        s.is_valid(raise_exception=True)
        s.save()
        return Response(s.data, status=status.HTTP_201_CREATED)


class MetrikAsetViewSet(BaseViewSet):
    queryset = MetrikAset.objects.select_related('aset__emiten')
    serializer_class = MetrikAsetSerializer
    filterset_class = f.MetrikAsetFilter
    ordering_fields = ['tanggal_data', 'nilai']


class KejadianPerusahaanViewSet(BaseViewSet):
    queryset = (
        KejadianPerusahaan.objects.select_related('emiten', 'aset').prefetch_related('laporan_terdampak')
    )
    filterset_class = f.KejadianPerusahaanFilter
    search_fields = ['judul', 'ringkasan', 'dampak_operasional', 'dampak_finansial']
    ordering_fields = ['tanggal_mulai', 'tanggal_selesai_estimasi', 'tingkat_dampak']

    def get_queryset(self):
        qs = super().get_queryset()
        return qs.prefetch_related('pembaruan') if self.action == 'retrieve' else qs

    def get_serializer_class(self):
        return KejadianPerusahaanDetailSerializer if self.action == 'retrieve' else KejadianPerusahaanSerializer

    @action(detail=True, methods=['get', 'post'])
    def pembaruan(self, request, pk=None):
        """GET: riwayat pembaruan. POST: catat perkembangan baru (estimasi/status induk tersinkron otomatis)."""
        kejadian = self.get_object()
        ctx = self.get_serializer_context()
        if request.method == 'GET':
            return Response(PembaruanKejadianSerializer(kejadian.pembaruan.all(), many=True, context=ctx).data)
        data = request.data.dict() if hasattr(request.data, 'dict') else dict(request.data)
        data['kejadian'] = kejadian.pk
        s = PembaruanKejadianSerializer(data=data, context=ctx)
        s.is_valid(raise_exception=True)
        s.save()
        return Response(s.data, status=status.HTTP_201_CREATED)


class PembaruanKejadianViewSet(BaseViewSet):
    """Catatan: menghapus/mengubah pembaruan lama TIDAK mengembalikan estimasi/status pada kejadian induk;
    sinkronisasi hanya terjadi saat pembaruan terbaru disimpan."""
    queryset = PembaruanKejadian.objects.select_related('kejadian__emiten')
    serializer_class = PembaruanKejadianSerializer
    filterset_class = f.PembaruanKejadianFilter


# ==========================================
# 9. LAYER GENERIK & SPESIFIK (LINTAS SEKTOR)
# ==========================================

class RingkasanKeuanganViewSet(BaseViewSet):
    """Angka inti yang sama untuk semua sektor. Dibuat otomatis saat laporan spesifik disimpan;
    mengedit lewat API menandainya MANUAL. Untuk emiten bertipe RINGKASAN (mis. sekuritas) diisi di sini."""
    queryset = RingkasanKeuangan.objects.select_related('laporan_keuangan__emiten')
    serializer_class = RingkasanKeuanganSerializer
    filterset_class = f.RingkasanKeuanganFilter
    ordering_fields = ['laporan_keuangan__tahun', 'laporan_keuangan__periode']


class LaporanPerbankanViewSet(BaseViewSet):
    queryset = LaporanPerbankan.objects.select_related('laporan_keuangan__emiten')
    serializer_class = LaporanPerbankanSerializer
    filterset_class = f.LaporanPerbankanFilter


class LaporanAsuransiViewSet(BaseViewSet):
    queryset = LaporanAsuransi.objects.select_related('laporan_keuangan__emiten')
    serializer_class = LaporanAsuransiSerializer
    filterset_class = f.LaporanAsuransiFilter


class LaporanPembiayaanViewSet(BaseViewSet):
    queryset = LaporanPembiayaan.objects.select_related('laporan_keuangan__emiten')
    serializer_class = LaporanPembiayaanSerializer
    filterset_class = f.LaporanPembiayaanFilter


class DefinisiKPIViewSet(BaseViewSet):
    queryset = DefinisiKPI.objects.all()
    serializer_class = DefinisiKPISerializer
    filterset_class = f.DefinisiKPIFilter
    search_fields = ['kode', 'nama', 'deskripsi']

    @action(detail=False, methods=['post'], url_path='muat-awal')
    def muat_awal(self, request):
        """Isi/perbarui katalog KPI bawaan (68 KPI untuk 15 kelompok usaha). Khusus staf; aman diulang."""
        if not (request.user and request.user.is_staff):
            return Response({'detail': "Hanya staf yang boleh memuat data awal."}, status=status.HTTP_403_FORBIDDEN)
        from .management.kpi_seed import muat_kpi_awal
        dibuat, diperbarui = muat_kpi_awal()
        return Response({'dibuat': dibuat, 'diperbarui': diperbarui})


class NilaiKPIViewSet(BaseViewSet):
    queryset = NilaiKPI.objects.select_related('emiten', 'kpi', 'aset')
    serializer_class = NilaiKPISerializer
    filterset_class = f.NilaiKPIFilter
    ordering_fields = ['tanggal_data', 'nilai']


# ==========================================
# 11. INDIKATOR MAKRO (mingguan, dibaca dari database)
# ==========================================

class IndikatorMakroViewSet(BaseViewSet):
    queryset = IndikatorMakro.objects.all()
    serializer_class = IndikatorMakroSerializer
    filterset_class = f.IndikatorMakroFilter
    search_fields = ['kode', 'nama', 'deskripsi']

    @action(detail=False, methods=['post'], url_path='muat-awal')
    def muat_awal(self, request):
        """Tambahkan katalog indikator bawaan (yield, kurs, komoditas, indeks). Aman diulang. Khusus staf."""
        if not (request.user and request.user.is_staff):
            return Response({'detail': "Hanya staf yang boleh memuat data awal."}, status=status.HTTP_403_FORBIDDEN)
        from .management.makro_seed import muat_indikator_makro
        dibuat, ada = muat_indikator_makro()
        return Response({'dibuat': dibuat, 'sudah_ada': ada})


class NilaiMakroViewSet(BaseViewSet):
    queryset = NilaiMakro.objects.select_related('indikator')
    serializer_class = NilaiMakroSerializer
    filterset_class = f.NilaiMakroFilter
    ordering_fields = ['minggu_mulai', 'tanggal_data', 'nilai']


class RingkasanMakroView(APIView):
    """GET /makro-ringkasan/ : nilai terkini tiap indikator + perubahan + mini-grafik, dalam satu panggilan.

    Parameter: kategori=KURS (opsional), seri=26 (jumlah minggu untuk mini-grafik, 0-520), nonaktif=true (sertakan nonaktif).
    Hanya membaca database; tidak memanggil API luar."""

    def get(self, request):
        p = request.query_params
        kategori = p.get('kategori', '').strip().upper() or None
        if kategori and kategori not in {k for k, _ in IndikatorMakro.KATEGORI_CHOICES}:
            return Response({'detail': "kategori tidak dikenal."}, status=status.HTTP_400_BAD_REQUEST)
        try:
            jumlah_seri = max(0, min(int(p.get('seri', 26)), 520))
        except ValueError:
            return Response({'detail': "seri harus angka."}, status=status.HTTP_400_BAD_REQUEST)
        return Response(ringkas_makro(
            kategori=kategori, jumlah_seri=jumlah_seri, sertakan_nonaktif=p.get('nonaktif') == 'true',
        ))


class RadarView(APIView):
    """GET /radar/ : gerak harga (naik/turun, sektor), laporan terbaru, HSC, dan kesehatan data."""

    def get(self, request):
        from .management.radar import bangun_radar
        return Response(bangun_radar())


class BandingView(APIView):
    """GET /banding/ : bandingkan beberapa emiten dengan angka generik, rasio spesifik, KPI, dan valuasi pasar.

    Parameter:
      emiten=BBCA,BMRI,BBRI   atau   kelompok_usaha=PERBANKAN   atau   sektor/subsektor/industri=...
                               (minimal salah satu; maks. 50 emiten)
      sektor=Financials        (klasifikasi IDX-IC; boleh berdiri sendiri atau menyaring kelompok_usaha)
      subsektor=Banks          (idem)  |  industri=Banks  (idem)
      tahun=2026&periode=Q2    (disarankan agar seluruh emiten dibandingkan pada periode yang sama)
      urut=roe_tahunan_persen  (metrik umum/spesifik/pasar, atau kpi:KODE) & arah=asc|desc
      kpi=SSSG,CASH_COST       (opsional, batasi KPI yang ditampilkan)
    """

    def get(self, request):
        p = request.query_params
        qs = ProfilPerusahaan.objects.filter(is_aktif=True)
        kode = [k.strip().upper() for k in p.get('emiten', '').split(',') if k.strip()]
        if kode:
            qs = qs.filter(emiten__in=kode)
        elif p.get('kelompok_usaha'):
            qs = qs.filter(kelompok_usaha=p['kelompok_usaha'].strip().upper())
        elif not any(p.get(k) for k in ('sektor', 'subsektor', 'industri')):
            return Response(
                {'detail': "Isi ?emiten=KODE1,KODE2, ?kelompok_usaha=PERBANKAN, atau ?sektor=/?subsektor=/?industri=."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        for param, lookup in (('sektor', 'sektor'), ('subsektor', 'subsektor'), ('industri', 'industri')):
            if p.get(param):
                qs = qs.filter(**{f'klasifikasi__{lookup}__iexact': p[param].strip()})

        tahun = None
        if p.get('tahun'):
            try:
                tahun = int(p['tahun'])
            except ValueError:
                return Response({'detail': "tahun harus angka."}, status=status.HTTP_400_BAD_REQUEST)
        periode = p.get('periode', '').strip().upper() or None
        if periode and periode not in ('Q1', 'Q2', 'Q3', 'Q4'):
            return Response({'detail': "periode harus Q1, Q2, Q3, atau Q4."}, status=status.HTTP_400_BAD_REQUEST)
        kpi_kode = [k.strip().upper() for k in p.get('kpi', '').split(',') if k.strip()] or None

        return Response(bangun_banding(
            qs.order_by('emiten'), tahun=tahun, periode=periode,
            urut=p.get('urut') or None, arah=p.get('arah'), kpi_kode=kpi_kode,
        ))


class ScreenerView(APIView):
    """GET /screener/ : saring emiten dengan 9 kriteria "hijau" Cheat Sheet + rata-rata Margin of Safety.

    Parameter (semua opsional):
      kelompok_usaha, sektor, subsektor, industri, emiten=BBCA,BMRI, q=teks (kode/nama)
      min_lulus=7            minimal jumlah kriteria yang lulus
      wajib=per,roe          kriteria yang HARUS lulus (kode: pertumbuhan_laba, kas_tumbuh, ekuitas_tumbuh,
                             npm, per, pbv, pcf, der, roe)
      mos_min=30             minimal rata-rata MOS (%) dari metode yang cocok
      cagr_laba_min=10       minimal CAGR laba (%) ; cagr_tahun=3|5 (default 3)
      urut=jumlah_lulus|mos_rata_persen|per|pbv|pcf|roe_persen|npm_persen|der|harga|emiten|laba_yoy_persen|
           pendapatan_yoy_persen|cagr_laba_3_persen|cagr_laba_5_persen|cagr_pendapatan_3_persen|cagr_pendapatan_5_persen
           & arah=asc|desc
      limit=200 (maks 1000)
    """

    def get(self, request):
        p = request.query_params
        qs = ProfilPerusahaan.objects.filter(is_aktif=True)
        kode = [k.strip().upper() for k in p.get('emiten', '').split(',') if k.strip()]
        if kode:
            qs = qs.filter(emiten__in=kode)
        if p.get('kelompok_usaha'):
            qs = qs.filter(kelompok_usaha=p['kelompok_usaha'].strip().upper())
        for param in ('sektor', 'subsektor', 'industri'):
            if p.get(param):
                qs = qs.filter(**{f'klasifikasi__{param}__iexact': p[param].strip()})
        if p.get('q'):
            qs = qs.filter(Q(emiten__icontains=p['q'].strip()) | Q(nama__icontains=p['q'].strip()))
        try:
            return Response(bangun_screener(qs.order_by('emiten'), p))
        except ValueError:
            return Response({'detail': "min_lulus, mos_min, cagr_laba_min, dan limit harus angka."}, status=status.HTTP_400_BAD_REQUEST)


class NilaiWajarView(APIView):
    """GET /nilai-wajar/<KODE>/ : lima metode nilai wajar + MOS + skrining 9 kriteria untuk satu emiten.

    Asumsi dapat diubah lewat query: inflasi (%), batas_growth (%), rf (pecahan, 0.086), mrp, beta,
    pertumbuhan_dividen (pecahan), graham_g, yield_aaa (pecahan), mos_target (%).
    """
    ASUMSI = ('inflasi', 'batas_growth', 'batas_roe', 'rf', 'mrp', 'beta', 'pertumbuhan_dividen',
              'graham_konstanta', 'graham_g', 'yield_aaa', 'mos_target')

    def get(self, request, kode):
        try:
            emiten = ProfilPerusahaan.objects.get(emiten=kode.strip().upper())
        except ProfilPerusahaan.DoesNotExist:
            return Response({'detail': f"Emiten {kode} tidak ditemukan."}, status=status.HTTP_404_NOT_FOUND)
        param = {}
        for k in self.ASUMSI:
            if request.query_params.get(k) not in (None, ''):
                try:
                    param[k] = float(request.query_params[k].replace(',', '.'))
                except ValueError:
                    return Response({'detail': f"{k} harus angka."}, status=status.HTTP_400_BAD_REQUEST)
        return Response(bangun_nilai_wajar(emiten, param))


# ==========================================
# 10. DASHBOARD MONITORING
# ==========================================

class DashboardView(APIView):
    """GET /dashboard/ : satu panggilan untuk halaman monitoring makro, sektor, dan saham potensial."""

    def get(self, request):
        ctx = {'request': request}

        urut_dampak = Case(
            When(tingkat_dampak='HIGH', then=0),
            When(tingkat_dampak='MEDIUM', then=1),
            default=2,
            output_field=IntegerField(),
        )
        makro = (
            PeristiwaMakro.objects.filter(status='AKTIF')
            .prefetch_related('sektor_diuntungkan', 'sektor_dirugikan', 'emiten_terkait')
            .annotate(_urut=urut_dampak)
            .order_by('_urut', '-tanggal_peristiwa')[:5]
        )

        # Analisis terbaru per sektor/tema (satu entri per nama_sektor).
        sektor, terlihat = [], set()
        for s in AnalisisSektor.objects.prefetch_related(
            'klasifikasi_idx', 'top_picks', 'peristiwa_makro', 'lampiran',
        ).order_by('-tanggal_analisis', '-id'):
            if s.nama_sektor in terlihat:
                continue
            terlihat.add(s.nama_sektor)
            sektor.append(s)
            if len(sektor) >= 10:
                break

        siap_beli = watchlist_queryset().filter(status='SIAP_BELI')[:10]
        # Kunci = label status (mis. "Dipantau, Menunggu Harga"), urut sesuai pilihan di model.
        jumlah_status = dict(WatchlistSaham.objects.values_list('status').annotate(n=Count('id')))
        status_watchlist = {
            label: jumlah_status[kode]
            for kode, label in WatchlistSaham._meta.get_field('status').choices if kode in jumlah_status
        }

        # Valuasi aktif dengan margin of safety tertinggi (satu entri per emiten).
        peluang, emiten_terlihat = [], set()
        for v in (
            Valuasi.objects.select_related('emiten')
            .filter(is_aktif=True, margin_of_safety__isnull=False)
            .order_by('-margin_of_safety')
        ):
            if v.emiten_id in emiten_terlihat:
                continue
            emiten_terlihat.add(v.emiten_id)
            peluang.append(v)
            if len(peluang) >= 10:
                break

        terlambat = (
            KejadianPerusahaan.objects.select_related('emiten', 'aset').prefetch_related('laporan_terdampak')
            .filter(f.q_terlambat())
            .order_by('tanggal_selesai_estimasi')[:10]
        )
        teknikal_aktif = (
            AnalisisTeknikal.objects.select_related('emiten')
            .filter(status__in=['RENCANA', 'ENTRY'])
            .order_by('-tanggal_analisis')[:10]
        )

        return Response({
            'tanggal': timezone.localdate(),
            'makro_aktif': PeristiwaMakroSerializer(makro, many=True, context=ctx).data,
            'sektor_terbaru': AnalisisSektorSerializer(sektor, many=True, context=ctx).data,
            'watchlist_siap_beli': WatchlistSahamSerializer(siap_beli, many=True, context=ctx).data,
            'watchlist_per_status': status_watchlist,
            'valuasi_peluang': ValuasiSerializer(peluang, many=True, context=ctx).data,
            'kejadian_estimasi_meleset': KejadianPerusahaanSerializer(terlambat, many=True, context=ctx).data,
            'teknikal_aktif': AnalisisTeknikalSerializer(teknikal_aktif, many=True, context=ctx).data,
        })


# ---------- Laporan sektoral non-keuangan (dibangkitkan dari sektoral_katalog) ----------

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

from .serializers import (
    LaporanPertambanganSerializer,
    LaporanPerkebunanSerializer,
    LaporanPropertiSerializer,
    LaporanRetailSerializer,
    LaporanManufakturSerializer,
    LaporanEnergiInfraSerializer,
    LaporanTelkoTeknologiSerializer,
    LaporanKesehatanSerializer,
    LaporanLogistikSerializer,
    LaporanJasaSerializer,
    LaporanSekuritasSerializer,
)


class LaporanPertambanganViewSet(BaseViewSet):
    queryset = LaporanPertambangan.objects.select_related('laporan_keuangan__emiten')
    serializer_class = LaporanPertambanganSerializer
    filterset_class = f.LaporanPertambanganFilter


class LaporanPerkebunanViewSet(BaseViewSet):
    queryset = LaporanPerkebunan.objects.select_related('laporan_keuangan__emiten')
    serializer_class = LaporanPerkebunanSerializer
    filterset_class = f.LaporanPerkebunanFilter


class LaporanPropertiViewSet(BaseViewSet):
    queryset = LaporanProperti.objects.select_related('laporan_keuangan__emiten')
    serializer_class = LaporanPropertiSerializer
    filterset_class = f.LaporanPropertiFilter


class LaporanRetailViewSet(BaseViewSet):
    queryset = LaporanRetail.objects.select_related('laporan_keuangan__emiten')
    serializer_class = LaporanRetailSerializer
    filterset_class = f.LaporanRetailFilter


class LaporanManufakturViewSet(BaseViewSet):
    queryset = LaporanManufaktur.objects.select_related('laporan_keuangan__emiten')
    serializer_class = LaporanManufakturSerializer
    filterset_class = f.LaporanManufakturFilter


class LaporanEnergiInfraViewSet(BaseViewSet):
    queryset = LaporanEnergiInfra.objects.select_related('laporan_keuangan__emiten')
    serializer_class = LaporanEnergiInfraSerializer
    filterset_class = f.LaporanEnergiInfraFilter


class LaporanTelkoTeknologiViewSet(BaseViewSet):
    queryset = LaporanTelkoTeknologi.objects.select_related('laporan_keuangan__emiten')
    serializer_class = LaporanTelkoTeknologiSerializer
    filterset_class = f.LaporanTelkoTeknologiFilter


class LaporanKesehatanViewSet(BaseViewSet):
    queryset = LaporanKesehatan.objects.select_related('laporan_keuangan__emiten')
    serializer_class = LaporanKesehatanSerializer
    filterset_class = f.LaporanKesehatanFilter


class LaporanLogistikViewSet(BaseViewSet):
    queryset = LaporanLogistik.objects.select_related('laporan_keuangan__emiten')
    serializer_class = LaporanLogistikSerializer
    filterset_class = f.LaporanLogistikFilter


class LaporanJasaViewSet(BaseViewSet):
    queryset = LaporanJasa.objects.select_related('laporan_keuangan__emiten')
    serializer_class = LaporanJasaSerializer
    filterset_class = f.LaporanJasaFilter


class LaporanSekuritasViewSet(BaseViewSet):
    queryset = LaporanSekuritas.objects.select_related('laporan_keuangan__emiten')
    serializer_class = LaporanSekuritasSerializer
    filterset_class = f.LaporanSekuritasFilter


# ==========================================
# 13. KONSENTRASI KEPEMILIKAN (HSC)
# ==========================================
from .models import KonsentrasiKepemilikan  # noqa: E402
from .serializers import KonsentrasiKepemilikanSerializer  # noqa: E402
from .serializers import KepemilikanLimaPersenSerializer, RingkasanPerdaganganSerializer  # noqa: E402
from .models import KepemilikanLimaPersen, RingkasanPerdagangan  # noqa: E402


def _hsc_aktif(e):
    """HSC emiten pada pengumuman terbaru (None bila emiten tidak ada di daftar terbaru)."""
    from django.db.models import Max
    terbaru = KonsentrasiKepemilikan.objects.aggregate(m=Max('tanggal_data'))['m']
    if not terbaru:
        return None
    k = e.konsentrasi_kepemilikan.filter(tanggal_data=terbaru).first()
    return KonsentrasiKepemilikanSerializer(k).data if k else None


class KonsentrasiKepemilikanViewSet(BaseViewSet):
    """Daftar HSC. ?terbaru=true = hanya pengumuman terbaru. POST /hsc/impor/ (multipart: file=pdf, kering=1) = impor pdf."""
    queryset = KonsentrasiKepemilikan.objects.select_related('emiten')
    serializer_class = KonsentrasiKepemilikanSerializer
    filterset_class = f.KonsentrasiKepemilikanFilter
    search_fields = ['emiten__emiten', 'emiten__nama']
    ordering_fields = ['konsentrasi_top10', 'tanggal_data', 'emiten__emiten']

    @action(detail=False, methods=['post'], url_path='impor')
    def impor(self, request):
        from .management import idx_hsc
        from .management.hsc_impor import impor_hsc_dari_upload
        berkas = request.FILES.get('file')
        if berkas is None:
            return Response({'detail': "Pilih file pdf pengumuman HSC (field 'file')."}, status=status.HTTP_400_BAD_REQUEST)
        if not berkas.name.lower().endswith('.pdf'):
            return Response({'detail': "File harus berformat pdf."}, status=status.HTTP_400_BAD_REQUEST)
        kering = str(request.data.get('kering', '')).lower() in ('1', 'true', 'ya', 'on')
        try:
            return Response(impor_hsc_dari_upload(berkas, kering))
        except idx_hsc.GagalBacaPdf as e:
            return Response({'detail': str(e)}, status=status.HTTP_503_SERVICE_UNAVAILABLE)



class RingkasanPerdaganganViewSet(BaseViewSet):
    """Ringkasan saham harian IDX. ?terbaru=true = tanggal terbaru saja; ?emiten_kode=BBCA = riwayat satu emiten."""
    queryset = RingkasanPerdagangan.objects.select_related('emiten')
    serializer_class = RingkasanPerdaganganSerializer
    filterset_class = f.RingkasanPerdaganganFilter
    search_fields = ['emiten__emiten', 'emiten__nama']
    ordering_fields = ['tanggal', 'emiten__emiten', 'harga_penutupan', 'volume', 'nilai', 'frekuensi', 'foreign_buy', 'foreign_sell']


class KepemilikanLimaPersenViewSet(BaseViewSet):
    """Kepemilikan >5% (SID). Hanya perubahan yang tersimpan; ?posisi_terkini=true = posisi terkini tiap investor."""
    queryset = KepemilikanLimaPersen.objects.select_related('emiten')
    serializer_class = KepemilikanLimaPersenSerializer
    filterset_class = f.KepemilikanLimaPersenFilter
    search_fields = ['emiten__emiten', 'nama']
    ordering_fields = ['tanggal_data', 'persentase', 'jumlah_saham', 'emiten__emiten']


# ---------- Dokumen PDF ----------
from .models import CatatanLaporan, DokumenPdf, HalamanDokumen  # noqa: E402
from .serializers import (  # noqa: E402
    CatatanLaporanRingkasSerializer, CatatanLaporanSerializer, DokumenPdfSerializer,
    HalamanDokumenRingkasSerializer, HalamanDokumenSerializer)


class _BacaHapusViewSet(BaseViewSet):
    """Data hasil impor: dibaca dan dihapus saja (diisi lewat perintah impor, bukan diketik)."""
    http_method_names = ['get', 'head', 'options', 'delete']


class DokumenPdfViewSet(_BacaHapusViewSet):
    """PDF yang sudah diimpor. ?emiten_kode=BULL&jenis=annual_report|laporan_keuangan|surat"""
    queryset = DokumenPdf.objects.select_related('emiten')
    serializer_class = DokumenPdfSerializer
    filterset_class = f.DokumenPdfFilter
    search_fields = ['emiten__emiten', 'judul', 'nama_berkas']
    ordering_fields = ['tahun', 'tanggal_periode', 'emiten__emiten', 'jenis']
    http_method_names = ['get', 'head', 'options', 'delete', 'post']   # post hanya untuk aksi 'ocr'

    def create(self, request, *a, **k):
        return Response({'detail': 'Dokumen diisi lewat perintah impor, bukan lewat form.'}, status=status.HTTP_405_METHOD_NOT_ALLOWED)

    @action(detail=True, methods=['post'])
    def ocr(self, request, pk=None):
        """Baca ulang dokumen ini dengan OCR di latar belakang. Body: {"semua": true} untuk OCR semua halaman."""
        from .management import ocr_job
        dok = self.get_object()
        try:
            job = ocr_job.mulai(dok.pk, bool(request.data.get('semua')))
        except ocr_job.Sibuk as e:
            return Response({'detail': str(e)}, status=status.HTTP_409_CONFLICT)
        return Response(job, status=status.HTTP_202_ACCEPTED)

    @action(detail=True, methods=['get'], url_path='status-ocr')
    def status_ocr(self, request, pk=None):
        from .management import ocr_job
        job = ocr_job.status()
        return Response(job if job and job['dokumen'] == int(pk) else {'status': 'kosong', 'log': ''})


class CatatanLaporanViewSet(_BacaHapusViewSet):
    """Catatan atas laporan keuangan dari PDF. Daftar ringan; teks lengkap & baris angka pada detail.
    ?emiten_kode=&tahun=&periode=Q3&kategori=utang_bank&penting=true&search=kata"""
    queryset = CatatanLaporan.objects.select_related('emiten', 'dokumen')
    filterset_class = f.CatatanLaporanFilter
    search_fields = ['judul_id', 'judul_en', 'teks']
    ordering_fields = ['nomor', 'halaman_awal', 'emiten__emiten']

    def get_serializer_class(self):
        return CatatanLaporanSerializer if self.action == 'retrieve' else CatatanLaporanRingkasSerializer


class HalamanDokumenViewSet(_BacaHapusViewSet):
    """Halaman PDF (laporan tahunan dsb). ?dokumen=<id>&bab=tata_kelola&search=kata"""
    queryset = HalamanDokumen.objects.select_related('dokumen')
    filterset_class = f.HalamanDokumenFilter
    search_fields = ['teks']
    ordering_fields = ['nomor']

    def get_serializer_class(self):
        return HalamanDokumenSerializer if self.action == 'retrieve' else HalamanDokumenRingkasSerializer


# ---------------------------------------------------------------- aset non-saham
from .models import AsetLain  # noqa: E402
from .serializers import AsetLainSerializer  # noqa: E402


class AsetLainViewSet(BaseViewSet):
    """Kas, valuta asing, deposito, obligasi, reksa dana, emas, dll. Digabung dengan posisi saham untuk alokasi aset."""
    queryset = AsetLain.objects.all()
    serializer_class = AsetLainSerializer
    filterset_fields = ['jenis', 'mata_uang']
    search_fields = ['nama', 'institusi', 'catatan']
    ordering_fields = ['jenis', 'nama', 'tanggal_jatuh_tempo', 'jumlah']


# ---------------------------------------------------------------- dokumen riset manual
import hashlib  # noqa: E402
import mimetypes  # noqa: E402
import threading  # noqa: E402

from django.db import close_old_connections  # noqa: E402
from django.http import FileResponse  # noqa: E402

from .models import DokumenRiset  # noqa: E402
from .serializers import DokumenRisetDetailSerializer, DokumenRisetSerializer  # noqa: E402

TAMPIL_DI_BROWSER = ('.pdf', '.png', '.jpg', '.jpeg', '.webp', '.txt', '.md', '.csv')


def _baca_teks_dokumen(pk):
    """Baca teks berkas (OCR bila perlu) lalu simpan ke dokumen. Dijalankan di thread latar agar unggahan tidak menunggu OCR."""
    from .management.teks_dokumen import ekstrak_teks
    close_old_connections()
    try:
        dok = DokumenRiset.objects.filter(pk=pk).first()
        if not dok or not dok.berkas:
            return
        try:
            teks, ket = ekstrak_teks(dok.berkas.path)
        except Exception as e:  # jaga-jaga; ekstrak_teks sendiri tidak melempar
            teks, ket = '', f'gagal: {e}'[:300]
        status_baru = 'selesai' if teks.strip() else ('gagal' if ket.startswith('teks gagal') else 'kosong')
        DokumenRiset.objects.filter(pk=pk).update(teks=teks, status_teks=status_baru, keterangan_teks=ket[:300])
    finally:
        close_old_connections()


def mulai_baca_teks(pk, latar=True):
    if latar:
        threading.Thread(target=_baca_teks_dokumen, args=(pk,), daemon=True, name=f'teks-dokumen-{pk}').start()
    else:
        _baca_teks_dokumen(pk)


class DokumenRisetViewSet(BaseViewSet):
    """Dokumen riset yang diunggah manual. Unggah lewat multipart (field 'berkas') beserta judul, cakupan, emiten/sektor, catatan.
    ?emiten_kode=BBCA | ?cakupan=sektor&sektor=Energi | ?cakupan=makro | ?search=kata (judul, catatan, isi berkas)
    /dokumen-riset/<id>/berkas/ = buka/unduh berkas asli; POST /dokumen-riset/<id>/baca-ulang/ = baca ulang teksnya."""
    queryset = DokumenRiset.objects.select_related('emiten').defer('teks')
    filterset_class = f.DokumenRisetFilter
    search_fields = ['judul', 'catatan', 'sumber', 'tag', 'nama_berkas', 'emiten__emiten', 'sektor', 'teks']
    ordering_fields = ['tanggal_dokumen', 'created_at', 'judul', 'kategori']
    baca_latar = True

    def get_queryset(self):
        qs = super().get_queryset()
        # teks diperlukan untuk detail dan untuk cuplikan hasil pencarian
        if self.action != 'list' or self.request.query_params.get('search'):
            qs = qs.defer(None)
        return qs

    def get_serializer_class(self):
        return DokumenRisetDetailSerializer if self.action == 'retrieve' else DokumenRisetSerializer

    def get_serializer_context(self):
        ctx = super().get_serializer_context()
        ctx['cari'] = self.request.query_params.get('search', '')
        return ctx

    @staticmethod
    def _info_berkas(berkas):
        h = hashlib.sha256()
        for potong in berkas.chunks():
            h.update(potong)
        berkas.seek(0)
        return {'nama_berkas': berkas.name[:255], 'ukuran': berkas.size, 'hash_berkas': h.hexdigest(), 'status_teks': 'menunggu', 'keterangan_teks': ''}

    def perform_create(self, serializer):
        berkas = serializer.validated_data.get('berkas')
        dok = serializer.save(**(self._info_berkas(berkas) if berkas else {}))
        if berkas:
            mulai_baca_teks(dok.pk, self.baca_latar)

    def perform_update(self, serializer):
        berkas = serializer.validated_data.get('berkas')
        lama = serializer.instance.berkas.name if serializer.instance.berkas else ''
        if berkas:
            dok = serializer.save(teks='', **self._info_berkas(berkas))
            if lama and lama != dok.berkas.name:
                dok.berkas.storage.delete(lama)
            mulai_baca_teks(dok.pk, self.baca_latar)
        else:
            serializer.save()

    def perform_destroy(self, instance):
        berkas = instance.berkas
        instance.delete()
        if berkas:
            berkas.storage.delete(berkas.name)

    @action(detail=True, methods=['get'])
    def berkas(self, request, pk=None):
        """Berkas asli. PDF/gambar/teks dibuka di browser; format lain diunduh. ?unduh=1 untuk selalu mengunduh."""
        dok = self.get_object()
        if not dok.berkas or not dok.berkas.storage.exists(dok.berkas.name):
            return Response({'detail': 'Berkas tidak ditemukan di folder dokumen riset.'}, status=status.HTTP_404_NOT_FOUND)
        nama = dok.nama_berkas or dok.berkas.name.rsplit('/', 1)[-1]
        unduh = request.query_params.get('unduh') or not nama.lower().endswith(TAMPIL_DI_BROWSER)
        jenis = mimetypes.guess_type(nama)[0] or 'application/octet-stream'
        if jenis.startswith('text/'):
            jenis += '; charset=utf-8'
        return FileResponse(dok.berkas.open('rb'), as_attachment=bool(unduh), filename=nama, content_type=jenis)

    @action(detail=True, methods=['post'], url_path='baca-ulang')
    def baca_ulang(self, request, pk=None):
        dok = self.get_object()
        if not dok.berkas:
            return Response({'detail': 'Dokumen ini tidak punya berkas.'}, status=status.HTTP_400_BAD_REQUEST)
        DokumenRiset.objects.filter(pk=dok.pk).update(status_teks='menunggu', keterangan_teks='')
        mulai_baca_teks(dok.pk, self.baca_latar)
        return Response({'status_teks': 'menunggu'}, status=status.HTTP_202_ACCEPTED)
