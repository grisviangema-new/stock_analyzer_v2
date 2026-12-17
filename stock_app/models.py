from datetime import timedelta
from decimal import Decimal

from django.core.exceptions import ObjectDoesNotExist, ValidationError
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.utils import timezone

from .management.eps_hitung import laba_induk_disesuaikan

PERSEN = [MinValueValidator(Decimal('0')), MaxValueValidator(Decimal('100'))]


def _pct(pembilang, penyebut):
    """Persentase aman: None bila salah satu kosong atau penyebut 0."""
    if pembilang is None or not penyebut:
        return None
    return pembilang / penyebut * Decimal('100')


def _anual(nilai, jumlah_bulan):
    """Anualisasi angka kumulatif (YTD): x 12 / jumlah bulan. Kasar untuk bisnis musiman."""
    if nilai is None or not jumlah_bulan:
        return None
    return nilai * Decimal(12) / Decimal(jumlah_bulan)


class TimeStampedModel(models.Model):
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        abstract = True


class LampiranBase(TimeStampedModel):
    """Basis lampiran (gambar / tautan). FK ke induk didefinisikan di subclass."""
    judul = models.CharField(max_length=200, verbose_name="Judul Lampiran")
    file_gambar = models.ImageField(upload_to='lampiran/%Y/%m/', blank=True, null=True)
    url_tautan = models.URLField(max_length=500, blank=True, null=True)

    class Meta:
        abstract = True

    def clean(self):
        if not self.file_gambar and not self.url_tautan:
            raise ValidationError("Isi salah satu: file gambar atau url tautan.")


# ==========================================
# 1. PROFIL & KLASIFIKASI PERUSAHAAN
# ==========================================

class KlasifikasiIndustri(models.Model):
    """Kombinasi unik klasifikasi industri IDX (IDX-IC)"""
    sektor = models.CharField(max_length=200, verbose_name="Sektor")
    subsektor = models.CharField(max_length=200, verbose_name="Sub-sektor")
    industri = models.CharField(max_length=200, verbose_name="Industri")
    subindustri = models.CharField(max_length=200, verbose_name="Sub-industri")

    class Meta:
        unique_together = ['sektor', 'subsektor', 'industri', 'subindustri']
        verbose_name = "Klasifikasi Industri"
        verbose_name_plural = "Klasifikasi Industri"
        ordering = ['sektor', 'subsektor', 'industri', 'subindustri']

    def __str__(self):
        return f"{self.sektor} > {self.subsektor} > {self.industri} > {self.subindustri}"


class ProfilPerusahaan(models.Model):
    PAPAN_PENCATATAN_CHOICES = [
        ('UTAMA', 'Papan Utama'),
        ('PENGEMBANGAN', 'Papan Pengembangan'),
        ('AKSELERASI', 'Papan Akselerasi'),   # sebelumnya typo: 'AKselERASI'
        ('NEW_ECONOMY', 'Papan Ekonomi Baru'),
    ]

    # Kelompok usaha menentukan jenis laporan keuangan (standar / perbankan / asuransi / pembiayaan)
    # dan set KPI sektoral yang relevan. Lihat bagian 9 (layer generik) dan 10 (layer spesifik).
    KELOMPOK_USAHA_CHOICES = [
        ('UMUM', 'Umum / Belum Dikelompokkan'),
        ('MANUFAKTUR', 'Manufaktur / Produksi'),
        ('PERTAMBANGAN', 'Pertambangan & Energi Primer (batubara, migas, logam)'),
        ('PERKEBUNAN', 'Perkebunan & Agrikultur'),
        ('RETAIL', 'Retail & Barang Konsumen'),
        ('PROPERTI', 'Properti & Real Estate'),
        ('ENERGI_INFRA', 'Utilitas, Energi & Infrastruktur'),
        ('TELKO_TEKNOLOGI', 'Telekomunikasi & Teknologi'),
        ('KESEHATAN', 'Kesehatan'),
        ('LOGISTIK', 'Transportasi & Logistik'),
        ('JASA', 'Jasa Lainnya (konstruksi, media, pendidikan, dll)'),
        ('PERBANKAN', 'Perbankan'),
        ('ASURANSI', 'Asuransi & Reasuransi'),
        ('PEMBIAYAAN', 'Pembiayaan / Multifinance'),
        ('SEKURITAS', 'Sekuritas & Jasa Keuangan Lainnya'),
    ]
    # Tipe laporan: STANDAR (laba rugi + neraca biasa), tiga tipe keuangan dengan tabel khusus,
    # dan RINGKASAN (hanya ringkasan generik yang diisi manual).
    TIPE_LAPORAN_MAP = {
        'PERBANKAN': 'PERBANKAN',
        'ASURANSI': 'ASURANSI',
        'PEMBIAYAAN': 'PEMBIAYAAN',
        'SEKURITAS': 'RINGKASAN',
    }

    # Jenis saham menurut Peter Lynch (One Up on Wall Street). Daftar 16 jenis "Bennix" tidak ditemukan; bila daftarnya
    # tersedia, ganti pilihan di sini lalu buat migrasi baru.
    JENIS_SAHAM_CHOICES = [
        ('SLOW_GROWER', 'Slow Grower (pertumbuhan lambat)'),
        ('STALWART', 'Stalwart (perusahaan besar & mapan)'),
        ('FAST_GROWER', 'Fast Grower (pertumbuhan cepat)'),
        ('CYCLICAL', 'Cyclical (siklikal)'),
        ('TURNAROUND', 'Turnaround (pemulihan)'),
        ('ASSET_PLAY', 'Asset Play (aset tersembunyi)'),
    ]

    emiten = models.CharField(max_length=4, unique=True, db_index=True, verbose_name="Kode Emiten")
    nama = models.CharField(max_length=200, verbose_name="Nama Perusahaan")
    alamat_kantor = models.TextField(verbose_name="Alamat Perusahaan", blank=True)
    situs = models.URLField(max_length=200, blank=True, null=True, verbose_name="Website Perusahaan")
    tanggal_pencatatan = models.DateField(verbose_name="Tanggal Pencatatan", null=True, blank=True)
    papan_pencatatan = models.CharField(max_length=50, choices=PAPAN_PENCATATAN_CHOICES, default='UTAMA', verbose_name="Papan Pencatatan")
    bidang_usaha_utama = models.TextField(verbose_name="Bidang Usaha Utama", blank=True)
    ringkasan_bisnis = models.TextField(blank=True, default='', verbose_name="Ringkasan Bisnis (catatan Anda)")
    swot_kekuatan = models.TextField(blank=True, default='', verbose_name="Strengths (Internal)")
    swot_kelemahan = models.TextField(blank=True, default='', verbose_name="Weaknesses (Internal)")
    swot_peluang = models.TextField(blank=True, default='', verbose_name="Opportunities (Eksternal)")
    swot_ancaman = models.TextField(blank=True, default='', verbose_name="Threats (Eksternal)")
    kelompok_usaha = models.CharField(
        max_length=20, choices=KELOMPOK_USAHA_CHOICES, default='UMUM', db_index=True,
        verbose_name="Kelompok Usaha",
    )

    jenis_saham = models.CharField(
        max_length=15, choices=JENIS_SAHAM_CHOICES, blank=True, default='', db_index=True,
        verbose_name="Jenis Saham (Peter Lynch)",
    )
    jenis_saham_alasan = models.TextField(blank=True, verbose_name="Alasan / Catatan Jenis Saham")

    klasifikasi = models.ForeignKey(
        KlasifikasiIndustri, on_delete=models.SET_NULL, null=True, blank=True,
        related_name='daftar_perusahaan', verbose_name="Klasifikasi Sektor & Industri",
    )
    is_syariah = models.BooleanField(default=False, verbose_name="Masuk Daftar Efek Syariah")
    is_aktif = models.BooleanField(default=True, verbose_name="Masih Tercatat / Aktif")
    created_at = models.DateTimeField(auto_now_add=True, null=True)
    last_update = models.DateTimeField(auto_now=True, verbose_name="Last Update")

    class Meta:
        ordering = ['emiten']
        verbose_name = "Profil Perusahaan"
        verbose_name_plural = "Profil Perusahaan"

    @property
    def tipe_laporan(self):
        """STANDAR | PERBANKAN | ASURANSI | PEMBIAYAAN | RINGKASAN (menentukan tabel laporan yang dipakai)."""
        return self.TIPE_LAPORAN_MAP.get(self.kelompok_usaha, 'STANDAR')

    @property
    def adalah_keuangan(self):
        return self.tipe_laporan != 'STANDAR'

    def save(self, *args, **kwargs):
        self.emiten = (self.emiten or '').strip().upper()
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.emiten} - {self.nama}"


class WatchlistSaham(TimeStampedModel):
    """Watchlist + trading/investment plan (satu baris per emiten): status pantauan, zona beli, cut loss,
    target, porsi portofolio, tesis, kondisi keluar, dan jadwal tinjau. Skenario bear/base/bull ada di SkenarioHarga."""
    STATUS_CHOICES = [
        ('RISET', 'Sedang Diriset'),
        ('WATCHING', 'Dipantau, Menunggu Harga'),
        ('SIAP_BELI', 'Siap Beli'),
        ('HOLD', 'Sudah Dimiliki (rencana aktif)'),
        ('SELESAI', 'Selesai (sudah keluar)'),
        ('HINDARI', 'Dihindari'),
    ]
    JENIS_CHOICES = [('TRADING', 'Trading plan'), ('INVESTASI', 'Investment plan')]
    emiten = models.OneToOneField(ProfilPerusahaan, on_delete=models.CASCADE, related_name='watchlist')
    status = models.CharField(max_length=15, choices=STATUS_CHOICES, default='RISET')
    jenis = models.CharField(max_length=10, choices=JENIS_CHOICES, default='INVESTASI', verbose_name="Jenis rencana")
    prioritas = models.PositiveSmallIntegerField(
        default=3, validators=[MinValueValidator(1), MaxValueValidator(5)],
        verbose_name="Prioritas (1 = tertinggi)",
    )
    alasan = models.TextField(blank=True, verbose_name="Alasan / tesis")
    zona_beli_bawah = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True, verbose_name="Zona beli bawah")
    zona_beli_atas = models.DecimalField(
        max_digits=12, decimal_places=2, null=True, blank=True, verbose_name="Zona beli atas / target beli",
        help_text="Harga tertinggi yang masih mau dibeli.",
    )
    harga_cut_loss = models.DecimalField(
        max_digits=12, decimal_places=2, null=True, blank=True, verbose_name="Harga Cut Loss",
        help_text="Batas rugi: bila harga turun sampai sini, tesis dianggap gagal dan posisi ditutup/tidak dibeli.",
    )
    target_1 = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True, verbose_name="Target 1 / target jual")
    target_2 = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True, verbose_name="Target 2")
    alokasi_persen = models.DecimalField(
        max_digits=5, decimal_places=2, null=True, blank=True, validators=PERSEN, verbose_name="Porsi dari portofolio (%)",
    )
    horizon = models.CharField(max_length=60, blank=True, verbose_name="Jangka waktu", help_text="Contoh: 1-2 minggu, 6-12 bulan, 3-5 tahun")
    kondisi_keluar = models.TextField(blank=True, verbose_name="Kondisi keluar", help_text="Selain menyentuh cut loss/target: tesis rusak, laporan jelek, dsb.")
    catatan_evaluasi = models.TextField(blank=True, verbose_name="Catatan evaluasi")
    tanggal_masuk = models.DateField(default=timezone.localdate)
    tanggal_tinjau = models.DateField(null=True, blank=True, verbose_name="Tinjau ulang pada")

    class Meta:
        ordering = ['prioritas', 'emiten__emiten']
        verbose_name = "Watchlist & Rencana"
        verbose_name_plural = "Watchlist & Rencana"

    def __str__(self):
        return f"{self.emiten.emiten} [{self.get_status_display()}]"


class SkenarioHarga(TimeStampedModel):
    """Skenario harga satu emiten (bear / base / bull): target harga, peluang terjadinya, dan asumsinya.
    Dipakai watchlist untuk menghitung nilai harapan (rata-rata target tertimbang peluang)."""
    SKENARIO_CHOICES = [('BEAR', 'Bear (pesimis)'), ('BASE', 'Base (dasar)'), ('BULL', 'Bull (optimis)')]
    emiten = models.ForeignKey(ProfilPerusahaan, on_delete=models.CASCADE, related_name='skenario_harga')
    skenario = models.CharField(max_length=5, choices=SKENARIO_CHOICES)
    harga_target = models.DecimalField(max_digits=12, decimal_places=2, validators=[MinValueValidator(Decimal('0.01'))])
    probabilitas = models.DecimalField(
        max_digits=5, decimal_places=2, null=True, blank=True, validators=PERSEN,
        verbose_name="Peluang (%)", help_text="Total peluang semua skenario satu emiten tidak boleh lebih dari 100%.",
    )
    horizon_bulan = models.PositiveSmallIntegerField(null=True, blank=True, verbose_name="Perkiraan waktu (bulan)")
    asumsi = models.TextField(blank=True, verbose_name="Asumsi / pemicu")

    class Meta:
        unique_together = ['emiten', 'skenario']
        ordering = ['emiten__emiten', 'harga_target']
        verbose_name = "Skenario Harga"
        verbose_name_plural = "Skenario Harga"

    def __str__(self):
        return f"{self.emiten.emiten} {self.skenario}: {self.harga_target}"


class PosisiPortofolio(TimeStampedModel):
    """Kepemilikan saham saat ini (satu baris per emiten): jumlah lot dan harga beli rata-rata."""
    LEMBAR_PER_LOT = 100
    emiten = models.OneToOneField(ProfilPerusahaan, on_delete=models.CASCADE, related_name='posisi')
    jumlah_lot = models.PositiveIntegerField(validators=[MinValueValidator(1)], verbose_name="Jumlah lot")
    harga_rata_rata = models.DecimalField(
        max_digits=12, decimal_places=2, validators=[MinValueValidator(Decimal('0.01'))], verbose_name="Harga beli rata-rata",
    )
    tanggal_beli = models.DateField(null=True, blank=True, verbose_name="Tanggal beli pertama")
    catatan = models.TextField(blank=True)

    class Meta:
        ordering = ['emiten__emiten']
        verbose_name = "Posisi Portofolio"
        verbose_name_plural = "Posisi Portofolio"

    @property
    def jumlah_lembar(self):
        return self.jumlah_lot * self.LEMBAR_PER_LOT

    def __str__(self):
        return f"{self.emiten.emiten}: {self.jumlah_lot} lot @ {self.harga_rata_rata}"


class AsetLain(TimeStampedModel):
    """Aset di luar saham untuk alokasi portofolio: kas/tabungan, valuta asing (USD dll.), deposito,
    obligasi/SBN, reksa dana, emas, kripto, dan lainnya. Nilai Rupiah dihitung di serializer."""
    JENIS_CHOICES = [
        ('KAS', 'Kas / tabungan'),
        ('VALAS', 'Valuta asing (USD, dll.)'),
        ('DEPOSITO', 'Deposito'),
        ('OBLIGASI', 'Obligasi / SBN / sukuk'),
        ('REKSADANA', 'Reksa dana'),
        ('EMAS', 'Emas'),
        ('KRIPTO', 'Kripto'),
        ('LAINNYA', 'Lainnya'),
    ]
    jenis = models.CharField(max_length=10, choices=JENIS_CHOICES, default='KAS')
    nama = models.CharField(max_length=120, verbose_name="Nama", help_text="Contoh: Tabungan BCA, Deposito Mandiri 3 bulan, ORI025, Antam 10 gr")
    institusi = models.CharField(max_length=120, blank=True, verbose_name="Bank / penerbit / tempat simpan")
    mata_uang = models.CharField(max_length=3, default='IDR', help_text="Kode 3 huruf: IDR, USD, SGD, ...")
    jumlah = models.DecimalField(
        max_digits=20, decimal_places=4, validators=[MinValueValidator(Decimal('0'))],
        verbose_name="Jumlah", help_text="Saldo / pokok / nominal dalam mata uangnya, atau jumlah unit (gram emas, unit reksa dana).",
    )
    harga_per_unit = models.DecimalField(
        max_digits=20, decimal_places=4, null=True, blank=True, validators=[MinValueValidator(Decimal('0'))],
        verbose_name="Harga per unit", help_text="Kosongkan bila jumlah sudah berupa uang. Isi untuk aset berunit: NAB/unit, harga emas per gram.",
    )
    kurs_idr = models.DecimalField(
        max_digits=14, decimal_places=4, null=True, blank=True, validators=[MinValueValidator(Decimal('0.0001'))],
        verbose_name="Kurs ke Rupiah", help_text="Wajib untuk mata uang selain IDR, mis. 1 USD = 16.300.",
    )
    nilai_modal_idr = models.DecimalField(
        max_digits=20, decimal_places=2, null=True, blank=True, validators=[MinValueValidator(Decimal('0'))],
        verbose_name="Modal awal (Rp)", help_text="Opsional, untuk menghitung untung/rugi (mis. emas, reksa dana, USD).",
    )
    bunga_persen = models.DecimalField(
        max_digits=6, decimal_places=3, null=True, blank=True, validators=PERSEN,
        verbose_name="Bunga / kupon per tahun (%)",
    )
    pajak_bunga_persen = models.DecimalField(
        max_digits=5, decimal_places=2, null=True, blank=True, validators=PERSEN,
        verbose_name="Pajak bunga (%)", help_text="Deposito umumnya 20%, SBN/obligasi 10%.",
    )
    tanggal_mulai = models.DateField(null=True, blank=True, verbose_name="Tanggal mulai / beli")
    tanggal_jatuh_tempo = models.DateField(null=True, blank=True, verbose_name="Tanggal jatuh tempo")
    catatan = models.TextField(blank=True)

    class Meta:
        ordering = ['jenis', 'nama']
        verbose_name = "Aset Lain (non-saham)"
        verbose_name_plural = "Aset Lain (non-saham)"

    def clean(self):
        galat = {}
        if (self.mata_uang or 'IDR').upper() != 'IDR' and self.kurs_idr is None:
            galat['kurs_idr'] = 'Isi kurs ke Rupiah untuk mata uang selain IDR.'
        if self.tanggal_mulai and self.tanggal_jatuh_tempo and self.tanggal_jatuh_tempo <= self.tanggal_mulai:
            galat['tanggal_jatuh_tempo'] = 'Tanggal jatuh tempo harus setelah tanggal mulai.'
        if galat:
            raise ValidationError(galat)

    def save(self, *args, **kwargs):
        self.mata_uang = (self.mata_uang or 'IDR').strip().upper()
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.get_jenis_display()}: {self.nama}"


