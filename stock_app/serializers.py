"""Serializer DRF untuk SELURUH model di models.py (26 model).

Pola yang dipakai:
- Setiap model punya serializer CRUD (fields='__all__') + field read-only tambahan
  (kode emiten, label pilihan `*_display`, dan nilai turunan dari @property model).
- Beberapa model punya versi *Detail* dengan data nested (read-only) untuk halaman detail.
- Validasi lintas-field / lintas-model ada di validate(); Model.clean() dijalankan lewat ModelCleanMixin.
- GeneratedField dideklarasikan eksplisit sebagai read-only (dukungan otomatis DRF tergantung versi).

Letakkan di app yang sama dengan models.py. File ini menggantikan serializers_baru.py.
"""
import copy
from decimal import Decimal

from django.core.exceptions import ValidationError as DjangoValidationError
from django.core.validators import RegexValidator
from django.db.models import Sum
from django.utils import timezone
from rest_framework import serializers
from rest_framework.validators import UniqueValidator

from .management import rencana_hitung as rh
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
    LaporanKeuangan,
    LaporanAsuransi,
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
    RencanaInvestasi,
    RingkasanKeuangan,
    RiwayatDividen,
    Shareholder,
    SkenarioHarga,
    Valuasi,
    WatchlistSaham,
)


# ==========================================
# 0. UTILITAS
# ==========================================

def display(field):
    """Label pilihan (choices) yang mudah dibaca: status='RISET' -> status_display='Sedang Diriset'."""
    return serializers.CharField(source=f'get_{field}_display', read_only=True)


def desimal(max_digits=24, places=2):
    """Field read-only untuk @property bertipe Decimal (None tetap None)."""
    return serializers.DecimalField(max_digits=max_digits, decimal_places=places, read_only=True)


def _nilai(serializer, attrs, nama):
    """Nilai dari attrs; bila tidak ada (PATCH) pakai nilai pada instance."""
    return attrs.get(nama, getattr(serializer.instance, nama, None))


class ModelCleanMixin:
    """Menjalankan Model.clean() saat validasi serializer (DRF tidak memanggilnya otomatis).
    Letakkan SEBELUM ModelSerializer pada daftar parent class."""

    def validate(self, attrs):
        attrs = super().validate(attrs)
        model = self.Meta.model
        m2m = {f.name for f in model._meta.many_to_many}
        data = {k: v for k, v in attrs.items() if k not in m2m}
        if self.instance is not None:
            obj = copy.copy(self.instance)
            for k, v in data.items():
                setattr(obj, k, v)
        else:
            obj = model(**data)
        try:
            obj.clean()
        except DjangoValidationError as exc:
            detail = exc.message_dict if hasattr(exc, 'error_dict') else exc.messages
            raise serializers.ValidationError(detail)
        return attrs


class EmitenBaseSerializer(serializers.ModelSerializer):
    """Base untuk model yang punya FK `emiten`: menambahkan kode emiten (read-only)."""
    emiten_kode = serializers.CharField(source='emiten.emiten', read_only=True)


# ==========================================
# 1. PROFIL & KLASIFIKASI
# ==========================================

class KlasifikasiIndustriSerializer(serializers.ModelSerializer):
    label = serializers.CharField(source='__str__', read_only=True)

    class Meta:
        model = KlasifikasiIndustri
        fields = '__all__'  # unique_together divalidasi otomatis oleh DRF


class KodeEmitenField(serializers.CharField):
    """Kode emiten dinormalisasi ke huruf besar SEBELUM validator berjalan,
    sehingga 'bbca' dan 'BBCA' dianggap sama saat cek keunikan."""

    def to_internal_value(self, data):
        return super().to_internal_value(data).strip().upper()


class ProfilPerusahaanSerializer(serializers.ModelSerializer):
    emiten = KodeEmitenField(
        max_length=4,
        validators=[
            RegexValidator(r'^[A-Z0-9]{4}$', "Kode emiten harus 4 karakter huruf/angka."),
            UniqueValidator(queryset=ProfilPerusahaan.objects.all(), message="Kode emiten sudah terdaftar."),
        ],
    )
    papan_pencatatan_display = display('papan_pencatatan')
    kelompok_usaha_display = display('kelompok_usaha')
    jenis_saham_display = display('jenis_saham')
    tipe_laporan = serializers.CharField(read_only=True)
    adalah_keuangan = serializers.BooleanField(read_only=True)
    klasifikasi_detail = KlasifikasiIndustriSerializer(source='klasifikasi', read_only=True)

    class Meta:
        model = ProfilPerusahaan
        fields = '__all__'
        read_only_fields = ['created_at', 'last_update']


class ProfilPerusahaanRingkasSerializer(serializers.ModelSerializer):
    """Versi ringkas untuk daftar / dropdown emiten."""
    sektor = serializers.CharField(source='klasifikasi.sektor', read_only=True, allow_null=True)
    jenis_saham_display = display('jenis_saham')

    class Meta:
        model = ProfilPerusahaan
        fields = ['id', 'emiten', 'nama', 'sektor', 'kelompok_usaha', 'jenis_saham', 'jenis_saham_display', 'is_syariah', 'is_aktif']


# ==========================================
# 2. HARGA SAHAM & WATCHLIST
# ==========================================

class HargaSahamSerializer(EmitenBaseSerializer):
    class Meta:
        model = HargaSaham
        fields = '__all__'  # unique_together (emiten, tanggal) otomatis divalidasi DRF

    def validate(self, attrs):
        o, h, l, c = (_nilai(self, attrs, k) for k in ('open', 'high', 'low', 'close'))
        if c is not None and c <= 0:
            raise serializers.ValidationError({'close': "Harga penutupan harus lebih dari 0."})
        if h is not None and l is not None and h < l:
            raise serializers.ValidationError({'high': "High tidak boleh lebih kecil dari Low."})
        for nama, v in (('open', o), ('close', c)):
            if v is not None and h is not None and v > h:
                raise serializers.ValidationError({nama: "Nilai berada di atas High."})
            if v is not None and l is not None and v < l:
                raise serializers.ValidationError({nama: "Nilai berada di bawah Low."})
        vol = _nilai(self, attrs, 'volume')
        if vol is not None and vol < 0:
            raise serializers.ValidationError({'volume': "Volume tidak boleh negatif."})
        return attrs


def _harga_terakhir(emiten, anotasi=None):
    """Harga penutupan terakhir; pakai anotasi queryset bila ada (hindari 1 query per baris)."""
    if anotasi is not None:
        return anotasi
    h = emiten.harga_harian.order_by('-tanggal').first()
    return h.close if h else None


def _skenario_dict(sk, harga):
    return {
        'id': sk.id, 'skenario': sk.skenario, 'skenario_display': sk.get_skenario_display(),
        'harga_target': sk.harga_target, 'probabilitas': sk.probabilitas, 'horizon_bulan': sk.horizon_bulan,
        'asumsi': sk.asumsi, 'potensi_persen': rh.jarak_persen(harga, sk.harga_target),
    }