class HargaSaham(models.Model):
    """Harga harian (OHLCV). Dasar untuk PER, PBV, dividend yield, dan alert watchlist."""
    emiten = models.ForeignKey(ProfilPerusahaan, on_delete=models.CASCADE, related_name='harga_harian')
    tanggal = models.DateField()
    open = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    high = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    low = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    close = models.DecimalField(max_digits=12, decimal_places=2)
    volume = models.BigIntegerField(null=True, blank=True, verbose_name="Volume (lembar)")
    net_foreign = models.DecimalField(max_digits=20, decimal_places=2, null=True, blank=True, verbose_name="Net Foreign (Rp)")

    class Meta:
        unique_together = ['emiten', 'tanggal']
        ordering = ['-tanggal']
        indexes = [models.Index(fields=['emiten', '-tanggal'])]
        verbose_name = "Harga Saham"
        verbose_name_plural = "Harga Saham"

    def __str__(self):
        return f"{self.emiten.emiten} {self.tanggal}: {self.close}"


# ==========================================
# 2. LAPORAN KEUANGAN & BREAKDOWN
# ==========================================

class LaporanKeuangan(TimeStampedModel):
    """Master periode pelaporan. Catatan: laporan IDX bersifat kumulatif (YTD),
    jadi Q2 = 6 bulan, Q3 = 9 bulan. Gunakan `jumlah_bulan` untuk anualisasi."""
    PILIHAN_PERIODE = [
        ('Q1', 'Kuartal 1 (3 Bulan)'),
        ('Q2', 'Kuartal 2 / Semester 1 (6 Bulan)'),
        ('Q3', 'Kuartal 3 (9 Bulan)'),
        ('Q4', 'Full Year (12 Bulan)'),
    ]
    JUMLAH_BULAN = {'Q1': 3, 'Q2': 6, 'Q3': 9, 'Q4': 12}
    PILIHAN_MATA_UANG = [("IDR", "Rupiah (Rp)"), ("USD", "Dollar ($)")]
    PILIHAN_SKALA = [
        (1, 'Angka Sebenarnya'),
        (1000, 'Ribuan'),
        (1000000, 'Jutaan'),
        (1000000000, 'Miliaran'),
    ]

    emiten = models.ForeignKey(ProfilPerusahaan, on_delete=models.CASCADE, related_name='laporan_keuangan', verbose_name="Emiten")
    tahun = models.IntegerField(verbose_name='Tahun Laporan')
    periode = models.CharField(max_length=2, choices=PILIHAN_PERIODE, verbose_name="Tipe Periode")
    periode_laporan = models.DateField(verbose_name="Tanggal Akhir Periode (Misal: 2026-03-31)", null=True, blank=True)
    tanggal_rilis = models.DateField(null=True, blank=True, verbose_name="Tanggal Dipublikasikan")

    mata_uang = models.CharField(max_length=3, choices=PILIHAN_MATA_UANG, default='IDR', verbose_name='Mata Uang')
    skala = models.BigIntegerField(choices=PILIHAN_SKALA, default=1000000000, verbose_name='Skala Angka (Denominasi)')
    kurs_laporan = models.DecimalField(
        max_digits=18, decimal_places=6, null=True, blank=True, verbose_name='Kurs ke Rupiah (dari laporan)',
        help_text="Kurs konversi pada tanggal pelaporan yang dicantumkan emiten bila mata uang penyajian bukan rupiah "
                  "(mis. 16.980 = Rp per 1 USD). Dipakai untuk menerjemahkan angka laporan ke rupiah.")
    is_konsolidasi = models.BooleanField(default=True, verbose_name="Laporan Konsolidasi")
    sudah_diaudit = models.BooleanField(default=False, verbose_name="Sudah Diaudit")
    url_sumber = models.URLField(max_length=500, blank=True, null=True, verbose_name="Link Laporan Resmi")

    class Meta:
        verbose_name = "Laporan Keuangan"
        verbose_name_plural = "Laporan Keuangan"
        ordering = ['-tahun', '-periode']
        unique_together = ['emiten', 'tahun', 'periode']
        indexes = [models.Index(fields=['emiten', '-tahun', '-periode'])]

    @property
    def jumlah_bulan(self):
        return self.JUMLAH_BULAN[self.periode]

    def kurs_idr(self, cadangan=None):
        """Rp per 1 unit mata uang laporan: 1 untuk IDR; kurs dari laporan bila ada; selain itu `cadangan`."""
        if self.mata_uang == 'IDR':
            return 1.0
        if self.kurs_laporan:
            return float(self.kurs_laporan)
        return cadangan

    @property
    def eps_tahunan(self):
        """EPS dianualisasi dari RingkasanKeuangan (berlaku untuk semua sektor). Satuan Rp/lembar."""
        try:
            return self.ringkasan.eps_tahunan
        except ObjectDoesNotExist:
            return None

    @property
    def tipe_laporan(self):
        return self.emiten.tipe_laporan

    def pastikan_tipe(self, *diizinkan):
        """Pastikan tabel laporan yang diisi sesuai kelompok usaha emiten."""
        if self.tipe_laporan not in diizinkan:
            raise ValidationError(
                f"Tabel ini hanya untuk emiten bertipe laporan {' / '.join(diizinkan)}, "
                f"sedangkan {self.emiten.emiten} bertipe {self.tipe_laporan} "
                f"(kelompok usaha: {self.emiten.get_kelompok_usaha_display()})."
            )

    def hitung_ringkasan(self):
        """Normalisasi laporan sesuai tipe emiten menjadi field RingkasanKeuangan.
        Mengembalikan dict, atau None bila belum ada data yang bisa dinormalisasi."""
        def ambil(nama):
            try:
                return getattr(self, nama)
            except ObjectDoesNotExist:
                return None

        ak = ambil('laporan_arus_kas')
        cfo = ak.arus_kas_operasi if ak else None
        tipe = self.tipe_laporan

        if tipe == 'STANDAR':
            lr, nr = ambil('laporan_laba_rugi'), ambil('neraca')
            if not lr and not nr:
                return None
            return {
                'pendapatan_total': lr.penjualan if lr else None,
                'laba_sebelum_pajak': lr.laba_sebelum_pajak if lr else None,
                'laba_bersih': lr.laba_bersih if lr else None,
                'laba_bersih_induk': lr.laba_bersih_untuk_eps if lr else None,
                'total_aset': nr.total_aset if nr else None,
                'total_liabilitas': nr.total_utang if nr else None,
                'total_ekuitas_induk': nr._ekuitas_pemilik if nr else None,
                'jumlah_lembar_saham': nr.jumlah_lembar_saham if nr else None,
                'arus_kas_operasi': cfo,
            }

        nama_relasi = {
            'PERBANKAN': 'laporan_perbankan',
            'ASURANSI': 'laporan_asuransi',
            'PEMBIAYAAN': 'laporan_pembiayaan',
        }.get(tipe)
        if not nama_relasi:      # RINGKASAN: diisi manual
            return None
        lap = ambil(nama_relasi)
        if not lap:
            return None
        data = lap.data_ringkasan()
        data['arus_kas_operasi'] = cfo
        return data

    def __str__(self):
        return f"Laporan {self.emiten.emiten} - {self.periode} {self.tahun}"


class LaporanLabaRugi(models.Model):
    laporan_keuangan = models.OneToOneField(LaporanKeuangan, on_delete=models.CASCADE, related_name="laporan_laba_rugi", verbose_name='Laporan Keuangan')
    penjualan = models.DecimalField(max_digits=18, decimal_places=2, verbose_name="Pendapatan / Penjualan")
    cogs = models.DecimalField(max_digits=18, decimal_places=2, verbose_name="Beban Pokok Pendapatan (COGS)")
    laba_kotor = models.GeneratedField(
        expression=models.F('penjualan') - models.F('cogs'),
        output_field=models.DecimalField(max_digits=18, decimal_places=2),
        db_persist=True,
    )
    catatan_laba_kotor = models.TextField(blank=True, null=True, verbose_name="Analisis Penjualan & Laba Kotor")

    beban_operasional = models.DecimalField(max_digits=18, decimal_places=2, verbose_name="Beban Operasional (Opex)")
    laba_usaha = models.GeneratedField(
        expression=models.F('penjualan') - models.F('cogs') - models.F('beban_operasional'),
        output_field=models.DecimalField(max_digits=18, decimal_places=2),
        db_persist=True,
        verbose_name="Laba Usaha (EBIT)",
    )
    penyusutan_amortisasi = models.DecimalField(
        max_digits=18, decimal_places=2, null=True, blank=True,
        verbose_name="Penyusutan & Amortisasi (untuk EBITDA)",
    )
    beban_keuangan = models.DecimalField(max_digits=18, decimal_places=2, default=Decimal('0.00'), verbose_name="Beban Keuangan (Bunga)")
    penghasilan_lainnya = models.DecimalField(max_digits=18, decimal_places=2, default=Decimal('0.00'), verbose_name="Penghasilan Non-Op / 1x")
    beban_lainnya = models.DecimalField(max_digits=18, decimal_places=2, default=Decimal('0.00'), verbose_name="Beban Non-Op / 1x")
    laba_sebelum_pajak = models.DecimalField(max_digits=18, decimal_places=2, null=True, blank=True, verbose_name="Laba Sebelum Pajak")
    beban_pajak = models.DecimalField(max_digits=18, decimal_places=2, default=Decimal('0.00'), verbose_name="Beban Pajak")

    laba_bersih = models.DecimalField(max_digits=18, decimal_places=2, verbose_name="Laba Bersih (Konsolidasi)")
    laba_bersih_induk = models.DecimalField(
        max_digits=18, decimal_places=2, null=True, blank=True,
        verbose_name="Laba Bersih yang Dapat Diatribusikan ke Pemilik Induk",
    )
    # Asumsi: penghasilan/beban lainnya diperlakukan sebelum efek pajak.
    laba_bersih_disesuaikan = models.GeneratedField(
        expression=models.F('laba_bersih') - models.F('penghasilan_lainnya') + models.F('beban_lainnya'),
        output_field=models.DecimalField(max_digits=18, decimal_places=2),
        db_persist=True,
    )
    catatan_laba_bersih = models.TextField(blank=True, null=True, verbose_name="Analisis Laba Bersih")

    class Meta:
        verbose_name = "Laporan Laba Rugi"
        verbose_name_plural = "Laporan Laba Rugi"

    def clean(self):
        if self.laporan_keuangan_id:
            self.laporan_keuangan.pastikan_tipe('STANDAR')

    def save(self, *args, **kwargs):
        super().save(*args, **kwargs)
        RingkasanKeuangan.sinkronkan(self.laporan_keuangan)

    @property
    def laba_bersih_untuk_eps(self):
        """Gunakan laba milik pemilik induk bila tersedia (benar untuk EPS/PER/ROE)."""
        return self.laba_bersih_induk if self.laba_bersih_induk is not None else self.laba_bersih

    @property
    def laba_bersih_induk_disesuaikan(self):
        """Laba pemilik induk tanpa pos non-operasional/sekali jalan (penghasilan & beban lain-lain); dasar EPS disesuaikan."""
        hasil = laba_induk_disesuaikan(self.laba_bersih, self.laba_bersih_induk, self.penghasilan_lainnya, self.beban_lainnya)
        return None if hasil is None else Decimal(str(round(hasil, 2)))

    @property
    def ebitda(self):
        if self.penyusutan_amortisasi is None:
            return None
        return self.laba_usaha + self.penyusutan_amortisasi

    def _rasio(self, pembilang):
        return (pembilang / self.penjualan * 100) if self.penjualan else None

    @property
    def gross_margin(self):
        return self._rasio(self.penjualan - self.cogs)

    @property
    def operating_margin(self):
        return self._rasio(self.penjualan - self.cogs - self.beban_operasional)

    @property
    def net_margin(self):
        return self._rasio(self.laba_bersih)

    def __str__(self):
        return f"Laba Rugi - {self.laporan_keuangan}"


class Neraca(models.Model):
    laporan_keuangan = models.OneToOneField(LaporanKeuangan, on_delete=models.CASCADE, related_name='neraca')
    kas = models.DecimalField(max_digits=18, decimal_places=2, default=Decimal('0.00'), verbose_name="Kas & Setara Kas")
    piutang_usaha = models.DecimalField(max_digits=18, decimal_places=2, default=Decimal('0.00'), verbose_name="Piutang Usaha")
    persediaan = models.DecimalField(max_digits=18, decimal_places=2, default=Decimal('0.00'), verbose_name="Persediaan")
    aset_lancar = models.DecimalField(max_digits=18, decimal_places=2, default=Decimal('0.00'), verbose_name="Total Aset Lancar")
    aset_tetap = models.DecimalField(max_digits=18, decimal_places=2, null=True, blank=True, verbose_name="Aset Tetap (Bersih)")
    goodwill = models.DecimalField(max_digits=18, decimal_places=2, null=True, blank=True, verbose_name="Goodwill")
    total_aset = models.DecimalField(max_digits=18, decimal_places=2, verbose_name="Total Aset")
    catatan_aset = models.TextField(blank=True, null=True, verbose_name="Analisis Kualitas Aset")

    utang_jangka_pendek = models.DecimalField(max_digits=18, decimal_places=2, default=Decimal('0.00'), verbose_name="Total Liabilitas Lancar")
    liabilitas_jangka_panjang = models.DecimalField(max_digits=18, decimal_places=2, null=True, blank=True, verbose_name="Total Liabilitas Jangka Panjang")
    utang_berbunga = models.DecimalField(max_digits=18, decimal_places=2, default=Decimal('0.00'), verbose_name="Total Utang Berbunga (Bank/Obligasi)")
    total_utang = models.DecimalField(max_digits=18, decimal_places=2, verbose_name="Total Liabilitas")
    catatan_utang = models.TextField(blank=True, null=True, verbose_name="Analisis Kualitas Utang")

    jumlah_lembar_saham = models.DecimalField(
        max_digits=18, decimal_places=2, verbose_name="Jumlah Saham Beredar (lembar asli, TIDAK diskalakan)",
    )
    total_ekuitas = models.DecimalField(max_digits=18, decimal_places=2, verbose_name="Total Ekuitas (termasuk kepentingan non-pengendali)")
    ekuitas_induk = models.DecimalField(
        max_digits=18, decimal_places=2, null=True, blank=True,
        verbose_name="Ekuitas yang Dapat Diatribusikan ke Pemilik Induk",
    )
    catatan_ekuitas = models.TextField(blank=True, null=True, verbose_name="Analisis Modal / Ekuitas")

    class Meta:
        verbose_name = "Neraca"
        verbose_name_plural = "Neraca"

    def save(self, *args, **kwargs):
        super().save(*args, **kwargs)
        RingkasanKeuangan.sinkronkan(self.laporan_keuangan)

    def clean(self):
        if self.laporan_keuangan_id:
            self.laporan_keuangan.pastikan_tipe('STANDAR')
        # Validasi persamaan akuntansi (toleransi 1% karena pembulatan).
        if self.total_aset:
            selisih = abs(self.total_aset - (self.total_utang + self.total_ekuitas))
            if selisih > abs(self.total_aset) * Decimal('0.01'):
                raise ValidationError("Total aset tidak sama dengan total liabilitas + total ekuitas.")

    @property
    def _ekuitas_pemilik(self):
        return self.ekuitas_induk if self.ekuitas_induk is not None else self.total_ekuitas

    @property
    def utang_bersih(self):
        return self.utang_berbunga - self.kas

    @property
    def der(self):
        """Debt-to-equity berbasis utang berbunga."""
        return (self.utang_berbunga / self.total_ekuitas) if self.total_ekuitas else None

    @property
    def current_ratio(self):
        return (self.aset_lancar / self.utang_jangka_pendek) if self.utang_jangka_pendek else None

    @property
    def bvps(self):
        """Book value per share (Rp/lembar)."""
        if not self.jumlah_lembar_saham:
            return None
        return self._ekuitas_pemilik * self.laporan_keuangan.skala / self.jumlah_lembar_saham

    def __str__(self):
        return f"Neraca - {self.laporan_keuangan}"


class LaporanArusKas(models.Model):
    laporan_keuangan = models.OneToOneField(LaporanKeuangan, on_delete=models.CASCADE, related_name='laporan_arus_kas')
    arus_kas_operasi = models.DecimalField(max_digits=18, decimal_places=2, null=True, blank=True, verbose_name="Arus Kas Operasi (CFO)")
    arus_kas_investasi = models.DecimalField(max_digits=18, decimal_places=2, null=True, blank=True, verbose_name="Arus Kas Investasi (total)")
    capex = models.DecimalField(
        max_digits=18, decimal_places=2, null=True, blank=True,
        verbose_name="Capex (isi positif; pembelian aset tetap)",
    )
    arus_kas_pendanaan = models.DecimalField(max_digits=18, decimal_places=2, null=True, blank=True, verbose_name="Arus Kas Pendanaan")
    dividen_dibayar = models.DecimalField(max_digits=18, decimal_places=2, null=True, blank=True, verbose_name="Total Dividen Dibayarkan")

    # Diisi otomatis = CFO - Capex bila dikosongkan. Total arus kas investasi BUKAN capex.
    arus_kas_bebas = models.DecimalField(max_digits=18, decimal_places=2, null=True, blank=True, verbose_name="Arus Kas Bebas (Free Cash Flow)")
    catatan_arus_kas = models.TextField(blank=True, null=True, verbose_name="Analisis Kualitas Arus Kas")

    class Meta:
        verbose_name = "Laporan Arus Kas"
        verbose_name_plural = "Laporan Arus Kas"

    def save(self, *args, **kwargs):
        if self.arus_kas_bebas is None and self.arus_kas_operasi is not None and self.capex is not None:
            self.arus_kas_bebas = self.arus_kas_operasi - abs(self.capex)
        super().save(*args, **kwargs)
        RingkasanKeuangan.sinkronkan(self.laporan_keuangan)

    def __str__(self):
        return f"Arus Kas - {self.laporan_keuangan}"


class LaporanKeuanganBreakdown(models.Model):
    """Rincian segmen bisnis (Produk, Geografi, dll)"""
    PILIHAN_ITEM = [
        ('PENJUALAN', 'Penjualan/Pendapatan'),
        ('COGS', 'Beban Pokok Pendapatan (COGS)'),
        ('ASET', 'Aset'),
        ('LIABILITAS', 'Liabilitas'),
    ]
    PILIHAN_KATEGORI = [
        ('PRODUK', 'Berdasarkan Produk/Segmen'),
        ('GEOGRAFI', 'Berdasarkan Wilayah Geografi'),
        ('PELANGGAN', 'Berdasarkan Tipe Pelanggan'),
        ('MATA_UANG', 'Berdasarkan Mata Uang'),
        ('LAINNYA', 'Lainnya'),
    ]

    laporan_keuangan = models.ForeignKey(LaporanKeuangan, on_delete=models.CASCADE, related_name='breakdown', verbose_name='Laporan Keuangan Induk')
    item_yg_dibreakdown = models.CharField(max_length=30, choices=PILIHAN_ITEM)
    kategori = models.CharField(max_length=30, choices=PILIHAN_KATEGORI)
    nama_item = models.CharField(max_length=200, verbose_name="Nama Segmen/Item")
    kuantitas = models.DecimalField(max_digits=15, decimal_places=4, null=True, blank=True, verbose_name="Kuantitas (Volume)")
    kuantitas_satuan = models.CharField(max_length=50, null=True, blank=True, verbose_name="Satuan (Contoh: Juta Ton, Barel)")
    nominal = models.DecimalField(
        max_digits=18, decimal_places=2, null=True, blank=True, verbose_name="Nominal Total",
        help_text="Dalam mata uang & skala laporan induk (sama dengan angka laba rugi/neraca laporan itu).")
    kode_mata_uang = models.CharField(
        max_length=3, null=True, blank=True, verbose_name="Mata Uang Transaksi",
        help_text="Mata uang asli transaksi segmen ini (mis. USD, IDR, SGD). Dipakai untuk menghitung eksposur kurs. "
                  "Untuk kategori 'Mata Uang' boleh dikosongkan bila nama item sudah berupa USD/IDR.")
    negara = models.CharField(
        max_length=100, null=True, blank=True, verbose_name="Negara",
        help_text="Negara tujuan/asal segmen (mis. Tiongkok, India). Dipakai untuk peringkat negara kontributor penjualan.")
    aset_operasional = models.ForeignKey(
        'AsetOperasional', on_delete=models.SET_NULL, null=True, blank=True, related_name='breakdown',
        verbose_name="Aset Terkait", help_text="Aset (kapal, tambang, pabrik) yang menghasilkan/menanggung segmen ini.")
    notes = models.TextField(blank=True, null=True, verbose_name="Catatan Segmen")

    class Meta:
        verbose_name = "Breakdown Laporan Keuangan"
        verbose_name_plural = "Breakdown Laporan Keuangan"
        # 'kategori' ditambahkan: nama yang sama di kategori berbeda (mis. produk vs wilayah) tidak lagi bentrok.
        unique_together = ['laporan_keuangan', 'item_yg_dibreakdown', 'kategori', 'nama_item']

    @property
    def harga_rata_rata(self):
        """Dulu GeneratedField yang bisa error 'division by zero'; kini property yang aman."""
        if self.nominal is None or not self.kuantitas:
            return None
        return self.nominal / self.kuantitas

    def __str__(self):
        return f'{self.laporan_keuangan.emiten.emiten} - {self.get_item_yg_dibreakdown_display()}: {self.nama_item}'


# ==========================================
# 3. STRUKTUR KORPORASI & MANAJEMEN
# ==========================================

class BoardMember(models.Model):
    POSITION_CHOICES = [
        ('CEO', 'Direktur Utama (CEO)'),
        ('CFO', 'Direktur Keuangan (CFO)'),
        ('COO', 'Direktur Operasional (COO)'),
        ('DIR', 'Direktur'),
        ('PRESCOM', 'Komisaris Utama (President Commissioner)'),
        ('COM', 'Komisaris (Commissioner)'),
        ('INDCOM', 'Komisaris Independen'),
    ]

    emiten = models.ForeignKey(ProfilPerusahaan, on_delete=models.CASCADE, related_name='board_members', verbose_name="Perusahaan")
    nama = models.CharField(max_length=200, verbose_name="Nama Lengkap")
    posisi = models.CharField(max_length=20, choices=POSITION_CHOICES, verbose_name="Jabatan")
    mulai_menjabat = models.DateField(null=True, blank=True)
    is_aktif = models.BooleanField(default=True, verbose_name="Masih Menjabat")
    latar_belakang_dan_pengalaman = models.TextField(blank=True, null=True, verbose_name="Latar Belakang & Track Record")
    catatan_analisis = models.TextField(blank=True, default='', verbose_name="Catatan & Analisis Anda")

    class Meta:
        verbose_name = "Dewan Direksi & Komisaris"
        verbose_name_plural = "Dewan Direksi & Komisaris"
        unique_together = ['emiten', 'nama', 'posisi']

    def __str__(self):
        return f"{self.nama} - {self.get_posisi_display()} ({self.emiten.emiten})"


class Shareholder(models.Model):
    TYPE_CHOICES = [
        ('PUBLIC', 'Masyarakat (Public < 5%)'),
        ('BOARDMEMBER', 'Direksi / Komisaris'),
        ('CORPORATE', 'Korporasi / PT'),
        ('INSTITUTION', 'Institusi / Reksadana / Asuransi'),
        ('GOVERNMENT', 'Pemerintah / Negara'),
        ('INDIVIDU', 'Perorangan'),
        ('TREASURY', 'Treasury Stock'),
    ]

    emiten = models.ForeignKey(ProfilPerusahaan, on_delete=models.CASCADE, related_name='shareholders', verbose_name="Perusahaan")
    nama = models.CharField(max_length=200, verbose_name="Nama Pemegang Saham")
    tipe_pemegang_saham = models.CharField(max_length=20, choices=TYPE_CHOICES, verbose_name="Tipe Entitas")
    persentase_kepemilikan = models.DecimalField(max_digits=5, decimal_places=2, validators=PERSEN, verbose_name="Kepemilikan (%)")
    jumlah_saham = models.BigIntegerField(null=True, blank=True, verbose_name="Jumlah Saham (lembar)")
    tanggal_data = models.DateField(null=True, blank=True, verbose_name="Posisi per Tanggal")
    pengendali = models.BooleanField(default=False, verbose_name="Pengendali?")
    catatan = models.TextField(blank=True, null=True, verbose_name="Catatan")

    class Meta:
        verbose_name = "Pemegang Saham"
        verbose_name_plural = "Daftar Pemegang Saham"
        ordering = ['-tanggal_data', '-persentase_kepemilikan']
        unique_together = ['emiten', 'nama', 'tanggal_data']

    def __str__(self):
        return f"{self.nama} ({self.persentase_kepemilikan}%) - {self.emiten.emiten}"


class AnakPerusahaan(models.Model):
    """Anak Perusahaan, Entitas Asosiasi & Joint Venture"""
    JENIS_CHOICES = [
        ('ANAK', 'Anak Perusahaan'),
        ('ASOSIASI', 'Entitas Asosiasi'),
        ('JV', 'Joint Venture'),
    ]
    emiten = models.ForeignKey(ProfilPerusahaan, on_delete=models.CASCADE, related_name='anak_perusahaan', verbose_name='Perusahaan Induk')
    jenis = models.CharField(max_length=10, choices=JENIS_CHOICES, default='ANAK')
    nama = models.CharField(max_length=200, verbose_name='Nama Anak Perusahaan')
    bidang_usaha = models.CharField(max_length=200)
    lokasi = models.CharField(max_length=200)
    mata_uang = models.CharField(max_length=10, default='IDR')
    jumlah_aset = models.DecimalField(max_digits=18, decimal_places=2, verbose_name="Total Aset Anak Usaha")
    satuan = models.CharField(max_length=20, default='Miliaran')
    status_operasi = models.CharField(max_length=50, default='Komersil')
    tahun_komersil = models.IntegerField(blank=True, null=True)
    persentase_kepemilikan = models.DecimalField(max_digits=5, decimal_places=2, validators=PERSEN, verbose_name="Kepemilikan Induk (%)")
    catatan_analisis = models.TextField(blank=True, default='', verbose_name="Catatan & Analisis Anda")

    class Meta:
        verbose_name = "Anak Perusahaan"
        verbose_name_plural = "Daftar Anak Perusahaan"
        unique_together = ['emiten', 'nama']

    def __str__(self):
        return f"{self.nama} ({self.persentase_kepemilikan}%) - {self.get_jenis_display()} {self.emiten.emiten}"


# ==========================================
# 4. RIWAYAT DIVIDEN
# ==========================================

class RiwayatDividen(models.Model):
    """Untuk Dividend Yield & DDM"""
    JENIS_CHOICES = [
        ('FINAL', 'Dividen Final'),
        ('INTERIM', 'Dividen Interim'),
        ('SPECIAL', 'Dividen Khusus'),
    ]
    emiten = models.ForeignKey(ProfilPerusahaan, on_delete=models.CASCADE, related_name='riwayat_dividen')
    tahun_fiskal = models.IntegerField(verbose_name="Tahun Buku")
    jenis = models.CharField(max_length=10, choices=JENIS_CHOICES, default='FINAL')
    dividen_per_saham = models.DecimalField(max_digits=10, decimal_places=2, verbose_name="DPS (Dividen per Saham)")
    total_dividen = models.DecimalField(max_digits=20, decimal_places=2, null=True, blank=True, verbose_name="Total Dividen (Rp penuh)")
    payout_ratio = models.DecimalField(max_digits=6, decimal_places=2, null=True, blank=True, verbose_name="Payout Ratio (%)")
    tanggal_cum_date = models.DateField(verbose_name="Tanggal Cum Date", null=True, blank=True)
    tanggal_ex_date = models.DateField(verbose_name="Tanggal Ex Date", null=True, blank=True)
    tanggal_recording = models.DateField(verbose_name="Recording Date", null=True, blank=True)
    tanggal_payment = models.DateField(verbose_name="Tanggal Pembayaran", null=True, blank=True)
    yield_saat_pengumuman = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True, verbose_name="Estimasi Dividend Yield (%)")

    class Meta:
        verbose_name = "Riwayat Dividen"
        verbose_name_plural = "Riwayat Dividen"
        ordering = ['-tahun_fiskal', '-tanggal_cum_date']
        unique_together = ['emiten', 'tahun_fiskal', 'jenis', 'tanggal_cum_date']

    def __str__(self):
        return f"Dividen {self.emiten.emiten} Tahun Buku {self.tahun_fiskal} {self.jenis} (Rp {self.dividen_per_saham})"


# ==========================================
# 5. ANALISIS KUALITATIF, VALUASI & PROYEKSI
# ==========================================

class AnalisisKualitatif(TimeStampedModel):
    MOAT_CHOICES = [
        ('NONE', 'Tidak Ada (No Moat)'),
        ('NARROW', 'Sempit (Narrow Moat)'),
        ('WIDE', 'Luas (Wide Moat)'),
    ]
    emiten = models.ForeignKey(ProfilPerusahaan, on_delete=models.CASCADE, related_name='analisis_kualitatif')
    # default (bukan auto_now_add) agar bisa diedit/di-backdate lewat form update manual.
    tanggal_analisis = models.DateField(default=timezone.localdate, verbose_name="Tanggal Analisis")
    is_terbaru = models.BooleanField(default=True, verbose_name="Versi Terbaru")

    tipe_moat = models.CharField(max_length=10, choices=MOAT_CHOICES, default='NONE', verbose_name="Kekuatan Moat")
    sumber_moat = models.CharField(max_length=200, blank=True, null=True, verbose_name="Sumber Economic Moat")

    kualitas_manajemen = models.TextField(verbose_name="Kualitas Manajemen & GCG")
    tesis_investasi = models.TextField(verbose_name="Investment Thesis (The Bottom Line)")
    katalis = models.TextField(blank=True, null=True, verbose_name="Katalis Pemicu Kenaikan")
    faktor_risiko = models.TextField(verbose_name="Faktor Risiko / Worst Case")
    kondisi_tesis_gugur = models.TextField(blank=True, null=True, verbose_name="Kondisi yang Membuat Tesis Gugur (Exit Trigger)")

    class Meta:
        verbose_name = "Investment Thesis"
        verbose_name_plural = "Investment Thesis"
        ordering = ['-tanggal_analisis', '-id']
        indexes = [models.Index(fields=['emiten', '-tanggal_analisis'])]

    def save(self, *args, **kwargs):
        super().save(*args, **kwargs)
        if self.is_terbaru:
            AnalisisKualitatif.objects.filter(emiten=self.emiten).exclude(pk=self.pk).update(is_terbaru=False)

    def __str__(self):
        return f"Investment Thesis {self.emiten.emiten} - {self.tanggal_analisis}"


class LampiranAnalisisKualitatif(LampiranBase):
    analisis_kualitatif = models.ForeignKey(AnalisisKualitatif, on_delete=models.CASCADE, related_name='lampiran')

    class Meta:
        verbose_name = "Lampiran Investment Thesis"
        verbose_name_plural = "Lampiran Investment Thesis"


class ProyeksiLabaRugi(TimeStampedModel):
    SKENARIO_CHOICES = [('BEAR', 'Bear Case'), ('BASE', 'Base Case'), ('BULL', 'Bull Case')]

    laporan_historis = models.ForeignKey(LaporanKeuangan, on_delete=models.CASCADE, related_name='proyeksi_laba_rugi')
    tahun_proyeksi = models.IntegerField(verbose_name='Tahun Proyeksi')
    skenario = models.CharField(max_length=5, choices=SKENARIO_CHOICES, default='BASE')

    asumsi_penjualan = models.DecimalField(max_digits=18, decimal_places=2, verbose_name='Proyeksi Pendapatan Total (penjualan / pendapatan operasional)')
    alasan_penjualan = models.TextField(verbose_name='Asumsi & Alasan Penjualan')

    # COGS opsional: bank/asuransi/pembiayaan tidak punya COGS (laba kotor otomatis NULL).
    asumsi_cogs = models.DecimalField(max_digits=18, decimal_places=2, null=True, blank=True, verbose_name="Proyeksi COGS (kosongkan bila tidak relevan)")
    alasan_cogs = models.TextField(blank=True, verbose_name="Asumsi & Alasan COGS")

    proyeksi_laba_kotor = models.GeneratedField(
        expression=models.F('asumsi_penjualan') - models.F('asumsi_cogs'),
        output_field=models.DecimalField(max_digits=18, decimal_places=2),
        db_persist=True,
    )

    asumsi_laba_bersih = models.DecimalField(max_digits=18, decimal_places=2, verbose_name="Proyeksi Laba Bersih")
    alasan_laba_bersih = models.TextField(verbose_name="Asumsi & Alasan Laba Bersih")
    proyeksi_eps = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True, verbose_name="Proyeksi EPS (Rp)")

    class Meta:
        verbose_name = "Proyeksi Laba Rugi"
        verbose_name_plural = "Proyeksi Laba Rugi"
        ordering = ['-tahun_proyeksi', 'skenario']
        unique_together = ['laporan_historis', 'tahun_proyeksi', 'skenario']

    def clean(self):
        if self.laporan_historis_id and self.tahun_proyeksi < self.laporan_historis.tahun:
            raise ValidationError("Tahun proyeksi tidak boleh lebih awal dari tahun laporan historis.")

    @property
    def pertumbuhan_penjualan(self):
        """% pertumbuhan vs penjualan laporan historis (hati-hati bila historis bukan full year)."""
        try:
            dasar = self.laporan_historis.ringkasan.pendapatan_total
        except ObjectDoesNotExist:
            return None
        return ((self.asumsi_penjualan - dasar) / dasar * 100) if dasar else None

    def __str__(self):
        return f"Proyeksi {self.laporan_historis.emiten.emiten} - {self.tahun_proyeksi} ({self.skenario})"


class Valuasi(TimeStampedModel):
    class MetodeValuasi(models.TextChoices):
        DCF = 'DCF', 'Discounted Cash Flow'
        DDM = 'DDM', 'Dividend Discount Model'
        RELATIVE_PE = 'RELATIVE_PE', 'Relative P/E Multiple'
        RELATIVE_PBV = 'RELATIVE_PBV', 'Relative P/BV Multiple'
        GRAHAM = 'GRAHAM', 'Benjamin Graham Formula'
        PETER_LYNCH = 'PETER_LYNCH', 'Peter Lynch Fair Value'
        EV_EBITDA = 'EV_EBITDA', 'EV/EBITDA Multiple'
        JUSTIFIED_PBV = 'JUSTIFIED_PBV', 'Justified P/BV (berbasis ROE) - cocok untuk bank'
        RNAV = 'RNAV', 'Revalued Net Asset Value - cocok untuk properti'
        SOTP = 'SOTP', 'Sum of the Parts'

    emiten = models.ForeignKey(ProfilPerusahaan, on_delete=models.CASCADE, related_name='riwayat_valuasi')
    tanggal_valuasi = models.DateField(default=timezone.localdate)
    nama_skenario = models.CharField(max_length=100, help_text="Contoh: Base Case 2026, Bull Case")
    metode = models.CharField(max_length=20, choices=MetodeValuasi.choices, verbose_name="Metode Valuasi")
    laporan_dasar = models.ForeignKey(
        LaporanKeuangan, on_delete=models.SET_NULL, null=True, blank=True,
        related_name='valuasi', verbose_name="Laporan Keuangan Dasar",
    )
    proyeksi = models.ForeignKey(
        ProyeksiLabaRugi, on_delete=models.SET_NULL, null=True, blank=True,
        related_name='valuasi', verbose_name="Proyeksi yang Dipakai",
    )

    nilai_intrinsik = models.DecimalField(max_digits=18, decimal_places=2, verbose_name="Nilai Intrinsik (Rp/lembar)")
    harga_pasar_saat_ini = models.DecimalField(max_digits=18, decimal_places=2, verbose_name="Harga Pasar (Rp)")
    margin_of_safety = models.DecimalField(max_digits=7, decimal_places=2, blank=True, null=True, verbose_name="Margin of Safety (%)")
    margin_of_safety_target = models.DecimalField(
        max_digits=5, decimal_places=2, default=Decimal('25.00'), verbose_name="Target Margin of Safety (%)",
    )

    asumsi_kunci = models.JSONField(blank=True, null=True, help_text="Format JSON asumsi kalkulasi (WACC, Growth, dll)")
    catatan = models.TextField(blank=True, null=True, verbose_name="Catatan Valuasi")
    is_aktif = models.BooleanField(default=True, verbose_name="Valuasi Berlaku")

    class Meta:
        verbose_name = "Valuasi"
        verbose_name_plural = "Riwayat Valuasi"
        ordering = ['-tanggal_valuasi', '-id']
        indexes = [models.Index(fields=['emiten', '-tanggal_valuasi'])]

    @property
    def harga_beli_ideal(self):
        """Harga maksimal beli agar memenuhi target margin of safety."""
        return self.nilai_intrinsik * (Decimal('1') - self.margin_of_safety_target / Decimal('100'))

    @property
    def upside(self):
        """Potensi kenaikan (%) dari harga pasar ke nilai intrinsik."""
        if not self.harga_pasar_saat_ini:
            return None
        return (self.nilai_intrinsik - self.harga_pasar_saat_ini) / self.harga_pasar_saat_ini * Decimal('100')

    def save(self, *args, **kwargs):
        if self.nilai_intrinsik and self.nilai_intrinsik > Decimal('0') and self.harga_pasar_saat_ini is not None:
            self.margin_of_safety = (self.nilai_intrinsik - self.harga_pasar_saat_ini) / self.nilai_intrinsik * Decimal('100')
        else:
            self.margin_of_safety = None
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.emiten.emiten} - {self.get_metode_display()} ({self.nama_skenario})"


# ==========================================
# 6. ANALISIS TEKNIKAL & BANDARMOLOGI
# ==========================================

TREND_CHOICES = [('UPTREND', 'Uptrend'), ('SIDEWAYS', 'Sideways'), ('DOWNTREND', 'Downtrend')]