class WatchlistSahamSerializer(EmitenBaseSerializer):
    emiten_nama = serializers.CharField(source='emiten.nama', read_only=True)
    status_display = display('status')
    harga_terakhir = serializers.SerializerMethodField()
    selisih_ke_target_beli_persen = serializers.SerializerMethodField(
        help_text="Positif = harga masih di atas target beli; negatif/0 = sudah masuk area beli.",
    )
    jarak_cut_loss_persen = serializers.SerializerMethodField(
        help_text="Berapa persen harga masih di atas cut loss; negatif = sudah menembus.",
    )
    potensi_target_jual_persen = serializers.SerializerMethodField()
    rasio_risiko_imbalan = serializers.SerializerMethodField(
        help_text="Imbalan : risiko dari harga masuk (target beli, atau harga terakhir bila kosong) ke target jual dan cut loss.",
    )
    skenario = serializers.SerializerMethodField()
    nilai_harapan = serializers.SerializerMethodField(help_text="Rata-rata target skenario tertimbang peluang.")
    potensi_nilai_harapan_persen = serializers.SerializerMethodField()
    total_peluang = serializers.SerializerMethodField()
    peringatan = serializers.SerializerMethodField()
    peringatan_tingkat = serializers.SerializerMethodField()

    class Meta:
        model = WatchlistSaham
        fields = '__all__'  # emiten OneToOne -> UniqueValidator otomatis
        read_only_fields = ['created_at', 'updated_at']

    def _harga(self, obj):
        return _harga_terakhir(obj.emiten, getattr(obj, 'harga_terakhir_anotasi', None))

    def _skenario(self, obj):
        return sorted(obj.emiten.skenario_harga.all(), key=lambda x: x.harga_target)

    def get_harga_terakhir(self, obj):
        return self._harga(obj)

    def get_selisih_ke_target_beli_persen(self, obj):
        harga = self._harga(obj)
        if harga is None or not obj.harga_target_beli:
            return None
        return round(float((harga - obj.harga_target_beli) / obj.harga_target_beli * 100), 2)

    def get_jarak_cut_loss_persen(self, obj):
        return rh.jarak_ke_cut_loss(self._harga(obj), obj.harga_cut_loss)

    def get_potensi_target_jual_persen(self, obj):
        return rh.jarak_persen(self._harga(obj), obj.harga_target_jual)

    def get_rasio_risiko_imbalan(self, obj):
        masuk = obj.harga_target_beli if obj.harga_target_beli is not None else self._harga(obj)
        return rh.rasio_risiko_imbalan(masuk, obj.harga_cut_loss, obj.harga_target_jual)

    def get_skenario(self, obj):
        harga = self._harga(obj)
        return [_skenario_dict(x, harga) for x in self._skenario(obj)]

    def _harapan(self, obj):
        return rh.nilai_harapan([(x.harga_target, x.probabilitas) for x in self._skenario(obj)])

    def get_nilai_harapan(self, obj):
        return self._harapan(obj)[0]

    def get_total_peluang(self, obj):
        return self._harapan(obj)[1]

    def get_potensi_nilai_harapan_persen(self, obj):
        return rh.jarak_persen(self._harga(obj), self._harapan(obj)[0])

    def get_peringatan(self, obj):
        return rh.peringatan_harga(self._harga(obj), obj.harga_cut_loss, obj.harga_target_jual)[1]

    def get_peringatan_tingkat(self, obj):
        return rh.peringatan_harga(self._harga(obj), obj.harga_cut_loss, obj.harga_target_jual)[0]

    def validate(self, attrs):
        beli = _nilai(self, attrs, 'harga_target_beli')
        jual = _nilai(self, attrs, 'harga_target_jual')
        cut = _nilai(self, attrs, 'harga_cut_loss')
        if beli is not None and jual is not None and jual <= beli:
            raise serializers.ValidationError({'harga_target_jual': "Target jual harus lebih tinggi dari target beli."})
        if cut is not None and cut <= 0:
            raise serializers.ValidationError({'harga_cut_loss': "Cut loss harus lebih dari 0."})
        if cut is not None and beli is not None and cut >= beli:
            raise serializers.ValidationError({'harga_cut_loss': "Cut loss harus di bawah target beli."})
        if cut is not None and jual is not None and cut >= jual:
            raise serializers.ValidationError({'harga_cut_loss': "Cut loss harus di bawah target jual."})
        return attrs


class SkenarioHargaSerializer(EmitenBaseSerializer):
    skenario_display = display('skenario')

    class Meta:
        model = SkenarioHarga
        fields = '__all__'  # unique_together (emiten, skenario) otomatis divalidasi DRF
        read_only_fields = ['created_at', 'updated_at']

    def validate(self, attrs):
        emiten = attrs.get('emiten') or getattr(self.instance, 'emiten', None)
        jenis = _nilai(self, attrs, 'skenario')
        harga = {jenis: _nilai(self, attrs, 'harga_target')}
        peluang = {jenis: _nilai(self, attrs, 'probabilitas')}
        if emiten is not None:
            lain = SkenarioHarga.objects.filter(emiten=emiten)
            if self.instance is not None:
                lain = lain.exclude(pk=self.instance.pk)
            for o in lain:
                harga.setdefault(o.skenario, o.harga_target)
                peluang.setdefault(o.skenario, o.probabilitas)
        for kunci, pesan in rh.cek_skenario(harga, peluang):
            raise serializers.ValidationError({'probabilitas' if kunci == 'probabilitas' else 'harga_target': pesan})
        return attrs


class SkenarioItemSerializer(serializers.Serializer):
    skenario = serializers.ChoiceField(choices=SkenarioHarga.SKENARIO_CHOICES)
    harga_target = serializers.DecimalField(max_digits=12, decimal_places=2, min_value=Decimal('0.01'))
    probabilitas = serializers.DecimalField(max_digits=5, decimal_places=2, min_value=0, max_value=100, required=False, allow_null=True)
    horizon_bulan = serializers.IntegerField(min_value=0, required=False, allow_null=True)
    asumsi = serializers.CharField(required=False, allow_blank=True, default='')


class SkenarioSetSerializer(serializers.Serializer):
    """Simpan seluruh skenario satu emiten sekaligus (yang tidak dikirim dihapus), divalidasi sebagai satu kesatuan."""
    emiten = serializers.PrimaryKeyRelatedField(queryset=ProfilPerusahaan.objects.all())
    skenario = SkenarioItemSerializer(many=True, allow_empty=True)

    def validate_skenario(self, daftar):
        jenis = [x['skenario'] for x in daftar]
        if len(jenis) != len(set(jenis)):
            raise serializers.ValidationError("Setiap skenario (bear/base/bull) hanya boleh satu kali.")
        harga = {x['skenario']: x['harga_target'] for x in daftar}
        peluang = {x['skenario']: x.get('probabilitas') for x in daftar}
        galat = rh.cek_skenario(harga, peluang)
        if galat:
            raise serializers.ValidationError(' '.join(p for _, p in galat))
        return daftar


def _pilih_rencana(emiten):
    """Rencana yang berlaku untuk sebuah emiten: yang aktif, kalau tidak ada yang masih berupa rencana (terbaru dulu)."""
    semua = sorted(emiten.rencana.all(), key=lambda r: (r.tanggal_dibuat, r.id), reverse=True)
    for status in ('AKTIF', 'RENCANA'):
        for r in semua:
            if r.status == status:
                return r
    return None


def _posisi_emiten(emiten):
    return getattr(emiten, 'posisi', None)


class PosisiPortofolioSerializer(EmitenBaseSerializer):
    emiten_nama = serializers.CharField(source='emiten.nama', read_only=True)
    sektor = serializers.CharField(source='emiten.klasifikasi.sektor', read_only=True, allow_null=True)
    harga_terakhir = serializers.SerializerMethodField()
    jumlah_lembar = serializers.SerializerMethodField()
    nilai_modal = serializers.SerializerMethodField()
    nilai_pasar = serializers.SerializerMethodField()
    untung_rugi = serializers.SerializerMethodField()
    untung_rugi_persen = serializers.SerializerMethodField()
    bobot_persen = serializers.SerializerMethodField(help_text="Porsi nilai pasar posisi ini terhadap seluruh portofolio.")
    rencana = serializers.SerializerMethodField(help_text="Rencana aktif (atau yang terbaru) untuk emiten ini, ringkas.")
    peringatan = serializers.SerializerMethodField()
    peringatan_tingkat = serializers.SerializerMethodField()

    class Meta:
        model = PosisiPortofolio
        fields = '__all__'
        read_only_fields = ['created_at', 'updated_at']

    def _harga(self, obj):
        return _harga_terakhir(obj.emiten, getattr(obj, 'harga_terakhir_anotasi', None))

    def _hit(self, obj):
        return rh.ringkas_posisi(obj.jumlah_lot, obj.harga_rata_rata, self._harga(obj))

    def _batas(self, obj):
        """(cut loss, target) dari rencana aktif; bila tidak ada, dari watchlist."""
        r = _pilih_rencana(obj.emiten)
        if r is not None and (r.harga_cut_loss is not None or r.target_1 is not None):
            return r.harga_cut_loss, r.target_1
        w = getattr(obj.emiten, 'watchlist', None)
        return (w.harga_cut_loss, w.harga_target_jual) if w is not None else (None, None)

    def get_harga_terakhir(self, obj):
        return self._harga(obj)

    def get_jumlah_lembar(self, obj):
        return obj.jumlah_lembar

    def get_nilai_modal(self, obj):
        return self._hit(obj)['nilai_modal']

    def get_nilai_pasar(self, obj):
        return self._hit(obj)['nilai_pasar']

    def get_untung_rugi(self, obj):
        return self._hit(obj)['untung_rugi']

    def get_untung_rugi_persen(self, obj):
        return self._hit(obj)['untung_rugi_persen']

    def get_bobot_persen(self, obj):
        return rh.bobot_persen(self._hit(obj)['nilai_pasar'], self.context.get('total_nilai_pasar'))

    def get_rencana(self, obj):
        r = _pilih_rencana(obj.emiten)
        if r is None:
            return None
        harga = self._harga(obj)
        bobot = self.get_bobot_persen(obj)
        return {
            'id': r.id, 'jenis': r.jenis, 'jenis_display': r.get_jenis_display(),
            'status': r.status, 'status_display': r.get_status_display(),
            'harga_cut_loss': r.harga_cut_loss, 'target_1': r.target_1, 'target_2': r.target_2,
            'alokasi_persen': r.alokasi_persen, 'horizon': r.horizon,
            'jarak_cut_loss_persen': rh.jarak_ke_cut_loss(harga, r.harga_cut_loss),
            'potensi_target_1_persen': rh.jarak_persen(harga, r.target_1),
            'selisih_bobot_persen': round(bobot - float(r.alokasi_persen), 2) if bobot is not None and r.alokasi_persen is not None else None,
        }

    def get_peringatan(self, obj):
        cut, target = self._batas(obj)
        return rh.peringatan_harga(self._harga(obj), cut, target)[1]

    def get_peringatan_tingkat(self, obj):
        cut, target = self._batas(obj)
        return rh.peringatan_harga(self._harga(obj), cut, target)[0]