class AnalisisTeknikal(TimeStampedModel):
    TIMEFRAME_CHOICES = [('D', 'Harian'), ('W', 'Mingguan'), ('M', 'Bulanan')]
    STATUS_CHOICES = [
        ('RENCANA', 'Rencana (Belum Entry)'),
        ('ENTRY', 'Sudah Entry'),
        ('TP', 'Target Profit Tercapai'),
        ('SL', 'Kena Stop Loss'),
        ('BATAL', 'Dibatalkan'),
    ]

    emiten = models.ForeignKey(ProfilPerusahaan, on_delete=models.CASCADE, related_name='analisis_teknikal')
    tanggal_analisis = models.DateField(default=timezone.localdate)
    timeframe = models.CharField(max_length=1, choices=TIMEFRAME_CHOICES, default='D')
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default='RENCANA')
    harga_saat_analisis = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    trend_mayor = models.CharField(max_length=15, choices=TREND_CHOICES, default='SIDEWAYS')
    trend_minor = models.CharField(max_length=15, choices=TREND_CHOICES, default='SIDEWAYS')
    indikator_catatan = models.TextField(blank=True, null=True, verbose_name="Catatan Indikator (RSI, MACD, MA)")

    support_area = models.CharField(max_length=100, verbose_name="Area Support")
    resistance_area = models.CharField(max_length=100, verbose_name="Area Resistance")
    support_harga = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True, verbose_name="Support Utama (angka)")
    resistance_harga = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True, verbose_name="Resistance Utama (angka)")
    area_entry = models.DecimalField(max_digits=10, decimal_places=2, verbose_name="Target Harga Beli (Entry)")
    target_profit = models.DecimalField(max_digits=10, decimal_places=2, verbose_name="Target Profit (TP)")
    stop_loss = models.DecimalField(max_digits=10, decimal_places=2, verbose_name="Stop Loss (SL)")

    risk_reward_ratio = models.DecimalField(max_digits=6, decimal_places=2, blank=True, null=True, verbose_name="Risk/Reward Ratio")
    gambar_grafik = models.ImageField(upload_to='grafik_teknikal/', blank=True, null=True)

    class Meta:
        verbose_name = "Analisis Teknikal"
        verbose_name_plural = "Analisis Teknikal"
        ordering = ['-tanggal_analisis', '-id']
        indexes = [models.Index(fields=['emiten', '-tanggal_analisis'])]

    def clean(self):
        if self.stop_loss and self.area_entry and self.target_profit:
            if not (self.stop_loss < self.area_entry < self.target_profit):
                raise ValidationError("Harus berlaku: Stop Loss < Entry < Target Profit.")

    def save(self, *args, **kwargs):
        if self.area_entry and self.target_profit and self.stop_loss and (self.area_entry - self.stop_loss) > Decimal('0'):
            self.risk_reward_ratio = (self.target_profit - self.area_entry) / (self.area_entry - self.stop_loss)
        else:
            self.risk_reward_ratio = None
        super().save(*args, **kwargs)

    def __str__(self):
        return f"Teknikal {self.emiten.emiten} - {self.tanggal_analisis}"


class AnalisisBandarmologi(TimeStampedModel):
    emiten = models.ForeignKey(ProfilPerusahaan, on_delete=models.CASCADE, related_name='analisis_bandarmologi')
    tanggal_analisis = models.DateField(default=timezone.localdate)
    fase_bandar = models.CharField(
        max_length=20,
        choices=[('AKUMULASI', 'Akumulasi'), ('MARKUP', 'Mark-Up'), ('DISTRIBUSI', 'Distribusi'), ('MARKDOWN', 'Mark-Down')],
        verbose_name="Fase Wyckoff",
    )
    status_asing = models.CharField(
        max_length=20,
        choices=[('NET_BUY', 'Asing Net Buy'), ('NET_SELL', 'Asing Net Sell'), ('NEUTRAL', 'Netral')],
        default='NEUTRAL',
    )
    net_asing_nilai = models.DecimalField(max_digits=20, decimal_places=2, null=True, blank=True, verbose_name="Net Foreign pada Rentang (Rp)")
    rentang_waktu_broksum = models.CharField(max_length=50, verbose_name="Rentang Data Broksum")
    broksum_mulai = models.DateField(null=True, blank=True, verbose_name="Broksum Dari")
    broksum_selesai = models.DateField(null=True, blank=True, verbose_name="Broksum Sampai")
    top_buyer = models.CharField(max_length=100, verbose_name="Top 3 Broker Akumulasi")
    top_seller = models.CharField(max_length=100, verbose_name="Top 3 Broker Distribusi")
    kategori_broksum = models.CharField(
        max_length=50,
        choices=[('BIG_ACC', 'Big Accumulation'), ('NORMAL_ACC', 'Normal Accumulation'), ('NEUTRAL', 'Neutral'),
                 ('NORMAL_DIST', 'Normal Distribution'), ('BIG_DIST', 'Big Distribution')],
        default='NEUTRAL',
    )
    kesimpulan = models.TextField(verbose_name="Kesimpulan Bandarmologi")

    class Meta:
        verbose_name = "Analisis Bandarmologi"
        verbose_name_plural = "Analisis Bandarmologi"
        ordering = ['-tanggal_analisis', '-id']
        indexes = [models.Index(fields=['emiten', '-tanggal_analisis'])]

    def __str__(self):
        return f"Bandarmologi {self.emiten.emiten} - {self.tanggal_analisis}"


# ==========================================
# 7. MAKRO & SEKTORAL
# ==========================================

class PeristiwaMakro(TimeStampedModel):
    KATEGORI_CHOICES = [
        ('MONETER', 'Kebijakan Moneter & Fiskal'),
        ('GEOPOLITIK', 'Geopolitik & Perang'),
        ('KOMODITAS', 'Siklus Komoditas'),
        ('REGULASI', 'Regulasi & Hukum'),
        ('LAINNYA', 'Lainnya (Cuaca, Pandemi, dll)'),
    ]
    HORIZON_CHOICES = [
        ('SHORT', 'Jangka Pendek (< 6 Bulan)'),
        ('MEDIUM', 'Jangka Menengah (6 Bulan - 2 Tahun)'),
        ('LONG', 'Jangka Panjang (> 2 Tahun)'),
    ]
    STATUS_CHOICES = [('AKTIF', 'Masih Berlangsung'), ('SELESAI', 'Sudah Selesai / Tidak Relevan')]
    DAMPAK_CHOICES = [('LOW', 'Rendah'), ('MEDIUM', 'Sedang'), ('HIGH', 'Tinggi')]

    judul_peristiwa = models.CharField(max_length=200, verbose_name="Peristiwa (Event)")
    tanggal_peristiwa = models.DateField(default=timezone.localdate)
    kategori = models.CharField(max_length=20, choices=KATEGORI_CHOICES)
    horizon_waktu = models.CharField(max_length=15, choices=HORIZON_CHOICES, default='MEDIUM')
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default='AKTIF')
    tingkat_dampak = models.CharField(max_length=6, choices=DAMPAK_CHOICES, default='MEDIUM')
    narasi_utama = models.TextField(verbose_name="Narasi Peristiwa")
    dampak_level_1 = models.TextField(verbose_name="Dampak Global / Makro")
    dampak_level_2 = models.TextField(verbose_name="Dampak Domestik / Pasar Indonesia")
    dampak_level_3 = models.TextField(verbose_name="Dampak Bisnis Riil Sektoral")

    sektor_diuntungkan = models.ManyToManyField(KlasifikasiIndustri, related_name='makro_diuntungkan', blank=True)
    sektor_dirugikan = models.ManyToManyField(KlasifikasiIndustri, related_name='makro_dirugikan', blank=True)
    emiten_terkait = models.ManyToManyField(ProfilPerusahaan, related_name='peristiwa_makro', blank=True)
    url_sumber = models.URLField(max_length=500, blank=True, null=True)
    gambar_grafik = models.ImageField(upload_to='gambar_makro/', blank=True, null=True)

    class Meta:
        verbose_name = "Peristiwa Makro"
        verbose_name_plural = "Peristiwa Makro"
        ordering = ['-tanggal_peristiwa', '-id']

    def __str__(self):
        return self.judul_peristiwa


class AnalisisSektor(TimeStampedModel):
    SIKLUS_CHOICES = [
        ('EARLY', 'Early Cycle (Pemulihan / Bottom)'),
        ('MID', 'Mid Cycle (Ekspansi / Tumbuh Normal)'),
        ('LATE', 'Late Cycle (Puncak / Jenuh)'),
        ('RECESSION', 'Recession (Resesi / Downtrend)'),
    ]
    OUTLOOK_CHOICES = [('OVERWEIGHT', 'Overweight'), ('NEUTRAL', 'Netral'), ('UNDERWEIGHT', 'Underweight')]

    nama_sektor = models.CharField(max_length=150, verbose_name="Nama Tema / Sektor")
    klasifikasi_idx = models.ManyToManyField(KlasifikasiIndustri, related_name='analisis_sektor', blank=True)
    tanggal_analisis = models.DateField(default=timezone.localdate)
    fase_siklus = models.CharField(max_length=20, choices=SIKLUS_CHOICES, default='MID')
    outlook = models.CharField(max_length=12, choices=OUTLOOK_CHOICES, default='NEUTRAL')
    peristiwa_makro = models.ManyToManyField(PeristiwaMakro, related_name='analisis_sektor', blank=True)

    katalis_positif = models.TextField(verbose_name="Katalis Positif (Tailwinds)")
    katalis_negatif = models.TextField(verbose_name="Katalis Negatif (Headwinds)")
    kesimpulan = models.TextField(verbose_name="Kesimpulan & Outlook Sektor")
    top_picks = models.ManyToManyField(ProfilPerusahaan, related_name='rekomendasi_sektor', blank=True, verbose_name="Saham Pilihan (Top Picks)")

    class Meta:
        verbose_name = "Analisis Sektor"
        verbose_name_plural = "Analisis Sektor"
        ordering = ['-tanggal_analisis', '-id']

    def __str__(self):
        return f"Sektor {self.nama_sektor} - {self.get_fase_siklus_display()}"


class LampiranAnalisisSektor(LampiranBase):
    analisis_sektor = models.ForeignKey(AnalisisSektor, on_delete=models.CASCADE, related_name='lampiran')

    class Meta:
        verbose_name = "Lampiran Analisis Sektor"
        verbose_name_plural = "Lampiran Analisis Sektor"


# ==========================================
# 8. ASET OPERASIONAL & KEJADIAN PERUSAHAAN (TIMELINE)
# ==========================================

class AsetOperasional(TimeStampedModel):
    """Aset fisik/bisnis yang menjadi inti bisnis emiten: tambang, land bank, pabrik, kebun, proyek, dll.
    Angka kuantitatifnya (cadangan, kapasitas, luas, harga) disimpan di MetrikAset agar punya riwayat waktu."""
    JENIS_CHOICES = [
        ('TAMBANG', 'Tambang'),
        ('LAND_BANK', 'Land Bank / Lahan'),
        ('PABRIK', 'Pabrik / Smelter'),
        ('KEBUN', 'Perkebunan'),
        ('PROYEK_PROPERTI', 'Proyek Properti'),
        ('PEMBANGKIT', 'Pembangkit Listrik'),
        ('INFRASTRUKTUR', 'Pelabuhan / Infrastruktur'),
        ('JARINGAN', 'Jaringan / Outlet / Gerai'),
        ('PROPERTI_INVESTASI', 'Properti Investasi (mal, hotel, gedung)'),
        ('RUMAH_SAKIT', 'Rumah Sakit / Fasilitas Kesehatan'),
        ('MENARA_TELKO', 'Menara / Jaringan Telekomunikasi'),
        ('ARMADA', 'Armada (kendaraan, kapal, pesawat)'),
        ('LAINNYA', 'Lainnya'),
    ]
    STATUS_CHOICES = [
        ('EKSPLORASI', 'Eksplorasi / Pengembangan'),
        ('KONSTRUKSI', 'Dalam Konstruksi'),
        ('BEROPERASI', 'Beroperasi'),
        ('TERHENTI', 'Terhenti Sementara'),
        ('DITUTUP', 'Ditutup'),
        ('DIJUAL', 'Dijual / Dilepas'),
    ]

    emiten = models.ForeignKey(ProfilPerusahaan, on_delete=models.CASCADE, related_name='aset_operasional')
    anak_perusahaan = models.ForeignKey(
        AnakPerusahaan, on_delete=models.SET_NULL, null=True, blank=True,
        related_name='aset_operasional', verbose_name="Dimiliki Lewat Anak Usaha",
    )
    nama = models.CharField(max_length=200, verbose_name="Nama Aset (Contoh: Tambang Pomalaa)")
    jenis = models.CharField(max_length=20, choices=JENIS_CHOICES)
    komoditas = models.CharField(max_length=100, blank=True, verbose_name="Komoditas / Produk Utama")
    lokasi = models.CharField(max_length=200, blank=True)
    latitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    longitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    kepemilikan_persen = models.DecimalField(
        max_digits=5, decimal_places=2, null=True, blank=True, validators=PERSEN,
        verbose_name="Porsi Kepemilikan Emiten (%)",
    )
    status = models.CharField(max_length=15, choices=STATUS_CHOICES, default='BEROPERASI')
    tahun_mulai_operasi = models.IntegerField(null=True, blank=True)
    deskripsi = models.TextField(blank=True, verbose_name="Deskripsi & Peran Aset bagi Bisnis")

    # Faktor konversi ke satuan dasar (ton, m2) untuk perhitungan turunan.
    _KELUARGA_TON = {'TON': 1, 'RIBU_TON': 1_000, 'JUTA_TON': 1_000_000,
                     'TON_TH': 1, 'RIBU_TON_TH': 1_000, 'JUTA_TON_TH': 1_000_000}
    _KELUARGA_LUAS = {'M2': 1, 'HA': 10_000}

    class Meta:
        verbose_name = "Aset Operasional"
        verbose_name_plural = "Aset Operasional"
        ordering = ['emiten__emiten', 'jenis', 'nama']
        unique_together = ['emiten', 'nama']

    def metrik_terbaru(self, jenis_metrik, klasifikasi=None):
        qs = self.metrik.filter(jenis_metrik=jenis_metrik)
        if klasifikasi:
            qs = qs.filter(klasifikasi=klasifikasi)
        return qs.order_by('-tanggal_data', '-id').first()

    def umur_cadangan_tahun(self, klasifikasi=None):
        """Cadangan terbaru / kapasitas produksi terbaru (tahun). None bila satuan tidak kompatibel."""
        cad = self.metrik_terbaru('CADANGAN', klasifikasi)
        kap = self.metrik_terbaru('KAPASITAS_PRODUKSI')
        if not cad or not kap or not kap.nilai:
            return None
        f_cad = self._KELUARGA_TON.get(cad.satuan)
        f_kap = self._KELUARGA_TON.get(kap.satuan)
        if f_cad is None or f_kap is None:
            return None
        return (cad.nilai * f_cad) / (kap.nilai * f_kap)

    @property
    def estimasi_nilai_lahan_rp(self):
        """Luas lahan terbaru x harga pasar terbaru (Rp/m2) = estimasi nilai pasar land bank (Rp penuh)."""
        luas = self.metrik_terbaru('LUAS_LAHAN')
        harga = self.metrik_terbaru('HARGA_PASAR_LAHAN')
        if not luas or not harga or harga.satuan != 'RP_M2':
            return None
        f_luas = self._KELUARGA_LUAS.get(luas.satuan)
        if f_luas is None:
            return None
        return luas.nilai * f_luas * harga.nilai

    def __str__(self):
        return f"{self.emiten.emiten} - {self.nama} ({self.get_jenis_display()})"


class MetrikAset(TimeStampedModel):
    """Data kuantitatif aset yang berubah seiring waktu (cadangan, kapasitas, luas lahan, harga lahan, dll).
    Satu baris = satu angka pada satu tanggal, sehingga revisi cadangan atau kenaikan harga lahan punya riwayat."""
    JENIS_METRIK_CHOICES = [
        ('CADANGAN', 'Cadangan (Reserves)'),
        ('SUMBER_DAYA', 'Sumber Daya (Resources)'),
        ('KAPASITAS_PRODUKSI', 'Kapasitas Produksi per Tahun'),
        ('PRODUKSI_AKTUAL', 'Produksi Aktual'),
        ('KADAR', 'Kadar / Kualitas (mis. % Ni, kkal)'),
        ('LUAS_LAHAN', 'Luas Lahan'),
        ('HARGA_PASAR_LAHAN', 'Harga Pasar Lahan'),
        ('NILAI_BUKU', 'Nilai Buku Aset'),
        ('JUMLAH_FASILITAS', 'Jumlah Fasilitas (gerai, pabrik, menara, armada)'),
        ('KAPASITAS_TERPASANG', 'Kapasitas Terpasang (MW, tempat tidur, kamar)'),
        ('UTILISASI', 'Utilisasi / Okupansi (%)'),
        ('MASA_KONSESI', 'Sisa Masa Konsesi (tahun)'),
        ('LAINNYA', 'Lainnya (jelaskan di catatan)'),
    ]
    KLASIFIKASI_CHOICES = [
        ('PROVEN', 'Proven'),
        ('PROBABLE', 'Probable'),
        ('MEASURED', 'Measured'),
        ('INDICATED', 'Indicated'),
        ('INFERRED', 'Inferred'),
    ]
    SATUAN_CHOICES = [
        ('TON', 'Ton'), ('RIBU_TON', 'Ribu Ton'), ('JUTA_TON', 'Juta Ton'),
        ('TON_TH', 'Ton / Tahun'), ('RIBU_TON_TH', 'Ribu Ton / Tahun'), ('JUTA_TON_TH', 'Juta Ton / Tahun'),
        ('OZ', 'Troy Ounce'), ('OZ_TH', 'Troy Ounce / Tahun'),
        ('HA', 'Hektar'), ('M2', 'Meter Persegi'),
        ('RP_M2', 'Rp per m²'),
        ('JUTA_RP', 'Juta Rp'), ('MILIAR_RP', 'Miliar Rp'),
        ('PERSEN', 'Persen'),
        ('UNIT', 'Unit'), ('GERAI', 'Gerai'), ('MW', 'Megawatt (MW)'), ('GWH', 'Gigawatt-jam (GWh)'),
        ('BED', 'Tempat Tidur'), ('KAMAR', 'Kamar'), ('TAHUN', 'Tahun'),
        ('LAINNYA', 'Lainnya (lihat catatan)'),
    ]
    SUMBER_CHOICES = [
        ('LAPORAN_RESMI', 'Laporan Tahunan / Prospektus / Keterbukaan Informasi'),
        ('PAPARAN_PUBLIK', 'Paparan Publik / Presentasi Perusahaan'),
        ('LAPORAN_AHLI', 'Laporan Kompeten (JORC / KCMI / Appraisal)'),
        ('BERITA', 'Berita / Media'),
        ('ESTIMASI_SENDIRI', 'Estimasi Sendiri'),
    ]

    aset = models.ForeignKey(AsetOperasional, on_delete=models.CASCADE, related_name='metrik')
    jenis_metrik = models.CharField(max_length=20, choices=JENIS_METRIK_CHOICES)
    klasifikasi = models.CharField(
        max_length=10, choices=KLASIFIKASI_CHOICES, blank=True,
        verbose_name="Klasifikasi (khusus cadangan / sumber daya)",
    )
    nilai = models.DecimalField(max_digits=24, decimal_places=4)
    satuan = models.CharField(max_length=15, choices=SATUAN_CHOICES)
    tanggal_data = models.DateField(default=timezone.localdate, verbose_name="Data Per Tanggal")
    sumber_tipe = models.CharField(max_length=20, choices=SUMBER_CHOICES, default='LAPORAN_RESMI')
    url_sumber = models.URLField(max_length=500, blank=True, null=True)
    catatan = models.TextField(blank=True)

    class Meta:
        verbose_name = "Metrik Aset"
        verbose_name_plural = "Metrik Aset"
        ordering = ['-tanggal_data', '-id']
        indexes = [models.Index(fields=['aset', 'jenis_metrik', '-tanggal_data'])]

    def __str__(self):
        return f"{self.aset.nama} - {self.get_jenis_metrik_display()}: {self.nilai} {self.satuan}"


class KejadianPerusahaan(TimeStampedModel):
    """Timeline peristiwa di level perusahaan: banjir tambang, shutdown smelter, akuisisi, perizinan, sengketa, dll."""
    KATEGORI_CHOICES = [
        ('OPERASIONAL', 'Operasional (gangguan, shutdown, perawatan)'),
        ('BENCANA', 'Bencana / Force Majeure'),
        ('EKSPANSI', 'Ekspansi / Proyek Baru'),
        ('AKSI_KORPORASI', 'Aksi Korporasi (akuisisi, rights issue, buyback, split)'),
        ('PENDANAAN', 'Pendanaan & Utang'),
        ('REGULASI', 'Regulasi & Perizinan'),
        ('HUKUM', 'Hukum & Sengketa'),
        ('MANAJEMEN', 'Perubahan Manajemen / Pemegang Saham'),
        ('KONTRAK', 'Kontrak / Pelanggan Besar'),
        ('LAINNYA', 'Lainnya'),
    ]
    STATUS_CHOICES = [
        ('DIRENCANAKAN', 'Direncanakan / Akan Terjadi'),
        ('BERLANGSUNG', 'Sedang Berlangsung / Dalam Pemulihan'),
        ('SELESAI', 'Selesai'),
        ('BATAL', 'Dibatalkan'),
    ]
    ARAH_DAMPAK_CHOICES = [
        ('POSITIF', 'Positif'), ('NEGATIF', 'Negatif'), ('NETRAL', 'Netral'), ('BELUM_JELAS', 'Belum Jelas'),
    ]
    TINGKAT_CHOICES = [('LOW', 'Rendah'), ('MEDIUM', 'Sedang'), ('HIGH', 'Tinggi')]
    PRESISI_CHOICES = [('HARI', 'Tanggal Pasti'), ('BULAN', 'Perkiraan Bulan'), ('TAHUN', 'Perkiraan Tahun')]
    SUMBER_CHOICES = MetrikAset.SUMBER_CHOICES

    emiten = models.ForeignKey(ProfilPerusahaan, on_delete=models.CASCADE, related_name='kejadian')
    aset = models.ForeignKey(
        AsetOperasional, on_delete=models.SET_NULL, null=True, blank=True,
        related_name='kejadian', verbose_name="Aset Terkait (opsional)",
    )
    judul = models.CharField(max_length=250, verbose_name="Judul Kejadian")
    kategori = models.CharField(max_length=20, choices=KATEGORI_CHOICES)
    status = models.CharField(max_length=15, choices=STATUS_CHOICES, default='BERLANGSUNG')
    arah_dampak = models.CharField(max_length=12, choices=ARAH_DAMPAK_CHOICES, default='BELUM_JELAS')
    tingkat_dampak = models.CharField(max_length=6, choices=TINGKAT_CHOICES, default='MEDIUM')

    tanggal_mulai = models.DateField(verbose_name="Tanggal Kejadian / Mulai")
    tanggal_selesai_estimasi = models.DateField(null=True, blank=True, verbose_name="Estimasi Selesai / Pulih / Beroperasi Lagi")
    presisi_estimasi = models.CharField(
        max_length=6, choices=PRESISI_CHOICES, default='BULAN',
        verbose_name="Presisi Estimasi (isi tanggal akhir periodenya bila hanya perkiraan bulan/tahun)",
    )
    tanggal_selesai_aktual = models.DateField(null=True, blank=True)

    ringkasan = models.TextField(verbose_name="Apa yang Terjadi")
    dampak_operasional = models.TextField(blank=True, verbose_name="Dampak ke Operasional (produksi, penjualan, dll)")
    dampak_finansial = models.TextField(blank=True, verbose_name="Dampak ke Keuangan (laba, arus kas, utang)")
    laporan_terdampak = models.ManyToManyField(
        LaporanKeuangan, blank=True, related_name='kejadian_terkait',
        verbose_name="Periode Laporan yang Terdampak",
    )
    sumber_tipe = models.CharField(max_length=20, choices=SUMBER_CHOICES, default='LAPORAN_RESMI')
    url_sumber = models.URLField(max_length=500, blank=True, null=True)

    class Meta:
        verbose_name = "Kejadian Perusahaan"
        verbose_name_plural = "Kejadian Perusahaan (Timeline)"
        ordering = ['-tanggal_mulai', '-id']
        indexes = [models.Index(fields=['emiten', '-tanggal_mulai'])]

    def clean(self):
        if self.tanggal_mulai:
            for nama in ('tanggal_selesai_estimasi', 'tanggal_selesai_aktual'):
                nilai = getattr(self, nama)
                if nilai and nilai < self.tanggal_mulai:
                    raise ValidationError(f"{nama} tidak boleh lebih awal dari tanggal mulai.")

    @property
    def terlambat(self):
        """True bila estimasi sudah lewat tetapi kejadian belum selesai (estimasi manajemen meleset)."""
        return bool(
            self.tanggal_selesai_estimasi
            and not self.tanggal_selesai_aktual
            and self.status in ('DIRENCANAKAN', 'BERLANGSUNG')
            and self.tanggal_selesai_estimasi < timezone.localdate()
        )

    @property
    def durasi_hari(self):
        akhir = self.tanggal_selesai_aktual or timezone.localdate()
        return (akhir - self.tanggal_mulai).days if self.tanggal_mulai else None

    def __str__(self):
        return f"{self.emiten.emiten} - {self.judul} ({self.tanggal_mulai})"


class PembaruanKejadian(TimeStampedModel):
    """Log perkembangan sebuah kejadian. Estimasi pemulihan sering mundur, jadi tiap revisi dicatat.
    Pembaruan TERBARU otomatis menyinkronkan estimasi dan status pada KejadianPerusahaan."""
    kejadian = models.ForeignKey(KejadianPerusahaan, on_delete=models.CASCADE, related_name='pembaruan')
    tanggal = models.DateField(default=timezone.localdate)
    catatan = models.TextField(verbose_name="Perkembangan Terbaru")
    estimasi_selesai_baru = models.DateField(null=True, blank=True)
    status_baru = models.CharField(max_length=15, choices=KejadianPerusahaan.STATUS_CHOICES, blank=True)
    url_sumber = models.URLField(max_length=500, blank=True, null=True)

    class Meta:
        verbose_name = "Pembaruan Kejadian"
        verbose_name_plural = "Pembaruan Kejadian"
        ordering = ['-tanggal', '-id']

    def save(self, *args, **kwargs):
        super().save(*args, **kwargs)
        # Jangan timpa data parent bila ada pembaruan yang lebih baru (mis. input susulan / backdate).
        if self.kejadian.pembaruan.filter(tanggal__gt=self.tanggal).exists():
            return
        k = self.kejadian
        fields = []
        if self.estimasi_selesai_baru:
            k.tanggal_selesai_estimasi = self.estimasi_selesai_baru
            fields.append('tanggal_selesai_estimasi')
        if self.status_baru:
            k.status = self.status_baru
            fields.append('status')
            if self.status_baru == 'SELESAI' and not k.tanggal_selesai_aktual:
                k.tanggal_selesai_aktual = self.tanggal
                fields.append('tanggal_selesai_aktual')
        if fields:
            k.save(update_fields=fields + ['updated_at'])

    def __str__(self):
        return f"Update {self.kejadian.judul} - {self.tanggal}"


# ==========================================================================
# 9. LAYER GENERIK (LINTAS SEKTOR)
# --------------------------------------------------------------------------
# Semua emiten, apa pun sektornya, dinormalisasi ke bentuk yang SAMA sehingga bisa dibandingkan
# langsung: RingkasanKeuangan (angka keuangan inti) dan DefinisiKPI/NilaiKPI (indikator sektoral).
# Layer spesifik (bagian 10, dan LaporanLabaRugi/Neraca untuk emiten non-keuangan) mengisi
# RingkasanKeuangan secara otomatis saat disimpan.
# ==========================================================================

class RingkasanKeuangan(TimeStampedModel):
    """Angka keuangan inti yang dinormalisasi. Semantik per tipe emiten:
    - STANDAR    : pendapatan_total = penjualan
    - PERBANKAN  : pendapatan_total = pendapatan bunga bersih + pendapatan non-bunga
    - ASURANSI   : pendapatan_total = premi neto + hasil investasi
    - PEMBIAYAAN : pendapatan_total = pendapatan pembiayaan
    Satuan angka mengikuti LaporanKeuangan.skala (jumlah_lembar_saham selalu lembar asli)."""
    SUMBER_CHOICES = [
        ('AUTO', 'Otomatis dari laporan spesifik'),
        ('MANUAL', 'Diisi / diedit manual (tidak ditimpa otomatis)'),
    ]
    laporan_keuangan = models.OneToOneField(LaporanKeuangan, on_delete=models.CASCADE, related_name='ringkasan')
    pendapatan_total = models.DecimalField(max_digits=18, decimal_places=2, null=True, blank=True)
    laba_sebelum_pajak = models.DecimalField(max_digits=18, decimal_places=2, null=True, blank=True)
    laba_bersih = models.DecimalField(max_digits=18, decimal_places=2, null=True, blank=True, verbose_name="Laba Bersih (konsolidasi)")
    laba_bersih_induk = models.DecimalField(max_digits=18, decimal_places=2, null=True, blank=True, verbose_name="Laba Bersih Pemilik Induk")
    total_aset = models.DecimalField(max_digits=18, decimal_places=2, null=True, blank=True)
    total_liabilitas = models.DecimalField(max_digits=18, decimal_places=2, null=True, blank=True)
    total_ekuitas_induk = models.DecimalField(max_digits=18, decimal_places=2, null=True, blank=True, verbose_name="Ekuitas Pemilik Induk")
    arus_kas_operasi = models.DecimalField(max_digits=18, decimal_places=2, null=True, blank=True)
    jumlah_lembar_saham = models.DecimalField(max_digits=18, decimal_places=2, null=True, blank=True, verbose_name="Saham Beredar (lembar asli)")
    sumber = models.CharField(max_length=6, choices=SUMBER_CHOICES, default='AUTO')
    catatan = models.TextField(blank=True)

    class Meta:
        verbose_name = "Ringkasan Keuangan (Generik)"
        verbose_name_plural = "Ringkasan Keuangan (Generik)"
        ordering = ['-laporan_keuangan__tahun', '-laporan_keuangan__periode']

    # ---- sinkronisasi dari laporan spesifik ----
    @classmethod
    def sinkronkan(cls, laporan, paksa=False):
        """Bangun/perbarui ringkasan dari laporan spesifik. Ringkasan bersumber MANUAL tidak ditimpa
        kecuali paksa=True."""
        laporan = LaporanKeuangan.objects.select_related(
            'emiten', 'laporan_laba_rugi', 'neraca', 'laporan_arus_kas',
            'laporan_perbankan', 'laporan_asuransi', 'laporan_pembiayaan',
        ).get(pk=laporan.pk)
        ada = cls.objects.filter(laporan_keuangan=laporan).first()
        if ada and ada.sumber == 'MANUAL' and not paksa:
            return ada
        data = laporan.hitung_ringkasan()
        if data is None:
            return ada
        obj, _ = cls.objects.update_or_create(
            laporan_keuangan=laporan, defaults={**data, 'sumber': 'AUTO'},
        )
        return obj

    # ---- rasio generik (sama untuk semua sektor) ----
    @property
    def jumlah_bulan(self):
        return self.laporan_keuangan.jumlah_bulan

    @property
    def net_margin_persen(self):
        return _pct(self.laba_bersih_induk, self.pendapatan_total)

    @property
    def roe_tahunan_persen(self):
        """ROE anualisasi memakai ekuitas akhir periode (bukan rata-rata)."""
        return _pct(_anual(self.laba_bersih_induk, self.jumlah_bulan), self.total_ekuitas_induk)

    @property
    def roa_tahunan_persen(self):
        # sama dengan tab Keuangan: laba bersih pemilik induk (cadangan: laba konsolidasi) / total aset
        laba = self.laba_bersih_induk if self.laba_bersih_induk is not None else self.laba_bersih
        return _pct(_anual(laba, self.jumlah_bulan), self.total_aset)

    @property
    def der_total(self):
        """Total liabilitas / total ekuitas (kali), sama dengan DER di tab Keuangan. Pada bank nilainya tinggi dan wajar."""
        if self.total_liabilitas is None:
            return None
        ek = None
        try:   # sama dengan tab Keuangan: total ekuitas (termasuk kepentingan non-pengendali); cadangan: ekuitas induk
            nr = self.laporan_keuangan.neraca
            ek = nr.total_ekuitas
        except ObjectDoesNotExist:
            ek = None
        if not ek:
            ek = self.total_ekuitas_induk
        if not ek or ek <= 0:
            return None
        return self.total_liabilitas / ek

    @property
    def eps_tahunan(self):
        if self.laba_bersih_induk is None or not self.jumlah_lembar_saham:
            return None
        laba = _anual(self.laba_bersih_induk, self.jumlah_bulan)
        return laba * self.laporan_keuangan.skala / self.jumlah_lembar_saham

    @property
    def eps_tahunan_disesuaikan(self):
        """EPS dianualisasi dari laba induk yang disesuaikan (hanya emiten bertipe STANDAR; yang lain None)."""
        try:
            lr = self.laporan_keuangan.laporan_laba_rugi
        except ObjectDoesNotExist:
            return None
        laba_adj = lr.laba_bersih_induk_disesuaikan
        if laba_adj is None or not self.jumlah_lembar_saham:
            return None
        return _anual(laba_adj, self.jumlah_bulan) * self.laporan_keuangan.skala / self.jumlah_lembar_saham

    @property
    def bvps(self):
        if self.total_ekuitas_induk is None or not self.jumlah_lembar_saham:
            return None
        return self.total_ekuitas_induk * self.laporan_keuangan.skala / self.jumlah_lembar_saham

    # ---- pertumbuhan year-on-year (periode yang sama tahun lalu) ----
    def pembanding_tahun_lalu(self):
        if not hasattr(self, '_pembanding_cache'):
            lap = self.laporan_keuangan
            self._pembanding_cache = RingkasanKeuangan.objects.filter(
                laporan_keuangan__emiten_id=lap.emiten_id,
                laporan_keuangan__tahun=lap.tahun - 1,
                laporan_keuangan__periode=lap.periode,
            ).first()
        return self._pembanding_cache

    @staticmethod
    def pertumbuhan(sekarang, lalu):
        """% pertumbuhan; None bila basis kosong atau <= 0 (pertumbuhan dari basis negatif tidak bermakna)."""
        if sekarang is None or lalu is None or lalu <= 0:
            return None
        return (sekarang - lalu) / lalu * Decimal('100')

    @property
    def yoy_pendapatan_persen(self):
        lalu = self.pembanding_tahun_lalu()
        return self.pertumbuhan(self.pendapatan_total, lalu.pendapatan_total if lalu else None)

    @property
    def yoy_laba_persen(self):
        lalu = self.pembanding_tahun_lalu()
        return self.pertumbuhan(self.laba_bersih_induk, lalu.laba_bersih_induk if lalu else None)

    def __str__(self):
        return f"Ringkasan - {self.laporan_keuangan}"


class DefinisiKPI(models.Model):
    """Katalog indikator kinerja sektoral (SSSG, ARPU, cash cost tambang, marketing sales, dll).
    Menambah KPI baru cukup menambah baris di sini, tanpa mengubah skema database."""
    ARAH_CHOICES = [
        ('TINGGI', 'Makin tinggi makin baik'),
        ('RENDAH', 'Makin rendah makin baik'),
        ('NETRAL', 'Netral / tergantung konteks'),
    ]
    kode = models.CharField(max_length=40, unique=True, help_text="Contoh: SSSG, ARPU, CASH_COST. Huruf besar, tanpa spasi.")
    nama = models.CharField(max_length=150)
    kelompok_usaha = models.CharField(max_length=20, choices=ProfilPerusahaan.KELOMPOK_USAHA_CHOICES, default='UMUM', db_index=True)
    satuan = models.CharField(max_length=40, blank=True, help_text="Contoh: %, Rp, USD/ton, unit, kali, hari.")
    arah_baik = models.CharField(max_length=6, choices=ARAH_CHOICES, default='NETRAL')
    deskripsi = models.TextField(blank=True, verbose_name="Arti & cara membaca KPI")
    is_aktif = models.BooleanField(default=True)

    class Meta:
        verbose_name = "Definisi KPI"
        verbose_name_plural = "Definisi KPI"
        ordering = ['kelompok_usaha', 'kode']

    def save(self, *args, **kwargs):
        self.kode = (self.kode or '').strip().upper().replace(' ', '_')
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.kode} - {self.nama}"