class RencanaInvestasiSerializer(EmitenBaseSerializer):
    emiten_nama = serializers.CharField(source='emiten.nama', read_only=True)
    jenis_display = display('jenis')
    status_display = display('status')
    harga_terakhir = serializers.SerializerMethodField()
    harga_masuk_acuan = serializers.SerializerMethodField(help_text="Rata-rata beli bila sudah punya posisi; kalau belum, titik tengah zona beli.")
    jarak_cut_loss_persen = serializers.SerializerMethodField()
    potensi_target_1_persen = serializers.SerializerMethodField()
    potensi_target_2_persen = serializers.SerializerMethodField()
    rasio_risiko_imbalan = serializers.SerializerMethodField(help_text="Imbalan : risiko untuk Target 1 dari harga masuk acuan.")
    posisi_lot = serializers.SerializerMethodField()
    peringatan = serializers.SerializerMethodField()
    peringatan_tingkat = serializers.SerializerMethodField()

    class Meta:
        model = RencanaInvestasi
        fields = '__all__'
        read_only_fields = ['created_at', 'updated_at']

    def _harga(self, obj):
        return _harga_terakhir(obj.emiten, getattr(obj, 'harga_terakhir_anotasi', None))

    def _posisi(self, obj):
        return _posisi_emiten(obj.emiten)

    def get_harga_terakhir(self, obj):
        return self._harga(obj)

    def get_harga_masuk_acuan(self, obj):
        p = self._posisi(obj)
        return rh.harga_masuk_acuan(obj.zona_beli_bawah, obj.zona_beli_atas, p.harga_rata_rata if p is not None else None)

    def get_jarak_cut_loss_persen(self, obj):
        return rh.jarak_ke_cut_loss(self._harga(obj), obj.harga_cut_loss)

    def get_potensi_target_1_persen(self, obj):
        return rh.jarak_persen(self._harga(obj), obj.target_1)

    def get_potensi_target_2_persen(self, obj):
        return rh.jarak_persen(self._harga(obj), obj.target_2)

    def get_rasio_risiko_imbalan(self, obj):
        return rh.rasio_risiko_imbalan(self.get_harga_masuk_acuan(obj), obj.harga_cut_loss, obj.target_1)

    def get_posisi_lot(self, obj):
        p = self._posisi(obj)
        return p.jumlah_lot if p is not None else None

    def _alert(self, obj):
        if obj.status not in ('RENCANA', 'AKTIF'):
            return None, None
        harga = self._harga(obj)
        if obj.status == 'RENCANA':
            if harga is not None and obj.harga_cut_loss is not None and harga <= obj.harga_cut_loss:
                return 'bahaya', 'Harga sudah di bawah cut loss; tinjau ulang rencana'
            atas = obj.zona_beli_atas if obj.zona_beli_atas is not None else obj.zona_beli_bawah
            if harga is not None and atas is not None and harga <= atas:
                return 'baik', 'Harga sudah di zona beli'
            return None, None
        return rh.peringatan_harga(harga, obj.harga_cut_loss, obj.target_1)

    def get_peringatan(self, obj):
        return self._alert(obj)[1]

    def get_peringatan_tingkat(self, obj):
        return self._alert(obj)[0]

    def validate(self, attrs):
        galat = rh.cek_urutan_rencana(
            *(_nilai(self, attrs, k) for k in ('zona_beli_bawah', 'zona_beli_atas', 'harga_cut_loss', 'target_1', 'target_2')),
        )
        if galat:
            raise serializers.ValidationError({k: p for k, p in galat})
        return attrs


# ==========================================
# 3. LAPORAN KEUANGAN
# ==========================================

class LaporanLabaRugiSerializer(ModelCleanMixin, serializers.ModelSerializer):
    # GeneratedField (dihitung database) -> read-only
    laba_kotor = desimal(18)
    laba_usaha = desimal(18)
    laba_bersih_disesuaikan = desimal(18)
    # Property model
    laba_bersih_untuk_eps = desimal(18)
    ebitda = desimal(18)
    gross_margin = desimal(12)
    operating_margin = desimal(12)
    net_margin = desimal(12)

    class Meta:
        model = LaporanLabaRugi
        fields = '__all__'  # laporan_keuangan OneToOne -> UniqueValidator otomatis


class NeracaSerializer(ModelCleanMixin, serializers.ModelSerializer):
    utang_bersih = desimal(18)
    der = desimal(12, 4)
    current_ratio = desimal(12, 4)
    bvps = desimal(18)

    class Meta:
        model = Neraca
        fields = '__all__'

    def validate_jumlah_lembar_saham(self, value):
        if value <= 0:
            raise serializers.ValidationError("Jumlah saham beredar harus lebih dari 0.")
        return value


class LaporanArusKasSerializer(serializers.ModelSerializer):
    class Meta:
        model = LaporanArusKas
        fields = '__all__'  # arus_kas_bebas terisi otomatis (CFO - capex) bila dikosongkan


class LaporanKeuanganBreakdownSerializer(serializers.ModelSerializer):
    item_yg_dibreakdown_display = display('item_yg_dibreakdown')
    kategori_display = display('kategori')
    harga_rata_rata = desimal(24, 2)

    class Meta:
        model = LaporanKeuanganBreakdown
        fields = '__all__'

    def validate(self, attrs):
        kuantitas = _nilai(self, attrs, 'kuantitas')
        nominal = _nilai(self, attrs, 'nominal')
        if kuantitas is not None and kuantitas < 0:
            raise serializers.ValidationError({'kuantitas': "Kuantitas tidak boleh negatif."})
        if nominal is not None and nominal < 0:
            raise serializers.ValidationError({'nominal': "Nominal tidak boleh negatif."})
        return attrs


# ---------- Layer generik: ringkasan lintas sektor ----------

class RingkasanKeuanganSerializer(serializers.ModelSerializer):
    """Angka inti yang sama untuk semua sektor. Diisi otomatis dari laporan spesifik; bila diedit lewat
    API, sumber berubah menjadi MANUAL (tidak ditimpa sinkronisasi otomatis)."""
    emiten_kode = serializers.CharField(source='laporan_keuangan.emiten.emiten', read_only=True)
    tahun = serializers.IntegerField(source='laporan_keuangan.tahun', read_only=True)
    periode = serializers.CharField(source='laporan_keuangan.periode', read_only=True)
    sumber_display = display('sumber')
    net_margin_persen = desimal(12)
    roe_tahunan_persen = desimal(12)
    roa_tahunan_persen = desimal(12)
    der_total = desimal(12, 4)
    eps_tahunan = desimal(24)
    bvps = desimal(24)
    yoy_pendapatan_persen = desimal(12)
    yoy_laba_persen = desimal(12)

    class Meta:
        model = RingkasanKeuangan
        fields = '__all__'  # laporan_keuangan OneToOne -> UniqueValidator otomatis
        read_only_fields = ['created_at', 'updated_at', 'sumber']

    def create(self, validated_data):
        validated_data['sumber'] = 'MANUAL'
        return super().create(validated_data)

    def update(self, instance, validated_data):
        validated_data['sumber'] = 'MANUAL'
        return super().update(instance, validated_data)