class NilaiKPI(TimeStampedModel):
    """Nilai KPI per emiten per tanggal data (akhir periode). Bila KPI milik satu aset (mis. cash cost
    satu tambang) isi `aset`; bila level perusahaan biarkan kosong."""
    emiten = models.ForeignKey(ProfilPerusahaan, on_delete=models.CASCADE, related_name='nilai_kpi')
    kpi = models.ForeignKey(DefinisiKPI, on_delete=models.PROTECT, related_name='nilai')
    aset = models.ForeignKey(
        AsetOperasional, on_delete=models.SET_NULL, null=True, blank=True, related_name='nilai_kpi',
        verbose_name="Aset (opsional, bila KPI level aset)",
    )
    laporan_keuangan = models.ForeignKey(
        LaporanKeuangan, on_delete=models.SET_NULL, null=True, blank=True, related_name='nilai_kpi',
        verbose_name="Terkait Laporan (opsional)",
    )
    tanggal_data = models.DateField(verbose_name="Data Per Tanggal (akhir periode)")
    nilai = models.DecimalField(max_digits=24, decimal_places=6)
    sumber_tipe = models.CharField(max_length=20, choices=MetrikAset.SUMBER_CHOICES, default='PAPARAN_PUBLIK')
    url_sumber = models.URLField(max_length=500, blank=True, null=True)
    catatan = models.TextField(blank=True)

    class Meta:
        verbose_name = "Nilai KPI"
        verbose_name_plural = "Nilai KPI"
        ordering = ['-tanggal_data', 'kpi__kode']
        unique_together = ['emiten', 'kpi', 'aset', 'tanggal_data']
        indexes = [models.Index(fields=['emiten', 'kpi', '-tanggal_data'])]

    def clean(self):
        if not (self.emiten_id and self.kpi_id):
            return
        if self.kpi.kelompok_usaha not in ('UMUM', self.emiten.kelompok_usaha):
            raise ValidationError(
                f"KPI {self.kpi.kode} untuk kelompok {self.kpi.get_kelompok_usaha_display()}, "
                f"sedangkan {self.emiten.emiten} berkelompok {self.emiten.get_kelompok_usaha_display()}."
            )
        if self.aset_id and self.aset.emiten_id != self.emiten_id:
            raise ValidationError({'aset': "Aset ini milik emiten lain."})
        if self.laporan_keuangan_id and self.laporan_keuangan.emiten_id != self.emiten_id:
            raise ValidationError({'laporan_keuangan': "Laporan ini milik emiten lain."})
        # unique_together tidak menangkap duplikat bila aset NULL (NULL dianggap berbeda di database).
        duplikat = NilaiKPI.objects.filter(
            emiten_id=self.emiten_id, kpi_id=self.kpi_id, tanggal_data=self.tanggal_data, aset_id=self.aset_id,
        )
        if self.pk:
            duplikat = duplikat.exclude(pk=self.pk)
        if duplikat.exists():
            raise ValidationError("Nilai KPI ini sudah ada untuk emiten, aset, dan tanggal yang sama.")

    def __str__(self):
        return f"{self.emiten.emiten} {self.kpi.kode} {self.tanggal_data}: {self.nilai}"


# ==========================================================================
# 10. LAYER SPESIFIK: SEKTOR KEUANGAN
# --------------------------------------------------------------------------
# Struktur laporan bank, asuransi, dan pembiayaan berbeda total dari emiten non-keuangan,
# sehingga masing-masing punya tabel sendiri beserta rasio khasnya.
# Emiten non-keuangan memakai LaporanLabaRugi + Neraca (bagian 2) + KPI sektoral (bagian 9).
# ==========================================================================

def _uang(label, opsional=False, **kw):
    if opsional:
        kw.setdefault('null', True)
        kw.setdefault('blank', True)
    return models.DecimalField(max_digits=18, decimal_places=2, verbose_name=label, **kw)


def _rasio_field(label):
    return models.DecimalField(max_digits=8, decimal_places=2, null=True, blank=True, verbose_name=label)


class LaporanSpesifikBase(TimeStampedModel):
    """Perilaku bersama laporan spesifik: validasi tipe emiten + sinkronisasi ke RingkasanKeuangan."""
    TIPE = None

    class Meta:
        abstract = True

    @property
    def jumlah_bulan(self):
        return self.laporan_keuangan.jumlah_bulan

    def clean(self):
        if self.laporan_keuangan_id:
            self.laporan_keuangan.pastikan_tipe(self.TIPE)

    def save(self, *args, **kwargs):
        super().save(*args, **kwargs)
        RingkasanKeuangan.sinkronkan(self.laporan_keuangan)


class LaporanPerbankan(LaporanSpesifikBase):
    TIPE = 'PERBANKAN'
    laporan_keuangan = models.OneToOneField(LaporanKeuangan, on_delete=models.CASCADE, related_name='laporan_perbankan')

    # --- Laba rugi ---
    pendapatan_bunga = _uang("Pendapatan Bunga")
    beban_bunga = _uang("Beban Bunga (isi positif)")
    pendapatan_bunga_bersih = models.GeneratedField(
        expression=models.F('pendapatan_bunga') - models.F('beban_bunga'),
        output_field=models.DecimalField(max_digits=18, decimal_places=2),
        db_persist=True,
        verbose_name="Pendapatan Bunga Bersih (NII)",
    )
    pendapatan_non_bunga = _uang("Pendapatan Operasional Selain Bunga (fee, treasury, dll)")
    beban_ckpn = _uang("Beban Kerugian Kredit / CKPN (isi positif)")
    beban_operasional_lainnya = _uang("Beban Operasional Lainnya: tenaga kerja, umum & administrasi (isi positif)")
    laba_sebelum_pajak = _uang("Laba Sebelum Pajak")
    beban_pajak = _uang("Beban Pajak", default=Decimal('0.00'))
    laba_bersih = _uang("Laba Bersih (konsolidasi)")
    laba_bersih_induk = _uang("Laba Bersih Pemilik Induk", opsional=True)

    # --- Neraca ---
    kredit_diberikan = _uang("Kredit yang Diberikan (bruto)")
    kredit_bermasalah = _uang("Kredit Bermasalah / NPL (nominal, bruto)", opsional=True)
    cadangan_kerugian_kredit = _uang("Saldo Cadangan Kerugian Kredit (CKPN)", opsional=True)
    surat_berharga = _uang("Surat Berharga", opsional=True)
    total_aset = _uang("Total Aset")
    giro = _uang("Giro", opsional=True)
    tabungan = _uang("Tabungan", opsional=True)
    deposito = _uang("Deposito", opsional=True)
    dana_pihak_ketiga = _uang("Total Dana Pihak Ketiga (DPK)")
    total_liabilitas = _uang("Total Liabilitas")
    total_ekuitas = _uang("Total Ekuitas")
    ekuitas_induk = _uang("Ekuitas Pemilik Induk", opsional=True)
    jumlah_lembar_saham = _uang("Jumlah Saham Beredar (lembar asli, TIDAK diskalakan)")

    # --- Rasio yang hanya tersedia dari publikasi bank (butuh data rata-rata / RWA) ---
    nim_persen = _rasio_field("NIM (%) - dilaporkan")
    car_persen = _rasio_field("CAR / KPMM (%) - dilaporkan")
    npl_net_persen = _rasio_field("NPL Net (%) - dilaporkan")
    npl_gross_dilaporkan_persen = _rasio_field("NPL Gross (%) - dilaporkan (dipakai bila nominal NPL kosong)")
    bopo_persen = _rasio_field("BOPO (%) - dilaporkan (definisi OJK)")
    catatan = models.TextField(blank=True)

    class Meta:
        verbose_name = "Laporan Perbankan"
        verbose_name_plural = "Laporan Perbankan"

    def clean(self):
        super().clean()
        if self.kredit_bermasalah is not None and self.kredit_diberikan is not None \
                and self.kredit_bermasalah > self.kredit_diberikan:
            raise ValidationError({'kredit_bermasalah': "NPL tidak boleh melebihi total kredit."})
        for nama in ('beban_bunga', 'beban_ckpn', 'beban_operasional_lainnya'):
            nilai = getattr(self, nama)
            if nilai is not None and nilai < 0:
                raise ValidationError({nama: "Isi sebagai angka positif (beban)."})

    # --- turunan ---
    @property
    def pendapatan_bunga_bersih_hitung(self):
        return self.pendapatan_bunga - self.beban_bunga

    @property
    def total_pendapatan_operasional(self):
        return self.pendapatan_bunga_bersih_hitung + self.pendapatan_non_bunga

    @property
    def laba_pra_provisi(self):
        """Pre-Provision Operating Profit: ukuran kemampuan laba inti sebelum biaya kredit."""
        return self.total_pendapatan_operasional - self.beban_operasional_lainnya

    @property
    def npl_gross_persen(self):
        if self.kredit_bermasalah is not None:
            return _pct(self.kredit_bermasalah, self.kredit_diberikan)
        return self.npl_gross_dilaporkan_persen

    @property
    def coverage_persen(self):
        return _pct(self.cadangan_kerugian_kredit, self.kredit_bermasalah)

    @property
    def ldr_persen(self):
        """Pendekatan sederhana: kredit / DPK (definisi OJK sedikit berbeda)."""
        return _pct(self.kredit_diberikan, self.dana_pihak_ketiga)

    @property
    def casa_persen(self):
        if self.giro is None or self.tabungan is None:
            return None
        return _pct(self.giro + self.tabungan, self.dana_pihak_ketiga)

    @property
    def cost_to_income_persen(self):
        return _pct(self.beban_operasional_lainnya, self.total_pendapatan_operasional)

    @property
    def cost_of_credit_persen(self):
        """Beban CKPN dianualisasi / kredit akhir periode."""
        return _pct(_anual(self.beban_ckpn, self.jumlah_bulan), self.kredit_diberikan)

    @property
    def fee_based_income_persen(self):
        return _pct(self.pendapatan_non_bunga, self.total_pendapatan_operasional)

    @property
    def kredit_bersih(self):
        if self.cadangan_kerugian_kredit is None:
            return None
        return self.kredit_diberikan - self.cadangan_kerugian_kredit

    def data_ringkasan(self):
        return {
            'pendapatan_total': self.total_pendapatan_operasional,
            'laba_sebelum_pajak': self.laba_sebelum_pajak,
            'laba_bersih': self.laba_bersih,
            'laba_bersih_induk': self.laba_bersih_induk if self.laba_bersih_induk is not None else self.laba_bersih,
            'total_aset': self.total_aset,
            'total_liabilitas': self.total_liabilitas,
            'total_ekuitas_induk': self.ekuitas_induk if self.ekuitas_induk is not None else self.total_ekuitas,
            'jumlah_lembar_saham': self.jumlah_lembar_saham,
        }

    def __str__(self):
        return f"Laporan Perbankan - {self.laporan_keuangan}"


class LaporanAsuransi(LaporanSpesifikBase):
    TIPE = 'ASURANSI'
    JENIS_CHOICES = [
        ('UMUM', 'Asuransi Umum'),
        ('JIWA', 'Asuransi Jiwa'),
        ('REASURANSI', 'Reasuransi'),
        ('KOMPOSIT', 'Komposit (jiwa & umum)'),
    ]
    laporan_keuangan = models.OneToOneField(LaporanKeuangan, on_delete=models.CASCADE, related_name='laporan_asuransi')
    jenis_asuransi = models.CharField(max_length=12, choices=JENIS_CHOICES, default='UMUM')

    # --- Laba rugi ---
    premi_bruto = _uang("Premi Bruto")
    premi_neto = _uang("Pendapatan Premi Neto (setelah reasuransi)")
    hasil_investasi = _uang("Hasil Investasi")
    beban_klaim_neto = _uang("Beban Klaim Neto (isi positif)")
    beban_akuisisi = _uang("Beban Akuisisi / Komisi (isi positif)")
    beban_usaha = _uang("Beban Usaha (isi positif)")
    laba_underwriting = models.GeneratedField(
        expression=models.F('premi_neto') - models.F('beban_klaim_neto') - models.F('beban_akuisisi') - models.F('beban_usaha'),
        output_field=models.DecimalField(max_digits=18, decimal_places=2),
        db_persist=True,
        verbose_name="Hasil Underwriting (setelah beban usaha)",
    )
    laba_sebelum_pajak = _uang("Laba Sebelum Pajak")
    beban_pajak = _uang("Beban Pajak", default=Decimal('0.00'))
    laba_bersih = _uang("Laba Bersih (konsolidasi)")
    laba_bersih_induk = _uang("Laba Bersih Pemilik Induk", opsional=True)

    # --- Neraca ---
    total_investasi = _uang("Total Investasi")
    total_aset = _uang("Total Aset")
    liabilitas_teknis = _uang("Liabilitas Teknis / Cadangan Teknis", opsional=True)
    total_liabilitas = _uang("Total Liabilitas")
    total_ekuitas = _uang("Total Ekuitas")
    ekuitas_induk = _uang("Ekuitas Pemilik Induk", opsional=True)
    jumlah_lembar_saham = _uang("Jumlah Saham Beredar (lembar asli, TIDAK diskalakan)")

    rbc_persen = _rasio_field("RBC / Tingkat Solvabilitas (%) - dilaporkan (minimum regulasi 120%)")
    catatan = models.TextField(blank=True)

    class Meta:
        verbose_name = "Laporan Asuransi"
        verbose_name_plural = "Laporan Asuransi"

    # --- turunan ---
    @property
    def loss_ratio_persen(self):
        return _pct(self.beban_klaim_neto, self.premi_neto)

    @property
    def expense_ratio_persen(self):
        return _pct(self.beban_akuisisi + self.beban_usaha, self.premi_neto)

    @property
    def combined_ratio_persen(self):
        """<100% = underwriting menguntungkan. Kurang bermakna untuk asuransi jiwa."""
        lr, er = self.loss_ratio_persen, self.expense_ratio_persen
        return (lr + er) if lr is not None and er is not None else None

    @property
    def retensi_premi_persen(self):
        return _pct(self.premi_neto, self.premi_bruto)

    @property
    def yield_investasi_persen(self):
        return _pct(_anual(self.hasil_investasi, self.jumlah_bulan), self.total_investasi)

    def data_ringkasan(self):
        return {
            'pendapatan_total': self.premi_neto + self.hasil_investasi,
            'laba_sebelum_pajak': self.laba_sebelum_pajak,
            'laba_bersih': self.laba_bersih,
            'laba_bersih_induk': self.laba_bersih_induk if self.laba_bersih_induk is not None else self.laba_bersih,
            'total_aset': self.total_aset,
            'total_liabilitas': self.total_liabilitas,
            'total_ekuitas_induk': self.ekuitas_induk if self.ekuitas_induk is not None else self.total_ekuitas,
            'jumlah_lembar_saham': self.jumlah_lembar_saham,
        }

    def __str__(self):
        return f"Laporan Asuransi - {self.laporan_keuangan}"


class LaporanPembiayaan(LaporanSpesifikBase):
    TIPE = 'PEMBIAYAAN'
    JENIS_CHOICES = [
        ('KONSUMEN', 'Pembiayaan Konsumen (otomotif, elektronik, dll)'),
        ('MODAL_KERJA', 'Modal Kerja / Alat Berat / Sewa Guna'),
        ('SYARIAH', 'Pembiayaan Syariah'),
        ('CAMPURAN', 'Campuran'),
    ]
    laporan_keuangan = models.OneToOneField(LaporanKeuangan, on_delete=models.CASCADE, related_name='laporan_pembiayaan')
    jenis_pembiayaan = models.CharField(max_length=12, choices=JENIS_CHOICES, default='KONSUMEN')

    # --- Laba rugi ---
    pendapatan_pembiayaan = _uang("Pendapatan Pembiayaan (bunga, fee, dll)")
    beban_bunga = _uang("Beban Bunga / Beban Pendanaan (isi positif)")
    pendapatan_pembiayaan_bersih = models.GeneratedField(
        expression=models.F('pendapatan_pembiayaan') - models.F('beban_bunga'),
        output_field=models.DecimalField(max_digits=18, decimal_places=2),
        db_persist=True,
        verbose_name="Pendapatan Pembiayaan Bersih",
    )
    beban_provisi = _uang("Beban Kerugian Kredit / Provisi (isi positif)")
    beban_operasional = _uang("Beban Operasional (isi positif)")
    laba_sebelum_pajak = _uang("Laba Sebelum Pajak")
    beban_pajak = _uang("Beban Pajak", default=Decimal('0.00'))
    laba_bersih = _uang("Laba Bersih (konsolidasi)")
    laba_bersih_induk = _uang("Laba Bersih Pemilik Induk", opsional=True)

    # --- Neraca & operasional ---
    piutang_pembiayaan = _uang("Piutang Pembiayaan (bruto)")
    piutang_bermasalah = _uang("Piutang Bermasalah / NPF (nominal)", opsional=True)
    cadangan_kerugian = _uang("Saldo Cadangan Kerugian", opsional=True)
    pinjaman_diterima = _uang("Pinjaman yang Diterima (bank, obligasi, dll)")
    total_aset = _uang("Total Aset")
    total_liabilitas = _uang("Total Liabilitas")
    total_ekuitas = _uang("Total Ekuitas")
    ekuitas_induk = _uang("Ekuitas Pemilik Induk", opsional=True)
    jumlah_lembar_saham = _uang("Jumlah Saham Beredar (lembar asli, TIDAK diskalakan)")
    pembiayaan_baru = _uang("Pembiayaan Baru / New Booking pada Periode", opsional=True)

    npf_dilaporkan_persen = _rasio_field("NPF (%) - dilaporkan (dipakai bila nominal NPF kosong)")
    catatan = models.TextField(blank=True)

    class Meta:
        verbose_name = "Laporan Pembiayaan"
        verbose_name_plural = "Laporan Pembiayaan"

    def clean(self):
        super().clean()
        if self.piutang_bermasalah is not None and self.piutang_pembiayaan is not None \
                and self.piutang_bermasalah > self.piutang_pembiayaan:
            raise ValidationError({'piutang_bermasalah': "NPF tidak boleh melebihi total piutang pembiayaan."})

    # --- turunan ---
    @property
    def pendapatan_pembiayaan_bersih_hitung(self):
        return self.pendapatan_pembiayaan - self.beban_bunga

    @property
    def npf_persen(self):
        if self.piutang_bermasalah is not None:
            return _pct(self.piutang_bermasalah, self.piutang_pembiayaan)
        return self.npf_dilaporkan_persen

    @property
    def coverage_persen(self):
        return _pct(self.cadangan_kerugian, self.piutang_bermasalah)

    @property
    def der(self):
        """Pinjaman diterima / ekuitas (kali). Pembiayaan umumnya dibatasi regulasi (maks. 10x)."""
        base = self.ekuitas_induk if self.ekuitas_induk is not None else self.total_ekuitas
        return (self.pinjaman_diterima / base) if base else None

    @property
    def nim_persen(self):
        """Pendapatan pembiayaan bersih dianualisasi / piutang pembiayaan akhir periode."""
        return _pct(_anual(self.pendapatan_pembiayaan_bersih_hitung, self.jumlah_bulan), self.piutang_pembiayaan)

    @property
    def cost_of_credit_persen(self):
        return _pct(_anual(self.beban_provisi, self.jumlah_bulan), self.piutang_pembiayaan)

    @property
    def opex_ratio_persen(self):
        return _pct(self.beban_operasional, self.pendapatan_pembiayaan)

    def data_ringkasan(self):
        return {
            'pendapatan_total': self.pendapatan_pembiayaan,
            'laba_sebelum_pajak': self.laba_sebelum_pajak,
            'laba_bersih': self.laba_bersih,
            'laba_bersih_induk': self.laba_bersih_induk if self.laba_bersih_induk is not None else self.laba_bersih,
            'total_aset': self.total_aset,
            'total_liabilitas': self.total_liabilitas,
            'total_ekuitas_induk': self.ekuitas_induk if self.ekuitas_induk is not None else self.total_ekuitas,
            'jumlah_lembar_saham': self.jumlah_lembar_saham,
        }

    def __str__(self):
        return f"Laporan Pembiayaan - {self.laporan_keuangan}"


# ==========================================
# 12. INDIKATOR MAKRO (disimpan MINGGUAN; web membaca database, bukan API luar)
# ==========================================

class IndikatorMakro(models.Model):
    """Katalog indikator makro yang dipantau: yield US Treasury & SBN, kurs, harga komoditas, suku bunga, indeks.
    Nilainya diisi otomatis oleh `python manage.py sinkron_makro` (API gratis) atau manual lewat NilaiMakro."""
    KATEGORI_CHOICES = [
        ('YIELD_US', 'Yield Obligasi AS'),
        ('YIELD_SBN', 'Yield SBN Indonesia'),
        ('KURS', 'Nilai Tukar'),
        ('KOMODITAS', 'Harga Komoditas'),
        ('SUKU_BUNGA', 'Suku Bunga & Kebijakan Moneter'),
        ('INDEKS', 'Indeks Pasar'),
        ('MAKRO', 'Data Makro Ekonomi (inflasi, PDB, dll)'),
        ('LAINNYA', 'Lainnya'),
    ]
    SUMBER_CHOICES = [
        ('FRED', 'FRED (Federal Reserve St. Louis) - butuh API key gratis'),
        ('FRANKFURTER', 'Frankfurter (kurs referensi ECB)'),
        ('YAHOO', 'Yahoo Finance (tidak resmi)'),
        ('MANUAL', 'Input manual'),
    ]
    FREKUENSI_CHOICES = [
        ('HARIAN', 'Harian'),
        ('MINGGUAN', 'Mingguan'),
        ('BULANAN', 'Bulanan'),
    ]
    kode = models.CharField(max_length=30, unique=True, help_text="Contoh: UST10Y, USDIDR, BRENT. Huruf besar, tanpa spasi.")
    nama = models.CharField(max_length=150)
    kategori = models.CharField(max_length=12, choices=KATEGORI_CHOICES, default='LAINNYA', db_index=True)
    satuan = models.CharField(max_length=30, blank=True, help_text="Contoh: %, IDR, USD/barel, USD/oz, poin.")
    sumber = models.CharField(max_length=12, choices=SUMBER_CHOICES, default='MANUAL')
    kode_sumber = models.CharField(
        max_length=100, blank=True,
        help_text="FRED: id seri (DGS10, atau CPIAUCSL?units=pc1). Frankfurter: USD/IDR. Yahoo: ticker (GC=F). Manual: kosongkan.",
    )
    frekuensi_asli = models.CharField(
        max_length=10, choices=FREKUENSI_CHOICES, default='HARIAN',
        help_text="Seberapa sering sumber merilis data (dipakai untuk menandai data usang).",
    )
    deskripsi = models.TextField(blank=True, verbose_name="Arti & cara membaca")
    is_aktif = models.BooleanField(default=True, help_text="Nonaktif = tidak disinkronkan & tidak tampil di halaman Indikator.")
    urutan = models.PositiveSmallIntegerField(default=0, help_text="Urutan tampil dalam kategori (kecil = atas).")
    # Diisi otomatis oleh perintah sinkron_makro (read-only di API).
    terakhir_sinkron = models.DateTimeField(null=True, blank=True, editable=False)
    status_sinkron = models.CharField(max_length=10, blank=True, editable=False)
    pesan_sinkron = models.CharField(max_length=300, blank=True, editable=False)

    class Meta:
        verbose_name = "Indikator Makro"
        verbose_name_plural = "Indikator Makro"
        ordering = ['kategori', 'urutan', 'kode']

    def clean(self):
        if self.sumber != 'MANUAL' and not (self.kode_sumber or '').strip():
            raise ValidationError({'kode_sumber': "Wajib diisi untuk sumber otomatis."})

    def save(self, *args, **kwargs):
        self.kode = (self.kode or '').strip().upper().replace(' ', '_')
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.kode} - {self.nama}"


class NilaiMakro(TimeStampedModel):
    """Satu nilai per indikator per MINGGU (Senin-Minggu): nilai pengamatan terakhir dalam minggu itu.
    `minggu_mulai` dihitung otomatis dari `tanggal_data`. Baris MANUAL tidak ditimpa sinkronisasi otomatis."""
    SUMBER_TIPE_CHOICES = [('AUTO', 'Otomatis (API)'), ('MANUAL', 'Manual')]

    indikator = models.ForeignKey(IndikatorMakro, on_delete=models.PROTECT, related_name='nilai')
    tanggal_data = models.DateField(help_text="Tanggal pengamatan terakhir dalam minggu ini.")
    minggu_mulai = models.DateField(editable=False, db_index=True, help_text="Senin pada minggu tersebut (otomatis).")
    nilai = models.DecimalField(max_digits=20, decimal_places=6)
    sumber_tipe = models.CharField(max_length=6, choices=SUMBER_TIPE_CHOICES, default='MANUAL')
    catatan = models.CharField(max_length=255, blank=True)

    class Meta:
        verbose_name = "Nilai Makro"
        verbose_name_plural = "Nilai Makro"
        ordering = ['-minggu_mulai', 'indikator__kode']
        unique_together = ['indikator', 'minggu_mulai']

    @staticmethod
    def awal_minggu(tgl):
        """Senin pada minggu yang memuat tanggal."""
        return tgl - timedelta(days=tgl.weekday())

    def save(self, *args, **kwargs):
        self.minggu_mulai = self.awal_minggu(self.tanggal_data)
        update_fields = kwargs.get('update_fields')
        if update_fields is not None and 'tanggal_data' in update_fields and 'minggu_mulai' not in update_fields:
            kwargs['update_fields'] = list(update_fields) + ['minggu_mulai']
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.indikator.kode} {self.minggu_mulai}: {self.nilai}"


# ==========================================================================
# 11. LAYER SPESIFIK: SEKTOR NON-KEUANGAN
# --------------------------------------------------------------------------
# Satu tabel per kelompok usaha (pertambangan, perkebunan, properti, retail, dst), OneToOne ke LaporanKeuangan.
# Berisi data operasional yang tidak ada di laba rugi/neraca (volume, harga per ton, gerai, bed, dll).
# Kelas di bawah dibangkitkan dari stock_app/management/sektoral_katalog.py (lihat stock_app/management/alat_cek/buat_model_sektoral.py).
# Kolom 'uang' memakai mata uang & skala laporan induk; rasio turunannya dihitung di sektoral.py.
# ==========================================================================

def _sek(jenis, label, satuan=''):
    digit, desimal = {'angka': (20, 4), 'persen': (9, 2), 'uang': (18, 2)}[jenis]
    return models.DecimalField(max_digits=digit, decimal_places=desimal, null=True, blank=True,
                               verbose_name=label, help_text=satuan)


class LaporanSektoralBase(TimeStampedModel):
    """Perilaku bersama laporan sektoral non-keuangan: hanya untuk emiten dengan kelompok usaha yang sesuai."""
    KELOMPOK = None

    class Meta:
        abstract = True

    @property
    def jumlah_bulan(self):
        return self.laporan_keuangan.jumlah_bulan

    def clean(self):
        if self.laporan_keuangan_id:
            e = self.laporan_keuangan.emiten
            if e.kelompok_usaha != self.KELOMPOK:
                raise ValidationError(
                    f"Tabel ini untuk kelompok usaha {self.KELOMPOK}, sedangkan {e.emiten} berkelompok "
                    f"{e.get_kelompok_usaha_display()}. Ubah kelompok usaha emiten dulu (Data Manual -> Emiten).")

    def __str__(self):
        return f"{self._meta.verbose_name} - {self.laporan_keuangan}"



class LaporanPertambangan(LaporanSektoralBase):
    KELOMPOK = 'PERTAMBANGAN'
    laporan_keuangan = models.OneToOneField(LaporanKeuangan, on_delete=models.CASCADE, related_name='laporan_pertambangan')

    # --- Produksi & penjualan ---
    produksi_volume = _sek('angka', 'Produksi', 'juta ton')
    volume_penjualan = _sek('angka', 'Volume penjualan', 'juta ton')
    porsi_ekspor = _sek('persen', 'Porsi ekspor terhadap penjualan', '%')
    porsi_dmo = _sek('persen', 'Porsi penjualan domestik (DMO)', '%')

    # --- Harga & biaya per ton ---
    asp = _sek('angka', 'Harga jual rata-rata (ASP)', 'USD/ton')
    cash_cost = _sek('angka', 'Cash cost', 'USD/ton')
    stripping_ratio = _sek('angka', 'Stripping ratio', 'x (bcm/ton)')
    royalti = _sek('uang', 'Royalti & iuran pemerintah', 'nominal laporan')

    # --- Cadangan & investasi ---
    cadangan_terbukti = _sek('angka', 'Cadangan terbukti & terkira', 'juta ton')
    sumber_daya = _sek('angka', 'Sumber daya (resources)', 'juta ton')
    capex_ekspansi = _sek('uang', 'Belanja modal ekspansi', 'nominal laporan')
    catatan = models.TextField(blank=True)

    class Meta:
        verbose_name = 'Laporan Pertambangan & Energi Primer'
        verbose_name_plural = 'Laporan Pertambangan & Energi Primer'


class LaporanPerkebunan(LaporanSektoralBase):
    KELOMPOK = 'PERKEBUNAN'
    laporan_keuangan = models.OneToOneField(LaporanKeuangan, on_delete=models.CASCADE, related_name='laporan_perkebunan')

    # --- Lahan ---
    luas_tm = _sek('angka', 'Luas tanaman menghasilkan (TM)', 'ha')
    luas_tbm = _sek('angka', 'Luas tanaman belum menghasilkan (TBM)', 'ha')
    umur_rata = _sek('angka', 'Umur rata-rata tanaman', 'tahun')

    # --- Produksi ---
    produksi_tbs = _sek('angka', 'Produksi TBS (inti + plasma)', 'ton')
    produksi_cpo = _sek('angka', 'Produksi CPO', 'ton')
    produksi_pk = _sek('angka', 'Produksi palm kernel (PK)', 'ton')

    # --- Penjualan & harga ---
    volume_cpo = _sek('angka', 'Volume penjualan CPO', 'ton')
    asp_cpo = _sek('angka', 'Harga jual rata-rata CPO', 'Rp/kg')
    cash_cost_cpo = _sek('angka', 'Cash cost CPO', 'Rp/kg')
    porsi_ekspor = _sek('persen', 'Porsi ekspor', '%')

    # --- Biaya ---
    biaya_pupuk = _sek('uang', 'Biaya pupuk', 'nominal laporan')
    catatan = models.TextField(blank=True)

    class Meta:
        verbose_name = 'Laporan Perkebunan & Agrikultur'
        verbose_name_plural = 'Laporan Perkebunan & Agrikultur'


class LaporanProperti(LaporanSektoralBase):
    KELOMPOK = 'PROPERTI'
    laporan_keuangan = models.OneToOneField(LaporanKeuangan, on_delete=models.CASCADE, related_name='laporan_properti')

    # --- Prapenjualan ---
    marketing_sales = _sek('uang', 'Marketing sales (prapenjualan) kumulatif', 'nominal laporan')
    target_marketing_sales = _sek('uang', 'Target marketing sales setahun', 'nominal laporan')
    unit_terjual = _sek('angka', 'Unit terjual', 'unit')
    backlog = _sek('uang', 'Backlog (prapenjualan belum diakui)', 'nominal laporan')
    peluncuran_proyek = _sek('angka', 'Proyek diluncurkan', 'proyek')

    # --- Pendapatan ---
    pendapatan_pengembangan = _sek('uang', 'Pendapatan pengembangan (penjualan properti)', 'nominal laporan')
    pendapatan_berulang = _sek('uang', 'Pendapatan berulang (sewa, hotel, pengelolaan)', 'nominal laporan')
    okupansi = _sek('persen', 'Okupansi aset sewa', '%')

    # --- Aset ---
    land_bank = _sek('angka', 'Land bank', 'ha')
    nav_per_saham = _sek('angka', 'Net asset value per saham', 'Rp/saham')
    catatan = models.TextField(blank=True)

    class Meta:
        verbose_name = 'Laporan Properti & Real Estate'
        verbose_name_plural = 'Laporan Properti & Real Estate'


class LaporanRetail(LaporanSektoralBase):
    KELOMPOK = 'RETAIL'
    laporan_keuangan = models.OneToOneField(LaporanKeuangan, on_delete=models.CASCADE, related_name='laporan_retail')

    # --- Jaringan gerai ---
    jumlah_gerai = _sek('angka', 'Jumlah gerai akhir periode', 'gerai')
    gerai_dibuka = _sek('angka', 'Gerai dibuka pada periode', 'gerai')
    gerai_ditutup = _sek('angka', 'Gerai ditutup pada periode', 'gerai')
    luas_penjualan = _sek('angka', 'Luas area penjualan', 'm2')

    # --- Kinerja penjualan ---
    sssg = _sek('persen', 'Pertumbuhan penjualan gerai yang sama (SSSG)', '%')
    transaksi = _sek('angka', 'Jumlah transaksi', 'juta transaksi')
    penjualan_online = _sek('uang', 'Penjualan online', 'nominal laporan')
    catatan = models.TextField(blank=True)

    class Meta:
        verbose_name = 'Laporan Retail & Barang Konsumen'
        verbose_name_plural = 'Laporan Retail & Barang Konsumen'


class LaporanManufaktur(LaporanSektoralBase):
    KELOMPOK = 'MANUFAKTUR'
    laporan_keuangan = models.OneToOneField(LaporanKeuangan, on_delete=models.CASCADE, related_name='laporan_manufaktur')

    # --- Kapasitas & produksi ---
    kapasitas_terpasang = _sek('angka', 'Kapasitas terpasang pada periode ini', 'satuan produk (ton, unit, dll)')
    produksi = _sek('angka', 'Produksi', 'satuan produk')
    volume_penjualan = _sek('angka', 'Volume penjualan', 'satuan produk')
    jumlah_pabrik = _sek('angka', 'Jumlah pabrik', 'pabrik')

    # --- Harga & biaya ---
    asp = _sek('angka', 'Harga jual rata-rata (ASP)', 'mata uang laporan/satuan')
    porsi_ekspor = _sek('persen', 'Porsi ekspor', '%')
    bahan_baku_persen_cogs = _sek('persen', 'Bahan baku terhadap beban pokok', '%')
    catatan = models.TextField(blank=True)

    class Meta:
        verbose_name = 'Laporan Manufaktur / Produksi'
        verbose_name_plural = 'Laporan Manufaktur / Produksi'


class LaporanEnergiInfra(LaporanSektoralBase):
    KELOMPOK = 'ENERGI_INFRA'
    laporan_keuangan = models.OneToOneField(LaporanKeuangan, on_delete=models.CASCADE, related_name='laporan_energi_infra')

    # --- Kapasitas & produksi ---
    kapasitas_mw = _sek('angka', 'Kapasitas terpasang', 'MW')
    produksi_gwh = _sek('angka', 'Produksi listrik', 'GWh')
    lalu_lintas_harian = _sek('angka', 'Lalu lintas harian rata-rata', 'kendaraan/hari')

    # --- Kontrak & konsesi ---
    sisa_konsesi = _sek('angka', 'Sisa masa konsesi / PPA', 'tahun')
    tarif_rata2 = _sek('angka', 'Tarif rata-rata', 'mata uang/satuan')
    porsi_kontrak_jangka_panjang = _sek('persen', 'Porsi pendapatan dari kontrak jangka panjang', '%')
    catatan = models.TextField(blank=True)

    class Meta:
        verbose_name = 'Laporan Utilitas, Energi & Infrastruktur'
        verbose_name_plural = 'Laporan Utilitas, Energi & Infrastruktur'


class LaporanTelkoTeknologi(LaporanSektoralBase):
    KELOMPOK = 'TELKO_TEKNOLOGI'
    laporan_keuangan = models.OneToOneField(LaporanKeuangan, on_delete=models.CASCADE, related_name='laporan_telko_teknologi')

    # --- Basis pengguna ---
    jumlah_pelanggan = _sek('angka', 'Jumlah pelanggan', 'juta')
    pengguna_aktif = _sek('angka', 'Pengguna aktif bulanan', 'juta')
    churn = _sek('persen', 'Churn rata-rata per bulan', '%')
    arpu = _sek('angka', 'ARPU dilaporkan', 'Rp/bulan')

    # --- Infrastruktur ---
    jumlah_menara = _sek('angka', 'Jumlah menara', 'menara')
    jumlah_penyewa = _sek('angka', 'Jumlah penyewa (tenant)', 'tenant')
    trafik_data = _sek('angka', 'Trafik data', 'PB')

    # --- Platform ---
    gmv = _sek('uang', 'Nilai transaksi bruto (GMV)', 'nominal laporan')
    catatan = models.TextField(blank=True)

    class Meta:
        verbose_name = 'Laporan Telekomunikasi & Teknologi'
        verbose_name_plural = 'Laporan Telekomunikasi & Teknologi'


class LaporanKesehatan(LaporanSektoralBase):
    KELOMPOK = 'KESEHATAN'
    laporan_keuangan = models.OneToOneField(LaporanKeuangan, on_delete=models.CASCADE, related_name='laporan_kesehatan')

    # --- Kapasitas ---
    jumlah_rs = _sek('angka', 'Jumlah rumah sakit / fasilitas', 'unit')
    jumlah_bed = _sek('angka', 'Jumlah tempat tidur', 'bed')
    okupansi_bed = _sek('persen', 'Okupansi tempat tidur (BOR)', '%')
    alos = _sek('angka', 'Lama rawat rata-rata (ALOS)', 'hari')

    # --- Volume pasien ---
    pasien_rawat_inap = _sek('angka', 'Pasien rawat inap', 'pasien')
    pasien_rawat_jalan = _sek('angka', 'Pasien rawat jalan', 'pasien')
    porsi_bpjs = _sek('persen', 'Porsi pendapatan dari BPJS', '%')
    catatan = models.TextField(blank=True)

    class Meta:
        verbose_name = 'Laporan Kesehatan'
        verbose_name_plural = 'Laporan Kesehatan'


class LaporanLogistik(LaporanSektoralBase):
    KELOMPOK = 'LOGISTIK'
    laporan_keuangan = models.OneToOneField(LaporanKeuangan, on_delete=models.CASCADE, related_name='laporan_logistik')

    # --- Armada ---
    jumlah_armada = _sek('angka', 'Jumlah armada', 'unit (kapal, pesawat, truk)')
    umur_armada = _sek('angka', 'Umur rata-rata armada', 'tahun')
    utilisasi_armada = _sek('persen', 'Utilisasi armada', '%')
    load_factor = _sek('persen', 'Load factor', '%')

    # --- Volume & tarif ---
    volume_angkut = _sek('angka', 'Volume angkutan', 'ton / penumpang / TEU')
    yield_tarif = _sek('angka', 'Yield / tarif rata-rata', 'mata uang/satuan')
    biaya_bahan_bakar = _sek('uang', 'Biaya bahan bakar', 'nominal laporan')
    catatan = models.TextField(blank=True)

    class Meta:
        verbose_name = 'Laporan Transportasi & Logistik'
        verbose_name_plural = 'Laporan Transportasi & Logistik'