class DefinisiKPISerializer(serializers.ModelSerializer):
    kelompok_usaha_display = display('kelompok_usaha')
    arah_baik_display = display('arah_baik')

    class Meta:
        model = DefinisiKPI
        fields = '__all__'

    def validate_kode(self, value):
        # Cocokkan normalisasi di model.save() agar cek keunikan konsisten ('sssg' == 'SSSG').
        kode = value.strip().upper().replace(' ', '_')
        qs = DefinisiKPI.objects.filter(kode=kode)
        if self.instance is not None:
            qs = qs.exclude(pk=self.instance.pk)
        if qs.exists():
            raise serializers.ValidationError("Kode KPI sudah dipakai.")
        return kode


class NilaiKPISerializer(ModelCleanMixin, EmitenBaseSerializer):
    kpi_kode = serializers.CharField(source='kpi.kode', read_only=True)
    kpi_nama = serializers.CharField(source='kpi.nama', read_only=True)
    kpi_satuan = serializers.CharField(source='kpi.satuan', read_only=True)
    kpi_arah_baik = serializers.CharField(source='kpi.arah_baik', read_only=True)
    aset_nama = serializers.CharField(source='aset.nama', read_only=True, allow_null=True)
    sumber_tipe_display = display('sumber_tipe')

    class Meta:
        model = NilaiKPI
        fields = '__all__'
        read_only_fields = ['created_at', 'updated_at']
        validators = []  # keunikan (emiten, kpi, aset, tanggal) ditangani Model.clean() agar kasus aset=NULL ikut tercakup


# ---------- Layer spesifik: sektor keuangan ----------

class LaporanSpesifikSerializer(ModelCleanMixin, serializers.ModelSerializer):
    """Base: validasi tipe emiten lewat Model.clean() + kode emiten."""
    emiten_kode = serializers.CharField(source='laporan_keuangan.emiten.emiten', read_only=True)
    tahun = serializers.IntegerField(source='laporan_keuangan.tahun', read_only=True)
    periode = serializers.CharField(source='laporan_keuangan.periode', read_only=True)


class LaporanPerbankanSerializer(LaporanSpesifikSerializer):
    pendapatan_bunga_bersih = desimal(18)          # GeneratedField
    total_pendapatan_operasional = desimal(18)
    laba_pra_provisi = desimal(18)
    kredit_bersih = desimal(18)
    npl_gross_persen = desimal(12)
    coverage_persen = desimal(12)
    ldr_persen = desimal(12)
    casa_persen = desimal(12)
    cost_to_income_persen = desimal(12)
    cost_of_credit_persen = desimal(12)
    fee_based_income_persen = desimal(12)

    class Meta:
        model = LaporanPerbankan
        fields = '__all__'
        read_only_fields = ['created_at', 'updated_at']


class LaporanAsuransiSerializer(LaporanSpesifikSerializer):
    jenis_asuransi_display = display('jenis_asuransi')
    laba_underwriting = desimal(18)                # GeneratedField
    loss_ratio_persen = desimal(12)
    expense_ratio_persen = desimal(12)
    combined_ratio_persen = desimal(12)
    retensi_premi_persen = desimal(12)
    yield_investasi_persen = desimal(12)

    class Meta:
        model = LaporanAsuransi
        fields = '__all__'
        read_only_fields = ['created_at', 'updated_at']


class LaporanPembiayaanSerializer(LaporanSpesifikSerializer):
    jenis_pembiayaan_display = display('jenis_pembiayaan')
    pendapatan_pembiayaan_bersih = desimal(18)     # GeneratedField
    npf_persen = desimal(12)
    coverage_persen = desimal(12)
    der = desimal(12, 4)
    nim_persen = desimal(12)
    cost_of_credit_persen = desimal(12)
    opex_ratio_persen = desimal(12)

    class Meta:
        model = LaporanPembiayaan
        fields = '__all__'
        read_only_fields = ['created_at', 'updated_at']


class LaporanKeuanganSerializer(EmitenBaseSerializer):
    periode_display = display('periode')
    mata_uang_display = display('mata_uang')
    skala_display = display('skala')
    jumlah_bulan = serializers.IntegerField(read_only=True)
    eps_tahunan = desimal(24, 2)

    class Meta:
        model = LaporanKeuangan
        fields = '__all__'  # unique_together (emiten, tahun, periode) otomatis divalidasi DRF
        read_only_fields = ['created_at', 'updated_at']

    def validate(self, attrs):
        tahun = _nilai(self, attrs, 'tahun')
        periode = _nilai(self, attrs, 'periode')
        akhir = _nilai(self, attrs, 'periode_laporan')
        rilis = _nilai(self, attrs, 'tanggal_rilis')

        if tahun is not None and not (1990 <= tahun <= timezone.localdate().year + 1):
            raise serializers.ValidationError({'tahun': "Tahun laporan tidak masuk akal."})

        # Asumsi tahun buku = tahun kalender (Q1 -> Maret, Q2 -> Juni, Q3 -> September, Q4 -> Desember).
        if akhir and tahun and periode:
            bulan = LaporanKeuangan.JUMLAH_BULAN[periode]
            if akhir.year != tahun or akhir.month != bulan:
                raise serializers.ValidationError({
                    'periode_laporan': f"Untuk {periode} {tahun}, tanggal akhir periode seharusnya di bulan {bulan} tahun {tahun}."
                })
        if rilis and akhir and rilis < akhir:
            raise serializers.ValidationError({'tanggal_rilis': "Tanggal rilis tidak boleh sebelum akhir periode."})
        return attrs


class LaporanKeuanganDetailSerializer(LaporanKeuanganSerializer):
    """Laporan lengkap satu periode: laba rugi, neraca, arus kas, dan breakdown segmen.
    Gunakan select_related('ringkasan', 'laporan_laba_rugi', 'neraca', 'laporan_arus_kas', 'laporan_perbankan',
    'laporan_asuransi', 'laporan_pembiayaan') + prefetch_related('breakdown')."""
    tipe_laporan = serializers.CharField(read_only=True)
    ringkasan = RingkasanKeuanganSerializer(read_only=True)            # generik (semua sektor)
    laporan_laba_rugi = LaporanLabaRugiSerializer(read_only=True)      # spesifik: STANDAR
    neraca = NeracaSerializer(read_only=True)                          # spesifik: STANDAR
    laporan_perbankan = LaporanPerbankanSerializer(read_only=True)     # spesifik: PERBANKAN
    laporan_asuransi = LaporanAsuransiSerializer(read_only=True)       # spesifik: ASURANSI
    laporan_pembiayaan = LaporanPembiayaanSerializer(read_only=True)   # spesifik: PEMBIAYAAN
    laporan_arus_kas = LaporanArusKasSerializer(read_only=True)
    breakdown = LaporanKeuanganBreakdownSerializer(many=True, read_only=True)


# ==========================================
# 4. STRUKTUR KORPORASI & DIVIDEN
# ==========================================

class BoardMemberSerializer(EmitenBaseSerializer):
    posisi_display = display('posisi')

    class Meta:
        model = BoardMember
        fields = '__all__'  # unique_together (emiten, nama, posisi)


class ShareholderSerializer(EmitenBaseSerializer):
    tipe_pemegang_saham_display = display('tipe_pemegang_saham')

    class Meta:
        model = Shareholder
        fields = '__all__'

    def validate(self, attrs):
        emiten = _nilai(self, attrs, 'emiten')
        persen = _nilai(self, attrs, 'persentase_kepemilikan')
        tanggal = _nilai(self, attrs, 'tanggal_data')
        jumlah = _nilai(self, attrs, 'jumlah_saham')

        if jumlah is not None and jumlah < 0:
            raise serializers.ValidationError({'jumlah_saham': "Jumlah saham tidak boleh negatif."})

        # Total kepemilikan pada satu tanggal data tidak boleh melebihi 100% (toleransi pembulatan 0,01).
        if emiten is not None and persen is not None:
            qs = Shareholder.objects.filter(emiten=emiten, tanggal_data=tanggal)
            if self.instance is not None:
                qs = qs.exclude(pk=self.instance.pk)
            total = (qs.aggregate(t=Sum('persentase_kepemilikan'))['t'] or Decimal('0')) + persen
            if total > Decimal('100.01'):
                raise serializers.ValidationError({
                    'persentase_kepemilikan': f"Total kepemilikan pada tanggal tersebut menjadi {total}% (maks. 100%)."
                })
        return attrs


class AnakPerusahaanSerializer(EmitenBaseSerializer):
    jenis_display = display('jenis')

    class Meta:
        model = AnakPerusahaan
        fields = '__all__'  # unique_together (emiten, nama)

    def validate_jumlah_aset(self, value):
        if value < 0:
            raise serializers.ValidationError("Jumlah aset tidak boleh negatif.")
        return value


class RiwayatDividenSerializer(EmitenBaseSerializer):
    jenis_display = display('jenis')

    class Meta:
        model = RiwayatDividen
        fields = '__all__'

    def validate_dividen_per_saham(self, value):
        if value < 0:
            raise serializers.ValidationError("DPS tidak boleh negatif.")
        return value

    def validate(self, attrs):
        # Urutan wajar: cum date <= ex date <= recording date <= tanggal pembayaran.
        urutan = ['tanggal_cum_date', 'tanggal_ex_date', 'tanggal_recording', 'tanggal_payment']
        terisi = [(n, _nilai(self, attrs, n)) for n in urutan if _nilai(self, attrs, n)]
        for (n1, d1), (n2, d2) in zip(terisi, terisi[1:]):
            if d2 < d1:
                raise serializers.ValidationError({n2: f"{n2} tidak boleh sebelum {n1}."})
        return attrs


# ==========================================
# 5. ANALISIS KUALITATIF, PROYEKSI & VALUASI
# ==========================================

class LampiranAnalisisKualitatifSerializer(ModelCleanMixin, serializers.ModelSerializer):
    class Meta:
        model = LampiranAnalisisKualitatif
        fields = '__all__'
        read_only_fields = ['created_at', 'updated_at']


class AnalisisKualitatifSerializer(EmitenBaseSerializer):
    """Gunakan prefetch_related('lampiran') pada queryset."""
    tipe_moat_display = display('tipe_moat')
    lampiran = LampiranAnalisisKualitatifSerializer(many=True, read_only=True)

    class Meta:
        model = AnalisisKualitatif
        fields = '__all__'
        read_only_fields = ['created_at', 'updated_at']


class ProyeksiLabaRugiSerializer(ModelCleanMixin, serializers.ModelSerializer):
    emiten_kode = serializers.CharField(source='laporan_historis.emiten.emiten', read_only=True)
    skenario_display = display('skenario')
    proyeksi_laba_kotor = desimal(18)  # GeneratedField
    pertumbuhan_penjualan = desimal(12)

    class Meta:
        model = ProyeksiLabaRugi
        fields = '__all__'  # unique_together (laporan_historis, tahun_proyeksi, skenario)
        read_only_fields = ['created_at', 'updated_at']


class ValuasiSerializer(EmitenBaseSerializer):
    metode_display = display('metode')
    margin_of_safety = desimal(7)  # dihitung otomatis di Valuasi.save()
    harga_beli_ideal = desimal(18)
    upside = desimal(12)

    class Meta:
        model = Valuasi
        fields = '__all__'
        read_only_fields = ['created_at', 'updated_at']

    def validate(self, attrs):
        emiten = _nilai(self, attrs, 'emiten')
        laporan = _nilai(self, attrs, 'laporan_dasar')
        proyeksi = _nilai(self, attrs, 'proyeksi')

        for nama in ('nilai_intrinsik', 'harga_pasar_saat_ini'):
            v = _nilai(self, attrs, nama)
            if v is not None and v < 0:
                raise serializers.ValidationError({nama: "Nilai tidak boleh negatif."})
        target = _nilai(self, attrs, 'margin_of_safety_target')
        if target is not None and not (0 <= target < 100):
            raise serializers.ValidationError({'margin_of_safety_target': "Harus di antara 0 dan 100."})

        if emiten is not None:
            if laporan is not None and laporan.emiten_id != emiten.id:
                raise serializers.ValidationError({'laporan_dasar': "Laporan ini milik emiten lain."})
            if proyeksi is not None and proyeksi.laporan_historis.emiten_id != emiten.id:
                raise serializers.ValidationError({'proyeksi': "Proyeksi ini milik emiten lain."})
        return attrs


# ==========================================
# 6. TEKNIKAL & BANDARMOLOGI
# ==========================================

class AnalisisTeknikalSerializer(ModelCleanMixin, EmitenBaseSerializer):
    timeframe_display = display('timeframe')
    status_display = display('status')
    trend_mayor_display = display('trend_mayor')
    trend_minor_display = display('trend_minor')

    class Meta:
        model = AnalisisTeknikal
        fields = '__all__'
        read_only_fields = ['created_at', 'updated_at', 'risk_reward_ratio']  # RR dihitung di save()


class AnalisisBandarmologiSerializer(EmitenBaseSerializer):
    fase_bandar_display = display('fase_bandar')
    status_asing_display = display('status_asing')
    kategori_broksum_display = display('kategori_broksum')

    class Meta:
        model = AnalisisBandarmologi
        fields = '__all__'
        read_only_fields = ['created_at', 'updated_at']

    def validate(self, attrs):
        mulai = _nilai(self, attrs, 'broksum_mulai')
        selesai = _nilai(self, attrs, 'broksum_selesai')
        if mulai and selesai and selesai < mulai:
            raise serializers.ValidationError({'broksum_selesai': "Tidak boleh sebelum tanggal mulai broksum."})
        return attrs


# ==========================================
# 7. MAKRO & SEKTORAL
# ==========================================

class PeristiwaMakroSerializer(serializers.ModelSerializer):
    kategori_display = display('kategori')
    horizon_waktu_display = display('horizon_waktu')
    status_display = display('status')
    tingkat_dampak_display = display('tingkat_dampak')
    # M2M: tulis lewat daftar ID (sektor_diuntungkan, sektor_dirugikan, emiten_terkait); baca label di bawah.
    sektor_diuntungkan_detail = KlasifikasiIndustriSerializer(source='sektor_diuntungkan', many=True, read_only=True)
    sektor_dirugikan_detail = KlasifikasiIndustriSerializer(source='sektor_dirugikan', many=True, read_only=True)
    emiten_terkait_kode = serializers.SlugRelatedField(
        source='emiten_terkait', many=True, read_only=True, slug_field='emiten',
    )

    class Meta:
        model = PeristiwaMakro
        fields = '__all__'
        read_only_fields = ['created_at', 'updated_at']
        # Cukup judul + narasi; dampak berlapis boleh diisi belakangan (formulir disederhanakan).
        extra_kwargs = {k: {'required': False, 'allow_blank': True} for k in ('dampak_level_1', 'dampak_level_2', 'dampak_level_3')}


class LampiranAnalisisSektorSerializer(ModelCleanMixin, serializers.ModelSerializer):
    class Meta:
        model = LampiranAnalisisSektor
        fields = '__all__'
        read_only_fields = ['created_at', 'updated_at']


class AnalisisSektorSerializer(serializers.ModelSerializer):
    """Gunakan prefetch_related('lampiran', 'top_picks', 'peristiwa_makro', 'klasifikasi_idx')."""
    fase_siklus_display = display('fase_siklus')
    outlook_display = display('outlook')
    klasifikasi_idx_detail = KlasifikasiIndustriSerializer(source='klasifikasi_idx', many=True, read_only=True)
    top_picks_kode = serializers.SlugRelatedField(source='top_picks', many=True, read_only=True, slug_field='emiten')
    peristiwa_makro_judul = serializers.SlugRelatedField(
        source='peristiwa_makro', many=True, read_only=True, slug_field='judul_peristiwa',
    )
    lampiran = LampiranAnalisisSektorSerializer(many=True, read_only=True)

    class Meta:
        model = AnalisisSektor
        fields = '__all__'
        read_only_fields = ['created_at', 'updated_at']
        # Cukup nama + kesimpulan; katalis boleh diisi belakangan (formulir disederhanakan).
        extra_kwargs = {k: {'required': False, 'allow_blank': True} for k in ('katalis_positif', 'katalis_negatif')}