class LaporanJasa(LaporanSektoralBase):
    KELOMPOK = 'JASA'
    laporan_keuangan = models.OneToOneField(LaporanKeuangan, on_delete=models.CASCADE, related_name='laporan_jasa')

    # --- Pesanan ---
    order_book = _sek('uang', 'Order book (kontrak belum diakui)', 'nominal laporan')
    kontrak_baru = _sek('uang', 'Kontrak baru pada periode', 'nominal laporan')
    jumlah_proyek = _sek('angka', 'Jumlah proyek berjalan', 'proyek')

    # --- Kualitas pendapatan ---
    pendapatan_berulang_persen = _sek('persen', 'Porsi pendapatan berulang', '%')
    porsi_pemerintah = _sek('persen', 'Porsi pelanggan pemerintah / BUMN', '%')
    catatan = models.TextField(blank=True)

    class Meta:
        verbose_name = 'Laporan Jasa (konstruksi, media, pendidikan, dll)'
        verbose_name_plural = 'Laporan Jasa (konstruksi, media, pendidikan, dll)'


class LaporanSekuritas(LaporanSektoralBase):
    KELOMPOK = 'SEKURITAS'
    laporan_keuangan = models.OneToOneField(LaporanKeuangan, on_delete=models.CASCADE, related_name='laporan_sekuritas')

    # --- Operasional ---
    nilai_transaksi_harian = _sek('uang', 'Nilai transaksi harian rata-rata', 'nominal laporan')
    pangsa_pasar = _sek('persen', 'Pangsa pasar transaksi', '%')
    jumlah_nasabah = _sek('angka', 'Jumlah nasabah', 'nasabah')
    aum = _sek('uang', 'Dana kelolaan (AUM)', 'nominal laporan')

    # --- Pendapatan ---
    pendapatan_komisi = _sek('uang', 'Pendapatan komisi perantara', 'nominal laporan')
    pendapatan_penjaminan = _sek('uang', 'Pendapatan penjaminan emisi & penasihat', 'nominal laporan')
    catatan = models.TextField(blank=True)

    class Meta:
        verbose_name = 'Laporan Sekuritas & Jasa Keuangan Lainnya'
        verbose_name_plural = 'Laporan Sekuritas & Jasa Keuangan Lainnya'


# ==========================================
# 12. KONSENTRASI KEPEMILIKAN (HSC)
# ==========================================

class KonsentrasiKepemilikan(TimeStampedModel):
    """Daftar emiten dengan High Shareholding Concentration (pengumuman BEI/KSEI): top 10 pemegang saham tanpa warkat
    + kepemilikan dengan warkat >= 92,5%. Satu baris = satu emiten pada satu tanggal data (satu pengumuman)."""
    emiten = models.ForeignKey(ProfilPerusahaan, on_delete=models.CASCADE, related_name='konsentrasi_kepemilikan')
    tanggal_data = models.DateField(verbose_name="Data Per Tanggal")
    tanggal_pengumuman = models.DateField(null=True, blank=True, verbose_name="Tanggal Pengumuman")
    nomor_pengumuman = models.CharField(max_length=100, blank=True, verbose_name="Nomor Pengumuman")
    konsentrasi_top10 = models.DecimalField(max_digits=7, decimal_places=3, verbose_name="Konsentrasi Kepemilikan Top 10 (%)")
    baru = models.BooleanField(default=False, verbose_name="Baru Masuk Daftar HSC pada Pengumuman Ini")
    tanda = models.CharField(max_length=3, blank=True, verbose_name="Tanda Keterangan (*, **, ***)")

    class Meta:
        verbose_name = "Konsentrasi Kepemilikan (HSC)"
        verbose_name_plural = "Konsentrasi Kepemilikan (HSC)"
        ordering = ['-tanggal_data', 'emiten__emiten']
        unique_together = ['emiten', 'tanggal_data']

    def __str__(self):
        return f"HSC {self.emiten.emiten} {self.tanggal_data}: {self.konsentrasi_top10}%"


# ==========================================
# 14. RINGKASAN PERDAGANGAN HARIAN & KEPEMILIKAN >5% (IDX / KSEI)
# ==========================================

class RingkasanPerdagangan(TimeStampedModel):
    """Ringkasan saham harian IDX (file 'Ringkasan Saham-YYYYMMDD.xlsx', semua kolom). Satu baris = satu emiten pada satu tanggal."""
    emiten = models.ForeignKey(ProfilPerusahaan, on_delete=models.CASCADE, related_name='ringkasan_perdagangan')
    tanggal = models.DateField(verbose_name="Tanggal Data")
    remarks = models.CharField(max_length=60, blank=True, verbose_name="Remarks (kode notasi khusus IDX)")
    harga_sebelumnya = models.DecimalField(max_digits=18, decimal_places=2, null=True, blank=True)
    harga_buka = models.DecimalField(max_digits=18, decimal_places=2, null=True, blank=True)
    tanggal_perdagangan_terakhir = models.DateField(null=True, blank=True)
    first_trade = models.DecimalField(max_digits=18, decimal_places=2, null=True, blank=True)
    harga_tertinggi = models.DecimalField(max_digits=18, decimal_places=2, null=True, blank=True)
    harga_terendah = models.DecimalField(max_digits=18, decimal_places=2, null=True, blank=True)
    harga_penutupan = models.DecimalField(max_digits=18, decimal_places=2, null=True, blank=True)
    selisih = models.DecimalField(max_digits=18, decimal_places=2, null=True, blank=True)
    volume = models.BigIntegerField(null=True, blank=True, verbose_name="Volume (lembar)")
    nilai = models.BigIntegerField(null=True, blank=True, verbose_name="Nilai transaksi (Rp)")
    frekuensi = models.BigIntegerField(null=True, blank=True)
    index_individual = models.DecimalField(max_digits=14, decimal_places=3, null=True, blank=True)
    offer = models.DecimalField(max_digits=18, decimal_places=2, null=True, blank=True)
    offer_volume = models.BigIntegerField(null=True, blank=True)
    bid = models.DecimalField(max_digits=18, decimal_places=2, null=True, blank=True)
    bid_volume = models.BigIntegerField(null=True, blank=True)
    saham_tercatat = models.BigIntegerField(null=True, blank=True, verbose_name="Listed Shares")
    saham_tradable = models.BigIntegerField(null=True, blank=True, verbose_name="Tradable Shares")
    weight_for_index = models.BigIntegerField(null=True, blank=True)
    foreign_sell = models.BigIntegerField(null=True, blank=True, verbose_name="Foreign Sell (lembar)")
    foreign_buy = models.BigIntegerField(null=True, blank=True, verbose_name="Foreign Buy (lembar)")
    non_regular_volume = models.BigIntegerField(null=True, blank=True)
    non_regular_value = models.BigIntegerField(null=True, blank=True)
    non_regular_frekuensi = models.BigIntegerField(null=True, blank=True)

    class Meta:
        verbose_name = "Ringkasan Perdagangan"
        verbose_name_plural = "Ringkasan Perdagangan (harian)"
        ordering = ['-tanggal', 'emiten__emiten']
        unique_together = ['emiten', 'tanggal']
        indexes = [models.Index(fields=['emiten', '-tanggal'], name='stock_app_r_emiten__rp_idx')]

    def __str__(self):
        return f"{self.emiten.emiten} {self.tanggal}: {self.harga_penutupan}"


class KepemilikanLimaPersen(TimeStampedModel):
    """Pemegang saham >5% berdasarkan SID (KSEI, file 'peng-YYYY-MM-DD-...-lima-persen.xlsx').
    Hanya PERUBAHAN yang dicatat: satu baris dibuat saat investor pertama kali terlihat (AWAL/BARU), saat jumlah atau
    persentasenya berubah (NAIK/TURUN/PERSEN), dan saat keluar dari daftar (KELUAR, jumlah 0). Posisi terkini
    investor = baris dengan tanggal_data terbaru. Terpisah dari tabel Pemegang Saham (struktur kepemilikan manual)."""
    JENIS = [
        ('AWAL', 'Data awal'), ('BARU', 'Baru masuk daftar >5%'), ('NAIK', 'Bertambah'), ('TURUN', 'Berkurang'),
        ('PERSEN', 'Persentase berubah (jumlah tetap)'), ('KELUAR', 'Keluar dari daftar >5%'),
    ]
    emiten = models.ForeignKey(ProfilPerusahaan, on_delete=models.CASCADE, related_name='kepemilikan_lima_persen')
    nama = models.CharField(max_length=300, verbose_name="Nama Pemegang Saham")
    kunci = models.CharField(max_length=320, verbose_name="Kunci nama (dinormalisasi)")
    tanggal_data = models.DateField(verbose_name="Posisi per Tanggal")
    jumlah_saham = models.BigIntegerField(verbose_name="Jumlah saham gabungan (lembar)")
    persentase = models.DecimalField(max_digits=7, decimal_places=3, null=True, blank=True, verbose_name="Persentase (%)")
    jenis_perubahan = models.CharField(max_length=8, choices=JENIS, default='AWAL')
    jumlah_sebelumnya = models.BigIntegerField(null=True, blank=True)
    persentase_sebelumnya = models.DecimalField(max_digits=7, decimal_places=3, null=True, blank=True)
    status_investor = models.CharField(max_length=1, blank=True, verbose_name="L = lokal, A = asing")
    kebangsaan = models.CharField(max_length=60, blank=True)
    domisili = models.CharField(max_length=60, blank=True)
    rincian = models.JSONField(default=list, blank=True, verbose_name="Rincian per rekening efek")
    sumber_berkas = models.CharField(max_length=200, blank=True)

    class Meta:
        verbose_name = "Kepemilikan >5% (KSEI)"
        verbose_name_plural = "Kepemilikan >5% (KSEI)"
        ordering = ['-tanggal_data', 'emiten__emiten', '-persentase']
        unique_together = ['emiten', 'kunci', 'tanggal_data']
        indexes = [models.Index(fields=['emiten', 'kunci', '-tanggal_data'], name='stock_app_k_emiten__kp_idx')]

    def __str__(self):
        return f"{self.emiten.emiten} {self.nama} {self.tanggal_data}: {self.jenis_perubahan}"


# ==========================================
# DOKUMEN PDF: catatan laporan keuangan, surat penjelasan, laporan tahunan
# ==========================================
class DokumenPdf(TimeStampedModel):
    """Satu berkas PDF yang diimpor (laporan keuangan lengkap dengan catatannya, surat penjelasan BEI, atau laporan tahunan)."""
    JENIS = [('laporan_keuangan', 'Laporan keuangan (PDF)'), ('surat', 'Surat penjelasan'), ('annual_report', 'Laporan tahunan')]
    emiten = models.ForeignKey(ProfilPerusahaan, on_delete=models.CASCADE, related_name='dokumen_pdf')
    jenis = models.CharField(max_length=20, choices=JENIS)
    tahun = models.IntegerField(null=True, blank=True)
    periode = models.CharField(max_length=2, blank=True, help_text="Q1-Q4 bila terbaca dari dokumen")
    tanggal_periode = models.DateField(null=True, blank=True, verbose_name="Tanggal akhir periode")
    judul = models.CharField(max_length=300, blank=True)
    nama_berkas = models.CharField(max_length=255, blank=True)
    hash_berkas = models.CharField(max_length=64, verbose_name="SHA-256 berkas")
    jumlah_halaman = models.IntegerField(default=0)
    laporan_keuangan = models.ForeignKey(LaporanKeuangan, on_delete=models.SET_NULL, null=True, blank=True, related_name='dokumen_pdf')

    class Meta:
        verbose_name = "Dokumen PDF"
        verbose_name_plural = "Dokumen PDF"
        ordering = ['emiten__emiten', '-tahun', '-tanggal_periode', 'jenis']
        unique_together = ['emiten', 'hash_berkas']
        indexes = [models.Index(fields=['emiten', 'jenis', '-tahun'], name='stock_app_d_emiten__dp_idx')]

    def __str__(self):
        return f"{self.emiten.emiten} {self.get_jenis_display()} {self.tahun or ''} {self.periode}".strip()


class HalamanDokumen(models.Model):
    """Teks tiap halaman PDF (untuk pencarian; halaman hasil pindai dibaca dengan OCR). teks = hasil layout apa adanya; teks_id/teks_en = kolom kiri/kanan bila dua kolom."""
    dokumen = models.ForeignKey(DokumenPdf, on_delete=models.CASCADE, related_name='halaman')
    nomor = models.IntegerField()
    bab = models.CharField(max_length=40, blank=True)
    teks = models.TextField(blank=True)
    teks_id = models.TextField(blank=True)
    teks_en = models.TextField(blank=True)

    class Meta:
        ordering = ['dokumen', 'nomor']
        unique_together = ['dokumen', 'nomor']

    def __str__(self):
        return f"{self.dokumen} hlm {self.nomor}"


class CatatanLaporan(TimeStampedModel):
    """Satu catatan atas laporan keuangan (nomor, judul Indonesia/Inggris, teks lengkap, baris-baris angka tabel)."""
    dokumen = models.ForeignKey(DokumenPdf, on_delete=models.CASCADE, related_name='catatan')
    emiten = models.ForeignKey(ProfilPerusahaan, on_delete=models.CASCADE, related_name='catatan_laporan')
    nomor = models.IntegerField()
    judul_id = models.CharField(max_length=300)
    judul_en = models.CharField(max_length=300, blank=True)
    kategori = models.CharField(max_length=30, blank=True, help_text="kas, piutang, utang_bank, pihak_berelasi, kontinjensi, ...")
    penting = models.BooleanField(default=False, help_text="Catatan yang bernilai analisis (bukan kebijakan akuntansi umum)")
    halaman_awal = models.IntegerField(null=True, blank=True)
    halaman_akhir = models.IntegerField(null=True, blank=True)
    teks = models.TextField(blank=True)
    teks_id = models.TextField(blank=True)
    teks_en = models.TextField(blank=True)
    baris_angka = models.JSONField(default=list, blank=True, help_text="[{label, label_en, grup, nilai:[...]}] dari tabel")

    class Meta:
        verbose_name = "Catatan laporan keuangan"
        verbose_name_plural = "Catatan laporan keuangan"
        ordering = ['emiten__emiten', '-dokumen__tanggal_periode', 'nomor']
        unique_together = ['dokumen', 'nomor']
        indexes = [models.Index(fields=['emiten', 'kategori'], name='stock_app_c_emiten__cl_idx')]

    def __str__(self):
        return f"{self.emiten.emiten} catatan {self.nomor}: {self.judul_id}"


# ==========================================
# DOKUMEN RISET MANUAL: berkas apa pun yang diunggah sendiri untuk analisis yang tidak diakomodir sistem
# ==========================================
def _penyimpanan_dokumen_riset():
    """Berkas disimpan di folder DOKUMEN_DIR (default '../dokumen riset', sejajar dengan 'file import')."""
    from django.conf import settings
    from django.core.files.storage import FileSystemStorage
    return FileSystemStorage(location=str(settings.DOKUMEN_DIR))


def _lokasi_dokumen_riset(obj, nama):
    import os
    from django.utils.text import get_valid_filename
    if obj.emiten_id:
        folder = obj.emiten.emiten
    elif obj.cakupan == 'sektor':
        folder = 'sektor/' + (get_valid_filename(obj.sektor) or 'umum')
    else:
        folder = 'makro'
    dasar, ext = os.path.splitext(os.path.basename(nama))
    return f"{folder}/{get_valid_filename(dasar)[:120] or 'dokumen'}{ext.lower()}"


class DokumenRiset(TimeStampedModel):
    """Dokumen yang diunggah sendiri (riset sekuritas, materi public expose, model Excel, artikel, dll.) beserta catatan analisis.
    Dikaitkan ke satu emiten, satu sektor, atau makro/umum. Teksnya dibaca otomatis (OCR untuk pindaian) agar bisa dicari."""
    CAKUPAN = [('emiten', 'Emiten'), ('sektor', 'Sektor'), ('makro', 'Makro / umum')]
    KATEGORI = [
        ('riset_sekuritas', 'Riset sekuritas / analis'),
        ('public_expose', 'Public expose / presentasi'),
        ('paparan_manajemen', 'Paparan / wawancara manajemen'),
        ('berita', 'Berita / artikel'),
        ('regulasi', 'Regulasi / kebijakan'),
        ('data_industri', 'Data industri / asosiasi'),
        ('model_sendiri', 'Model / perhitungan sendiri'),
        ('catatan_analisis', 'Catatan analisis'),
        ('lainnya', 'Lainnya'),
    ]
    STATUS_TEKS = [('menunggu', 'Sedang dibaca'), ('selesai', 'Selesai'), ('kosong', 'Tidak ada teks'), ('gagal', 'Gagal')]

    cakupan = models.CharField(max_length=10, choices=CAKUPAN, default='emiten')
    emiten = models.ForeignKey(ProfilPerusahaan, on_delete=models.CASCADE, null=True, blank=True, related_name='dokumen_riset')
    sektor = models.CharField(max_length=200, blank=True, help_text="Nama sektor (untuk cakupan sektor)")
    judul = models.CharField(max_length=300)
    kategori = models.CharField(max_length=30, choices=KATEGORI, default='lainnya')
    sumber = models.CharField(max_length=200, blank=True, help_text="Penerbit / penulis, mis. Mandiri Sekuritas")
    tanggal_dokumen = models.DateField(null=True, blank=True)
    catatan = models.TextField(blank=True, verbose_name="Catatan / kesimpulan analisis")
    tag = models.CharField(max_length=300, blank=True, help_text="Kata kunci dipisah koma")
    berkas = models.FileField(upload_to=_lokasi_dokumen_riset, storage=_penyimpanan_dokumen_riset, max_length=400, blank=True)
    nama_berkas = models.CharField(max_length=255, blank=True)
    ukuran = models.BigIntegerField(default=0)
    hash_berkas = models.CharField(max_length=64, blank=True)
    teks = models.TextField(blank=True, help_text="Teks hasil baca otomatis (untuk pencarian)")
    status_teks = models.CharField(max_length=10, choices=STATUS_TEKS, default='kosong')
    keterangan_teks = models.CharField(max_length=300, blank=True)

    class Meta:
        verbose_name = "Dokumen riset"
        verbose_name_plural = "Dokumen riset"
        ordering = ['-tanggal_dokumen', '-created_at']
        indexes = [
            models.Index(fields=['emiten', '-tanggal_dokumen'], name='stock_app_dr_emiten_idx'),
            models.Index(fields=['cakupan', 'sektor'], name='stock_app_dr_cakupan_idx'),
        ]

    def clean(self):
        if self.cakupan == 'emiten' and not self.emiten_id:
            raise ValidationError({'emiten': "Pilih emiten untuk dokumen ini."})
        if self.cakupan == 'sektor' and not (self.sektor or '').strip():
            raise ValidationError({'sektor': "Pilih sektor untuk dokumen ini."})
        if not self.berkas and not (self.catatan or '').strip():
            raise ValidationError("Isi salah satu: unggah berkas atau tulis catatan.")

    def __str__(self):
        kepada = self.emiten.emiten if self.emiten_id else (self.sektor or 'Makro')
        return f"{kepada}: {self.judul}"