# ==========================================
# 8. ASET OPERASIONAL & METRIK
# ==========================================

_TON = {'TON', 'RIBU_TON', 'JUTA_TON'}
_TON_TH = {'TON_TH', 'RIBU_TON_TH', 'JUTA_TON_TH'}

# Satuan yang masuk akal per jenis metrik (jenis LAINNYA tidak dibatasi).
SATUAN_VALID_PER_JENIS = {
    'CADANGAN': _TON | {'OZ'},
    'SUMBER_DAYA': _TON | {'OZ'},
    'KAPASITAS_PRODUKSI': _TON_TH | {'OZ_TH'},
    'PRODUKSI_AKTUAL': _TON | _TON_TH | {'OZ', 'OZ_TH'},
    'LUAS_LAHAN': {'HA', 'M2'},
    'HARGA_PASAR_LAHAN': {'RP_M2'},
    'NILAI_BUKU': {'JUTA_RP', 'MILIAR_RP'},
    'KADAR': {'PERSEN', 'LAINNYA'},
    'JUMLAH_FASILITAS': {'UNIT', 'GERAI'},
    'KAPASITAS_TERPASANG': {'MW', 'GWH', 'BED', 'KAMAR'},
    'UTILISASI': {'PERSEN'},
    'MASA_KONSESI': {'TAHUN'},
}


class MetrikAsetSerializer(serializers.ModelSerializer):
    aset_nama = serializers.CharField(source='aset.nama', read_only=True)
    jenis_metrik_display = display('jenis_metrik')
    klasifikasi_display = display('klasifikasi')
    satuan_display = display('satuan')
    sumber_tipe_display = display('sumber_tipe')

    class Meta:
        model = MetrikAset
        fields = '__all__'
        read_only_fields = ['created_at', 'updated_at']

    def validate(self, attrs):
        jenis = _nilai(self, attrs, 'jenis_metrik')
        satuan = _nilai(self, attrs, 'satuan')
        klasifikasi = _nilai(self, attrs, 'klasifikasi')
        nilai = _nilai(self, attrs, 'nilai')

        if nilai is not None and nilai < 0:
            raise serializers.ValidationError({'nilai': "Nilai tidak boleh negatif."})
        if klasifikasi and jenis not in ('CADANGAN', 'SUMBER_DAYA'):
            raise serializers.ValidationError(
                {'klasifikasi': "Klasifikasi hanya untuk jenis Cadangan atau Sumber Daya."}
            )
        valid = SATUAN_VALID_PER_JENIS.get(jenis)
        if valid and satuan not in valid:
            raise serializers.ValidationError(
                {'satuan': f"Satuan untuk {jenis} harus salah satu dari: {', '.join(sorted(valid))}."}
            )
        return attrs


class AsetOperasionalSerializer(EmitenBaseSerializer):
    """Versi ringan untuk list (tanpa query tambahan)."""
    anak_perusahaan_nama = serializers.CharField(source='anak_perusahaan.nama', read_only=True, allow_null=True)
    jenis_display = display('jenis')
    status_display = display('status')

    class Meta:
        model = AsetOperasional
        fields = '__all__'
        read_only_fields = ['created_at', 'updated_at']

    def validate(self, attrs):
        emiten = _nilai(self, attrs, 'emiten')
        anak = _nilai(self, attrs, 'anak_perusahaan')
        if anak is not None and emiten is not None and anak.emiten_id != emiten.id:
            raise serializers.ValidationError(
                {'anak_perusahaan': "Anak perusahaan ini bukan milik emiten yang dipilih."}
            )
        lat = _nilai(self, attrs, 'latitude')
        lng = _nilai(self, attrs, 'longitude')
        if lat is not None and not (-90 <= lat <= 90):
            raise serializers.ValidationError({'latitude': "Latitude harus antara -90 dan 90."})
        if lng is not None and not (-180 <= lng <= 180):
            raise serializers.ValidationError({'longitude': "Longitude harus antara -180 dan 180."})
        return attrs


class AsetOperasionalDetailSerializer(AsetOperasionalSerializer):
    """Untuk halaman detail: metrik terbaru + perhitungan turunan.
    Memicu beberapa query per objek; jangan dipakai untuk list besar. Gunakan prefetch_related('metrik')."""
    metrik_terbaru = serializers.SerializerMethodField(
        help_text="Metrik terbaru per jenis (dan klasifikasi). Kunci: 'CADANGAN:PROVEN', 'LUAS_LAHAN', dst.",
    )
    umur_cadangan_tahun = serializers.SerializerMethodField()
    umur_cadangan_proven_tahun = serializers.SerializerMethodField()
    estimasi_nilai_lahan_rp = serializers.SerializerMethodField()

    def get_metrik_terbaru(self, obj):
        hasil = {}
        # obj.metrik.all() terurut -tanggal_data, -id (Meta.ordering): yang pertama = terbaru.
        for m in obj.metrik.all():
            kunci = f"{m.jenis_metrik}:{m.klasifikasi}" if m.klasifikasi else m.jenis_metrik
            if kunci not in hasil:
                hasil[kunci] = {
                    'nilai': str(m.nilai),
                    'satuan': m.satuan,
                    'satuan_display': m.get_satuan_display(),
                    'tanggal_data': m.tanggal_data,
                    'sumber_tipe': m.sumber_tipe,
                }
        return hasil

    @staticmethod
    def _bulatkan(nilai, digit=1):
        return round(float(nilai), digit) if nilai is not None else None

    def get_umur_cadangan_tahun(self, obj):
        return self._bulatkan(obj.umur_cadangan_tahun())

    def get_umur_cadangan_proven_tahun(self, obj):
        return self._bulatkan(obj.umur_cadangan_tahun('PROVEN'))

    def get_estimasi_nilai_lahan_rp(self, obj):
        nilai = obj.estimasi_nilai_lahan_rp
        # String agar tidak kehilangan presisi di JavaScript (angka Rp bisa sangat besar).
        return format(nilai, 'f').split('.')[0] if nilai is not None else None


# ==========================================
# 9. KEJADIAN PERUSAHAAN, PEMBARUAN & TIMELINE
# ==========================================

class PembaruanKejadianSerializer(serializers.ModelSerializer):
    status_baru_display = display('status_baru')

    class Meta:
        model = PembaruanKejadian
        fields = '__all__'
        read_only_fields = ['created_at', 'updated_at']

    def validate(self, attrs):
        kejadian = _nilai(self, attrs, 'kejadian')
        tanggal = _nilai(self, attrs, 'tanggal') or timezone.localdate()
        estimasi = _nilai(self, attrs, 'estimasi_selesai_baru')
        if kejadian is not None:
            if tanggal < kejadian.tanggal_mulai:
                raise serializers.ValidationError(
                    {'tanggal': "Tanggal pembaruan tidak boleh sebelum tanggal kejadian dimulai."}
                )
            if estimasi is not None and estimasi < kejadian.tanggal_mulai:
                raise serializers.ValidationError(
                    {'estimasi_selesai_baru': "Estimasi tidak boleh sebelum tanggal kejadian dimulai."}
                )
        return attrs


class KejadianPerusahaanSerializer(ModelCleanMixin, EmitenBaseSerializer):
    """Versi list/CRUD. Untuk halaman detail gunakan KejadianPerusahaanDetailSerializer."""
    aset_nama = serializers.CharField(source='aset.nama', read_only=True, allow_null=True)
    kategori_display = display('kategori')
    status_display = display('status')
    arah_dampak_display = display('arah_dampak')
    tingkat_dampak_display = display('tingkat_dampak')
    presisi_estimasi_display = display('presisi_estimasi')
    terlambat = serializers.BooleanField(read_only=True)
    durasi_hari = serializers.IntegerField(read_only=True)

    class Meta:
        model = KejadianPerusahaan
        fields = '__all__'
        read_only_fields = ['created_at', 'updated_at']

    def validate(self, attrs):
        attrs = super().validate(attrs)  # menjalankan Model.clean() (urutan tanggal)
        emiten = _nilai(self, attrs, 'emiten')
        aset = _nilai(self, attrs, 'aset')
        if aset is not None and emiten is not None and aset.emiten_id != emiten.id:
            raise serializers.ValidationError({'aset': "Aset ini bukan milik emiten yang dipilih."})

        if 'laporan_terdampak' in attrs and emiten is not None:
            salah = [str(l) for l in attrs['laporan_terdampak'] if l.emiten_id != emiten.id]
            if salah:
                raise serializers.ValidationError(
                    {'laporan_terdampak': f"Laporan milik emiten lain: {', '.join(salah)}."}
                )
        return attrs


class KejadianPerusahaanDetailSerializer(KejadianPerusahaanSerializer):
    """Kejadian + seluruh riwayat pembaruannya (terbaru dulu). Gunakan prefetch_related('pembaruan')."""
    pembaruan = PembaruanKejadianSerializer(many=True, read_only=True)


class TimelineItemSerializer(serializers.Serializer):
    """Item timeline read-only: kejadian dan pembaruannya digabung dalam satu urutan waktu."""
    tipe = serializers.ChoiceField(choices=['KEJADIAN', 'PEMBARUAN'])
    id = serializers.IntegerField()
    kejadian_id = serializers.IntegerField()
    tanggal = serializers.DateField()
    judul = serializers.CharField()
    ringkasan = serializers.CharField(allow_blank=True)
    kategori = serializers.CharField()
    status = serializers.CharField(allow_null=True)
    arah_dampak = serializers.CharField()
    estimasi_selesai = serializers.DateField(allow_null=True)
    terlambat = serializers.BooleanField()


def bangun_timeline_emiten(emiten, dari=None, sampai=None):
    """Gabungkan KejadianPerusahaan + PembaruanKejadian milik satu emiten, urut terbaru dulu.
    Pakai di view: TimelineItemSerializer(bangun_timeline_emiten(emiten), many=True).data"""
    items = []
    for k in emiten.kejadian.prefetch_related('pembaruan'):
        items.append({
            'tipe': 'KEJADIAN', 'id': k.id, 'kejadian_id': k.id,
            'tanggal': k.tanggal_mulai, 'judul': k.judul, 'ringkasan': k.ringkasan,
            'kategori': k.kategori, 'status': k.status, 'arah_dampak': k.arah_dampak,
            'estimasi_selesai': k.tanggal_selesai_estimasi, 'terlambat': k.terlambat,
        })
        for p in k.pembaruan.all():
            items.append({
                'tipe': 'PEMBARUAN', 'id': p.id, 'kejadian_id': k.id,
                'tanggal': p.tanggal, 'judul': f"Update: {k.judul}", 'ringkasan': p.catatan,
                'kategori': k.kategori, 'status': p.status_baru or None, 'arah_dampak': k.arah_dampak,
                'estimasi_selesai': p.estimasi_selesai_baru, 'terlambat': False,
            })
    if dari:
        items = [i for i in items if i['tanggal'] >= dari]
    if sampai:
        items = [i for i in items if i['tanggal'] <= sampai]
    items.sort(key=lambda i: (i['tanggal'], i['id']), reverse=True)
    return items


# ==========================================
# 10. PROFIL DETAIL (menggabungkan serializer di atas)
# ==========================================

class ProfilPerusahaanDetailSerializer(ProfilPerusahaanSerializer):
    """Halaman profil emiten. Gunakan select_related('klasifikasi') dan
    prefetch_related('anak_perusahaan', 'board_members', 'aset_operasional', 'shareholders')."""
    anak_perusahaan = AnakPerusahaanSerializer(many=True, read_only=True)
    board_members = BoardMemberSerializer(many=True, read_only=True)
    aset_operasional = AsetOperasionalSerializer(many=True, read_only=True)
    shareholders_terbaru = serializers.SerializerMethodField(
        help_text="Struktur kepemilikan pada tanggal data terbaru (atau semua bila tanggal data kosong).",
    )

    def get_shareholders_terbaru(self, obj):
        semua = list(obj.shareholders.all())
        tanggal = [s.tanggal_data for s in semua if s.tanggal_data]
        if tanggal:
            terbaru = max(tanggal)
            semua = [s for s in semua if s.tanggal_data == terbaru]
        return ShareholderSerializer(semua, many=True, context=self.context).data


# ==========================================
# 12. INDIKATOR MAKRO (mingguan)
# ==========================================

class IndikatorMakroSerializer(serializers.ModelSerializer):
    kategori_display = display('kategori')
    sumber_display = display('sumber')
    frekuensi_asli_display = display('frekuensi_asli')

    class Meta:
        model = IndikatorMakro
        fields = '__all__'
        # status sinkron diisi perintah `sinkron_makro`, bukan lewat API.
        read_only_fields = ['terakhir_sinkron', 'status_sinkron', 'pesan_sinkron']

    def validate_kode(self, value):
        kode = value.strip().upper().replace(' ', '_')
        qs = IndikatorMakro.objects.filter(kode=kode)
        if self.instance is not None:
            qs = qs.exclude(pk=self.instance.pk)
        if qs.exists():
            raise serializers.ValidationError("Kode indikator sudah dipakai.")
        return kode

    def validate(self, attrs):
        sumber = _nilai(self, attrs, 'sumber')
        kode_sumber = (_nilai(self, attrs, 'kode_sumber') or '').strip()
        if sumber and sumber != 'MANUAL' and not kode_sumber:
            raise serializers.ValidationError({'kode_sumber': "Wajib diisi untuk sumber otomatis."})
        return attrs


class NilaiMakroSerializer(serializers.ModelSerializer):
    indikator_kode = serializers.CharField(source='indikator.kode', read_only=True)
    indikator_nama = serializers.CharField(source='indikator.nama', read_only=True)
    satuan = serializers.CharField(source='indikator.satuan', read_only=True)
    sumber_tipe_display = display('sumber_tipe')

    class Meta:
        model = NilaiMakro
        fields = '__all__'
        # minggu_mulai dihitung dari tanggal_data; sumber_tipe selalu MANUAL bila diisi/diubah lewat API.
        read_only_fields = ['created_at', 'updated_at', 'sumber_tipe']
        validators = []  # keunikan (indikator, minggu) dicek manual di validate() karena minggu_mulai otomatis

    def validate_tanggal_data(self, value):
        if value > timezone.localdate():
            raise serializers.ValidationError("Tanggal data tidak boleh di masa depan.")
        return value

    def validate(self, attrs):
        indikator = _nilai(self, attrs, 'indikator')
        tanggal = _nilai(self, attrs, 'tanggal_data')
        if indikator is not None and tanggal is not None:
            minggu = NilaiMakro.awal_minggu(tanggal)
            qs = NilaiMakro.objects.filter(indikator=indikator, minggu_mulai=minggu)
            if self.instance is not None:
                qs = qs.exclude(pk=self.instance.pk)
            if qs.exists():
                raise serializers.ValidationError({
                    'tanggal_data': f"Indikator ini sudah punya nilai untuk minggu {minggu:%d-%m-%Y}. Ubah data yang ada.",
                })
        return attrs

    def create(self, validated_data):
        validated_data['sumber_tipe'] = 'MANUAL'
        return super().create(validated_data)

    def update(self, instance, validated_data):
        validated_data['sumber_tipe'] = 'MANUAL'  # diedit tangan -> tidak ditimpa sinkronisasi otomatis
        return super().update(instance, validated_data)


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


class LaporanPertambanganSerializer(LaporanSpesifikSerializer):
    class Meta:
        model = LaporanPertambangan
        fields = '__all__'


class LaporanPerkebunanSerializer(LaporanSpesifikSerializer):
    class Meta:
        model = LaporanPerkebunan
        fields = '__all__'


class LaporanPropertiSerializer(LaporanSpesifikSerializer):
    class Meta:
        model = LaporanProperti
        fields = '__all__'


class LaporanRetailSerializer(LaporanSpesifikSerializer):
    class Meta:
        model = LaporanRetail
        fields = '__all__'


class LaporanManufakturSerializer(LaporanSpesifikSerializer):
    class Meta:
        model = LaporanManufaktur
        fields = '__all__'


class LaporanEnergiInfraSerializer(LaporanSpesifikSerializer):
    class Meta:
        model = LaporanEnergiInfra
        fields = '__all__'


class LaporanTelkoTeknologiSerializer(LaporanSpesifikSerializer):
    class Meta:
        model = LaporanTelkoTeknologi
        fields = '__all__'


class LaporanKesehatanSerializer(LaporanSpesifikSerializer):
    class Meta:
        model = LaporanKesehatan
        fields = '__all__'


class LaporanLogistikSerializer(LaporanSpesifikSerializer):
    class Meta:
        model = LaporanLogistik
        fields = '__all__'


class LaporanJasaSerializer(LaporanSpesifikSerializer):
    class Meta:
        model = LaporanJasa
        fields = '__all__'


class LaporanSekuritasSerializer(LaporanSpesifikSerializer):
    class Meta:
        model = LaporanSekuritas
        fields = '__all__'


# ==========================================
# 13. KONSENTRASI KEPEMILIKAN (HSC)
# ==========================================
from .models import KonsentrasiKepemilikan  # noqa: E402


class KonsentrasiKepemilikanSerializer(EmitenBaseSerializer):
    nama_emiten = serializers.CharField(source='emiten.nama', read_only=True)
    arti_tanda = serializers.SerializerMethodField()

    class Meta:
        model = KonsentrasiKepemilikan
        fields = '__all__'

    def get_arti_tanda(self, obj):
        from .management.idx_hsc import ARTI_TANDA
        return ARTI_TANDA.get(obj.tanda, '')



# ==========================================
# 14. RINGKASAN PERDAGANGAN & KEPEMILIKAN >5%
# ==========================================
from .models import KepemilikanLimaPersen, RingkasanPerdagangan  # noqa: E402


class RingkasanPerdaganganSerializer(EmitenBaseSerializer):
    nama_emiten = serializers.CharField(source='emiten.nama', read_only=True)

    class Meta:
        model = RingkasanPerdagangan
        fields = '__all__'


class KepemilikanLimaPersenSerializer(EmitenBaseSerializer):
    nama_emiten = serializers.CharField(source='emiten.nama', read_only=True)
    jenis_display = serializers.CharField(source='get_jenis_perubahan_display', read_only=True)
    selisih_saham = serializers.SerializerMethodField()

    class Meta:
        model = KepemilikanLimaPersen
        fields = '__all__'

    def get_selisih_saham(self, obj):
        return None if obj.jumlah_sebelumnya is None else obj.jumlah_saham - obj.jumlah_sebelumnya


# ==========================================
# 15. DOKUMEN PDF (catatan laporan keuangan, surat, laporan tahunan)
# ==========================================
from .models import CatatanLaporan, DokumenPdf, HalamanDokumen  # noqa: E402


class DokumenPdfSerializer(EmitenBaseSerializer):
    jenis_display = serializers.CharField(source='get_jenis_display', read_only=True)
    jumlah_catatan = serializers.SerializerMethodField()

    class Meta:
        model = DokumenPdf
        fields = '__all__'

    def get_jumlah_catatan(self, obj):
        return obj.catatan.count()



class CatatanLaporanRingkasSerializer(EmitenBaseSerializer):
    """Daftar catatan tanpa teks penuh (ringan); teks lengkap lewat detail /catatan-laporan/<id>/."""
    kategori_display = serializers.SerializerMethodField()
    tahun = serializers.IntegerField(source='dokumen.tahun', read_only=True)
    periode = serializers.CharField(source='dokumen.periode', read_only=True)
    jumlah_baris_angka = serializers.SerializerMethodField()
    cuplikan = serializers.SerializerMethodField()

    class Meta:
        model = CatatanLaporan
        exclude = ['teks', 'teks_id', 'teks_en', 'baris_angka']

    def get_kategori_display(self, obj):
        return (obj.kategori or '').replace('_', ' ')

    def get_jumlah_baris_angka(self, obj):
        return len(obj.baris_angka or [])

    def get_cuplikan(self, obj):
        t = (obj.teks_id or obj.teks or '')
        return ' '.join(t.split())[:240]


class CatatanLaporanSerializer(CatatanLaporanRingkasSerializer):
    class Meta:
        model = CatatanLaporan
        fields = '__all__'


class HalamanDokumenRingkasSerializer(serializers.ModelSerializer):
    cuplikan = serializers.SerializerMethodField()

    class Meta:
        model = HalamanDokumen
        exclude = ['teks', 'teks_id', 'teks_en']

    def get_cuplikan(self, obj):
        return ' '.join((obj.teks_id or obj.teks or '').split())[:240]


class HalamanDokumenSerializer(serializers.ModelSerializer):
    class Meta:
        model = HalamanDokumen
        fields = '__all__'


# ==========================================
# ASET NON-SAHAM (kas, valas, deposito, obligasi, reksa dana, emas, ...)
# ==========================================
from .models import AsetLain  # noqa: E402


class AsetLainSerializer(ModelCleanMixin, serializers.ModelSerializer):
    jenis_display = display('jenis')
    nilai_asal = serializers.SerializerMethodField(help_text="Jumlah x harga per unit, dalam mata uang aslinya.")
    nilai_idr = serializers.SerializerMethodField(help_text="Nilai dalam Rupiah (memakai kurs untuk valas). Dipakai untuk alokasi.")
    untung_rugi = serializers.SerializerMethodField()
    untung_rugi_persen = serializers.SerializerMethodField()
    bunga_bersih_per_tahun = serializers.SerializerMethodField(help_text="Bunga setelah pajak per tahun (Rp).")
    bunga_berjalan = serializers.SerializerMethodField(help_text="Perkiraan bunga bersih yang sudah berjalan sejak tanggal mulai (Rp).")
    nilai_saat_jatuh_tempo = serializers.SerializerMethodField(help_text="Pokok + bunga bersih sampai jatuh tempo (Rp).")
    hari_ke_jatuh_tempo = serializers.SerializerMethodField()
    peringatan = serializers.SerializerMethodField()
    peringatan_tingkat = serializers.SerializerMethodField()

    class Meta:
        model = AsetLain
        fields = '__all__'
        read_only_fields = ['created_at', 'updated_at']

    def validate_mata_uang(self, nilai):
        nilai = (nilai or 'IDR').strip().upper()
        if len(nilai) != 3 or not nilai.isalpha():
            raise serializers.ValidationError('Pakai kode 3 huruf, mis. IDR, USD, SGD.')
        return nilai

    def _hit(self, obj):
        cache = self.context.setdefault('_aset_lain_hit', {})
        if obj.pk not in cache or obj.pk is None:
            cache[obj.pk] = rh.ringkas_aset_lain(
                obj.jumlah, obj.harga_per_unit, obj.mata_uang, obj.kurs_idr, obj.nilai_modal_idr,
                obj.bunga_persen, obj.pajak_bunga_persen,
                # Bunga berjalan hanya untuk deposito (dibayar saat jatuh tempo); kupon obligasi dibayar berkala.
                obj.tanggal_mulai if obj.jenis == 'DEPOSITO' else None, obj.tanggal_jatuh_tempo,
                hari_ini=timezone.localdate(),
            )
        return cache[obj.pk]

    def get_nilai_asal(self, obj):
        return self._hit(obj)['nilai_asal']

    def get_nilai_idr(self, obj):
        return self._hit(obj)['nilai_idr']

    def get_untung_rugi(self, obj):
        return self._hit(obj)['untung_rugi']

    def get_untung_rugi_persen(self, obj):
        return self._hit(obj)['untung_rugi_persen']

    def get_bunga_bersih_per_tahun(self, obj):
        return self._hit(obj)['bunga_bersih_per_tahun']

    def get_bunga_berjalan(self, obj):
        return self._hit(obj)['bunga_berjalan']

    def get_nilai_saat_jatuh_tempo(self, obj):
        return self._hit(obj)['nilai_saat_jatuh_tempo']

    def get_hari_ke_jatuh_tempo(self, obj):
        return self._hit(obj)['hari_ke_jatuh_tempo']

    def get_peringatan(self, obj):
        return rh.peringatan_jatuh_tempo(self._hit(obj)['hari_ke_jatuh_tempo'])[1]

    def get_peringatan_tingkat(self, obj):
        return rh.peringatan_jatuh_tempo(self._hit(obj)['hari_ke_jatuh_tempo'])[0]
