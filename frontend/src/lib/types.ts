// Bentuk data dari backend. Decimal dikirim sebagai string; gunakan keAngka() di format.ts untuk menghitung.
// Komentar "@serializer X" dipakai skrip pemeriksa untuk mencocokkan nama field dengan backend.
export type Desimal = string | null

export interface Emiten {
  // @serializer ProfilPerusahaanRingkasSerializer
  id: number
  emiten: string
  nama: string
  sektor: string | null
  kelompok_usaha: string
  jenis_saham: string
  jenis_saham_display: string
  is_syariah: boolean
  is_aktif: boolean
}

export interface KlasifikasiOpsi {
  // @serializer KlasifikasiIndustriSerializer
  id: number
  label: string
}

export interface KlasifikasiDetail {
  // @serializer KlasifikasiIndustriSerializer
  id: number
  label: string
  sektor: string
  subsektor: string
  industri: string
  subindustri: string
}

export interface Watchlist {
  // @serializer WatchlistSahamSerializer
  id: number
  emiten: number
  emiten_kode: string
  emiten_nama: string
  status: string
  status_display: string
  jenis: 'TRADING' | 'INVESTASI'
  jenis_display: string
  prioritas: number
  alasan: string
  zona_beli_bawah: Desimal
  zona_beli_atas: Desimal
  harga_cut_loss: Desimal
  target_1: Desimal
  target_2: Desimal
  alokasi_persen: Desimal
  horizon: string
  kondisi_keluar: string
  catatan_evaluasi: string
  tanggal_masuk: string
  tanggal_tinjau: string | null
  harga_terakhir: Desimal
  selisih_ke_zona_beli_persen: number | null
  harga_masuk_acuan: number | null
  jarak_cut_loss_persen: number | null
  potensi_target_1_persen: number | null
  potensi_target_2_persen: number | null
  rasio_risiko_imbalan: number | null
  posisi_lot: number | null
  skenario: SkenarioItem[]
  nilai_harapan: number | null
  potensi_nilai_harapan_persen: number | null
  total_peluang: number
  peringatan: string | null
  peringatan_tingkat: TingkatPeringatan | null
}

export type TingkatPeringatan = 'bahaya' | 'waspada' | 'baik'

/** Satu skenario harga (dari watchlist.skenario). */
export interface SkenarioItem {
  id: number
  skenario: 'BEAR' | 'BASE' | 'BULL'
  skenario_display: string
  harga_target: Desimal
  probabilitas: Desimal
  horizon_bulan: number | null
  asumsi: string
  potensi_persen: number | null
}

export interface RencanaRingkas {
  id: number
  jenis: string
  jenis_display: string
  status: string
  status_display: string
  harga_cut_loss: Desimal
  target_1: Desimal
  target_2: Desimal
  alokasi_persen: Desimal
  horizon: string
  jarak_cut_loss_persen: number | null
  potensi_target_1_persen: number | null
  selisih_bobot_persen: number | null
}

export interface PosisiPortofolio {
  // @serializer PosisiPortofolioSerializer
  id: number
  emiten: number
  emiten_kode: string
  emiten_nama: string
  sektor: string | null
  jumlah_lot: number
  harga_rata_rata: Desimal
  tanggal_beli: string | null
  catatan: string
  harga_terakhir: Desimal
  jumlah_lembar: number
  nilai_modal: number | null
  nilai_pasar: number | null
  untung_rugi: number | null
  untung_rugi_persen: number | null
  bobot_persen: number | null
  rencana: RencanaRingkas | null
  peringatan: string | null
  peringatan_tingkat: TingkatPeringatan | null
}

export interface Valuasi {
  // @serializer ValuasiSerializer
  id: number
  emiten: number
  emiten_kode: string
  tanggal_valuasi: string
  nama_skenario: string
  metode: string
  metode_display: string
  nilai_intrinsik: Desimal
  harga_pasar_saat_ini: Desimal
  margin_of_safety: number | null
  upside: number | null
  harga_beli_ideal: Desimal
  is_aktif: boolean
}

export interface Kejadian {
  // @serializer KejadianPerusahaanSerializer
  id: number
  emiten: number
  emiten_kode: string
  aset: number | null
  aset_nama: string | null
  judul: string
  kategori: string
  kategori_display: string
  status: string
  status_display: string
  arah_dampak: string
  arah_dampak_display: string
  tanggal_mulai: string
  tanggal_selesai_estimasi: string | null
  tanggal_selesai_aktual: string | null
  ringkasan: string
  terlambat: boolean
}

export interface Teknikal {
  // @serializer AnalisisTeknikalSerializer
  id: number
  emiten: number
  emiten_kode: string
  tanggal_analisis: string
  timeframe: string
  status: string
  status_display: string
  harga_saat_analisis: Desimal
  support_harga: Desimal
  resistance_harga: Desimal
  area_entry: string
  target_profit: string
  stop_loss: Desimal
  risk_reward_ratio: number | null
}

export interface Makro {
  // @serializer PeristiwaMakroSerializer
  id: number
  judul_peristiwa: string
  tanggal_peristiwa: string
  kategori: string
  kategori_display: string
  horizon_waktu: string
  status: string
  status_display: string
  tingkat_dampak: string
  tingkat_dampak_display: string
  narasi_utama: string
  dampak_level_1: string
  dampak_level_2: string
  dampak_level_3: string
  horizon_waktu_display: string
  sektor_diuntungkan: number[]
  sektor_dirugikan: number[]
  sektor_diuntungkan_detail: KlasifikasiDetail[]
  sektor_dirugikan_detail: KlasifikasiDetail[]
  emiten_terkait: number[]
  emiten_terkait_kode: string[]
  url_sumber: string
}

export interface Sektor {
  // @serializer AnalisisSektorSerializer
  id: number
  nama_sektor: string
  tanggal_analisis: string
  fase_siklus: string
  fase_siklus_display: string
  outlook: string
  outlook_display: string
  katalis_positif: string
  katalis_negatif: string
  kesimpulan: string
  klasifikasi_idx: number[]
  top_picks: number[]
  peristiwa_makro: number[]
  top_picks_kode: string[]
  peristiwa_makro_judul: string[]
}

export interface Dashboard {
  tanggal: string
  makro_aktif: Makro[]
  sektor_terbaru: Sektor[]
  watchlist_siap_beli: Watchlist[]
  watchlist_per_status: Record<string, number>
  valuasi_peluang: Valuasi[]
  kejadian_estimasi_meleset: Kejadian[]
  teknikal_aktif: Teknikal[]
}

export interface Pasar {
  harga: Desimal | number | null
  tanggal_harga: string | null
  per: number | null
  pbv: number | null
  dividend_yield_persen: number | null
  basis_laporan?: string | null
  dianualisasi?: boolean | null
  eps_tahunan?: number | null
  bvps?: number | null
  jumlah_saham?: number | null
  eps_disesuaikan?: number | null
  per_disesuaikan?: number | null
  catatan: string[] | string | null
}

export interface KpiNilai {
  nama: string
  satuan: string
  arah_baik: string
  nilai: number | string | null
  tanggal_data: string | null
}

export interface RingkasanEmiten {
  profil: {
    id: number
    emiten: string
    nama: string
    kelompok_usaha: string
    kelompok_usaha_display: string
    papan_pencatatan_display: string
    tipe_laporan: string
    adalah_keuangan: boolean
    is_syariah: boolean
    is_aktif: boolean
    klasifikasi_detail: { sektor?: string; subsektor?: string; industri?: string } | null
    [k: string]: unknown
  }
  harga_terakhir: { tanggal: string; close: Desimal } | null
  laporan_terbaru: Record<string, unknown> | null
  pasar: Pasar
  spesifik: Record<string, number | null>
  kpi_terbaru: Record<string, KpiNilai>
  dividen_terakhir: Record<string, unknown> | null
  valuasi_aktif: Valuasi[]
  kejadian_aktif: Kejadian[]
  jumlah_aset_operasional: number
  hsc: HscItem | null
  analisis_kualitatif_terbaru: Record<string, unknown> | null
  analisis_teknikal_terbaru: Teknikal | null
  bandarmologi_terbaru: Record<string, unknown> | null
  watchlist: Watchlist | null
}

export interface TrenItem {
  laporan_id: number
  tahun: number
  periode: string
  periode_laporan: string
  mata_uang: string
  skala: string
  sumber: string
  pendapatan_total: Desimal
  laba_bersih_induk: Desimal
  total_aset: Desimal
  total_ekuitas_induk: Desimal
  net_margin_persen: number | null
  roe_tahunan_persen: number | null
  roa_tahunan_persen: number | null
  eps_tahunan: number | null
  bvps: number | null
  yoy_pendapatan_persen: number | null
  yoy_laba_persen: number | null
}

export interface TimelineItem {
  tipe: string
  id: number
  kejadian_id: number
  tanggal: string
  judul: string
  ringkasan: string
  kategori: string
  status: string
  arah_dampak: string
  estimasi_selesai: string | null
  terlambat: boolean
}

export interface KpiSeri {
  kpi: { id: number; kode: string; nama: string; satuan: string; arah_baik: string }
  seri: { tanggal_data: string; nilai: string; aset: number | null; sumber_tipe: string }[]
}

export interface AsetDetail {
  id: number
  nama: string
  jenis: string
  komoditas: string
  lokasi: string
  status: string
  deskripsi: string
  kepemilikan_persen: Desimal
  metrik_terbaru: Record<string, unknown>
  umur_cadangan_tahun: number | null
  umur_cadangan_proven_tahun: number | null
  estimasi_nilai_lahan_rp: Desimal
}

export interface BandingBaris {
  emiten: string
  nama: string
  kelompok_usaha: string
  tipe_laporan: string
  sektor: string | null
  laporan: {
    id: number; tahun: number; periode: string; periode_laporan: string; mata_uang: string; skala: string
  } | null
  umum: Record<string, number | string | null> | null
  pasar: Partial<Pasar>
  spesifik: Record<string, number | null>
  kpi: Record<string, KpiNilai>
}

export interface Banding {
  filter: Record<string, unknown>
  periode_sama: boolean
  tipe_laporan: string[]
  peringkat: Record<string, unknown>
  baris: BandingBaris[]
}

export interface NilaiMakro {
  // @serializer NilaiMakroSerializer
  id: number
  indikator: number
  indikator_kode: string
  indikator_nama: string
  satuan: string
  tanggal_data: string
  minggu_mulai: string
  nilai: string
  sumber_tipe: string
  sumber_tipe_display: string
  catatan: string
}

export interface PerubahanMakro {
  selisih: number
  persen: number | null
}

export interface IndikatorRingkas {
  id: number
  kode: string
  nama: string
  kategori: string
  kategori_display: string
  satuan: string
  sumber: string
  frekuensi_asli: string
  deskripsi: string
  is_aktif: boolean
  terakhir_sinkron: string | null
  status_sinkron: string
  pesan_sinkron: string
  ada_data: boolean
  nilai: number | null
  tanggal_data: string | null
  minggu_mulai: string | null
  hari_sejak_data: number | null
  usang: boolean
  perubahan: Record<string, PerubahanMakro | null>
  tertinggi_52w: number | null
  terendah_52w: number | null
  posisi_52w_persen: number | null
  seri: { minggu: string; nilai: number }[]
}

export interface RingkasanMakro {
  tanggal: string
  indikator: IndikatorRingkas[]
}

// ---------- Screener & Nilai Wajar (metodologi Cheat Sheet) ----------
export type KodeKriteria =
  | 'pertumbuhan_laba' | 'kas_tumbuh' | 'ekuitas_tumbuh' | 'npm' | 'per' | 'pbv' | 'pcf' | 'der' | 'roe'

export interface ScreenerBaris {
  emiten: string
  nama: string
  kelompok_usaha: string
  sektor: string | null
  subsektor: string | null
  harga: number | null
  tanggal_harga: string | null
  periode_acuan: string
  peg?: number | null
  peg_label?: string | null
  growth_acuan_persen?: number | null
  per: number | null
  pbv: number | null
  pcf: number | null
  der: number | null
  roe_persen: number | null
  npm_persen: number | null
  pertumbuhan_laba_persen: number | null
  /** true = lulus (hijau), false = tidak lulus, null = data kosong / tidak berlaku */
  kriteria: Record<KodeKriteria, boolean | null>
  jumlah_lulus: number
  jumlah_dinilai: number
  mos_rata_persen: number | null
  jumlah_metode_cocok: number
  /** true bila laporan acuan belum Q4 (angka laba rugi dianualisasi) */
  dianualisasi: boolean
  mata_uang: string
  /** umur harga terakhir (hari) */
  hari_harga: number | null
  /** periode laporan acuan berakhir lebih dari setahun lalu */
  laporan_lama: boolean
  /** YoY dalam mata uang laporan; persen null + label bila basis <= 0 atau mata uang berbeda */
  laba_yoy_persen: number | null
  laba_yoy_label: string | null
  pendapatan_yoy_persen: number | null
  pendapatan_yoy_label: string | null
  laba_ytd_persen: number | null
  laba_ytd_label: string | null
  pendapatan_ytd_persen: number | null
  pendapatan_ytd_label: string | null
  /** CAGR dari data FY penuh, berakhir di FY ini */
  cagr_fy_akhir: number | null
  cagr_laba_3_persen: number | null
  cagr_laba_5_persen: number | null
  cagr_pendapatan_3_persen: number | null
  cagr_pendapatan_5_persen: number | null
  cagr_laba_3_label: string | null
  cagr_laba_5_label: string | null
  cagr_pendapatan_3_label: string | null
  cagr_pendapatan_5_label: string | null
  /** nilai di balik tiap kriteria (persen atau kali) */
  nilai_kriteria: Record<KodeKriteria, number | null>
}

export interface ScreenerRespons {
  jumlah_dianalisis: number
  jumlah_cocok: number
  ditampilkan: number
  harga_terbaru: string | null
  jumlah_harga_usang: number
  jumlah_laporan_lama: number
  kriteria: { kode: KodeKriteria; nama: string }[]
  data: ScreenerBaris[]
}

export interface MetodeNilaiWajar {
  metode: string
  nama: string
  nilai_wajar: number | null
  mos_persen: number | null
  potensi_persen: number | null
  label: 'UNDERVALUED' | 'SLIGHTLY UNDERVALUED' | 'OVERVALUED' | null
  memenuhi_mos: boolean | null
  cocok: boolean | null
  catatan: string
  asumsi: Record<string, number | null>
}

export interface PegRincian { kode: string; nama: string; growth_persen: number | null; growth_dipakai_persen: number | null; peg: number | null; label: string | null }
export interface PegPerTahun { periode: string; harga: number | null; eps: number | null; per: number | null }

export interface PegHasil {
  harga: number | null
  per: number | null
  growth_acuan_persen: number | null
  peg: number | null
  label: 'SANGAT MURAH' | 'MURAH' | 'WAJAR' | 'AGAK MAHAL' | 'MAHAL' | null
  per_wajar: number | null
  harga_wajar_peg1: number | null
  potensi_persen: number | null
  payout_persen: number | null
  batas_growth_persen: number
  per_rata3: number | null
  per_sekarang: number | null
  per_tahun: PegPerTahun[]
  rincian: PegRincian[]
  catatan: string
}

export interface NilaiWajarRespons {
  peg?: PegHasil
  emiten: string
  nama: string
  tersedia: boolean
  detail?: string
  harga?: number | null
  tanggal_harga?: string | null
  periode_acuan?: string
  dianualisasi?: boolean
  eps?: number | null
  bvps?: number | null
  saham?: number | null
  eps_disesuaikan?: number | null
  per_disesuaikan?: number | null
  cfps?: number | null
  dps?: number | null
  laba_cagr?: number | null
  pertumbuhan?: { pendapatan: number | null; laba: number | null; kas: number | null; ekuitas: number | null }
  metrik?: Record<string, number | boolean | null>
  skrining?: {
    kriteria: { kode: KodeKriteria; nama: string; nilai: number | null; lulus: boolean | null }[]
    jumlah_lulus: number
    jumlah_dinilai: number
    jumlah_total: number
  }
  nilai_wajar?: {
    harga: number | null
    metode: MetodeNilaiWajar[]
    rata_mos_persen: number | null
    jumlah_metode_cocok: number
    param: Record<string, number>
  }
  riwayat?: {
    periode: string; pendapatan: number | null; laba: number | null; ekuitas: number | null
    kas: number | null; cfo: number | null; roe_persen: number | null
    eps: number | null; bvps: number | null; dps: number | null
    growth_pendapatan: number | null; growth_laba: number | null; growth_eps: number | null; growth_ekuitas: number | null
    npm_persen: number | null; der: number | null; per: number | null; pbv: number | null
  }[]
  rasio_historis?: { per: RasioHistoris | null; pbv: RasioHistoris | null }
}

export interface RasioHistoris {
  n: number; n_awal?: number; dibuang?: number[]; rata: number; std: number; sekarang: number | null; z: number | null; minimum: number; maksimum: number
  /** null = level <= 0 (rata-rata - k x std) sehingga tidak bermakna */
  level: Record<'minus2' | 'minus1' | 'rata' | 'plus1' | 'plus2', number | null>
  harga: Record<'minus2' | 'minus1' | 'rata' | 'plus1' | 'plus2', number | null>
}

// ---------- tren keuangan lengkap (/emiten/<KODE>/keuangan/) ----------

export type BlokAngka = Record<string, number | null>

export interface PeriodeKeuangan {
  laporan_id: number | null
  tahun: number
  periode: string
  bulan: number
  label: string
  periode_laporan: string | null
  mata_uang: string
  skala: number | string | null
  laba_rugi: BlokAngka
  neraca: BlokAngka
  arus_kas: BlokAngka
  laba_rugi_kuartal: BlokAngka
  arus_kas_kuartal: BlokAngka
  rasio: BlokAngka
  /** dasar pembanding pertumbuhan: periode sama tahun lalu, atau tahun penuh (disetahunkan), atau tidak ada */
  yoy_basis?: 'periode_sama' | 'fy' | null
  fcf_perkiraan?: boolean
  tanpa_beban_bunga?: boolean
  /** kurs Rp per 1 unit mata uang laporan yang dicantumkan emiten (laporan non-rupiah dari file IDX) */
  kurs_laporan?: number | null
  /** diisi di frontend saat konversi: mata uang & kurs laporan asli */
  mata_uang_asli?: string
  kurs?: number | null
}

export interface InfoRasio {
  kunci: string
  nama: string
  kelompok: string
  satuan: '%' | 'x' | 'hari'
  arah_baik: 'naik' | 'turun' | 'netral'
  penjelasan: string
  berlaku: boolean
}

export interface PemeriksaanKesehatan { kunci: string; nama: string; nilai: number | null; lulus: boolean | null; ambang: string }

export interface KeuanganRespons {
  emiten: string
  nama: string
  tersedia: boolean
  detail?: string
  kelompok_usaha?: string
  rasio_standar?: boolean
  mata_uang?: string
  mata_uang_asli?: string[]
  kurs?: { pasangan: string; nilai: number; tanggal: string; sumber: string } | null
  katalog_rasio?: InfoRasio[]
  periode?: PeriodeKeuangan[]
  kesehatan?: {
    periode: string
    f_score: { skor: number; dinilai: number; total: number; tafsir: string; komponen: { kode: string; nama: string; lulus: boolean | null }[] }
    pemeriksaan: { daftar: PemeriksaanKesehatan[]; lulus: number; dinilai: number; label: string }
  }
}

// ---------- Segmen & eksposur kurs ----------
export interface SegmenBaris {
  nama: string
  nominal: number
  persen: number | null
  kuantitas: number | null
  satuan: string | null
  harga_rata_rata: number | null
  persen_pembanding: number | null
  selisih_pangsa_pp: number | null
  pertumbuhan_persen: number | null
}
export interface BlokKontribusi {
  item: 'PENJUALAN' | 'COGS' | 'ASET' | 'LIABILITAS'
  kategori: 'PRODUK' | 'GEOGRAFI' | 'PELANGGAN' | 'MATA_UANG' | 'LAINNYA'
  total: number
  cakupan_persen: number | null
  segmen: SegmenBaris[]
  konsentrasi: { top1_persen: number | null; top3_persen: number | null; hhi: number | null; label: 'TINGGI' | 'SEDANG' | 'RENDAH' | null }
}
export interface SkenarioKurs {
  rupiah_melemah_persen: number
  delta_pendapatan: number
  delta_biaya: number
  delta_bunga: number
  delta_laba_sebelum_pajak: number
  delta_laba_persen: number | null
  revaluasi_utang: number
}
export interface Sensitivitas {
  mata_uang_pelapor: string
  mata_uang_terpapar: string
  pangsa_pendapatan_persen: number
  pangsa_biaya_persen: number | null
  pangsa_utang_persen: number | null
  skenario: SkenarioKurs[]
  posisi: 'MENDAPAT_MANFAAT' | 'TERPAPAR' | 'NETRAL'
  catatan: string[]
  asumsi: string
}
export interface PangsaMataUang {
  persen: Record<string, number>
  kategori: string
  tidak_diketahui_persen: number
  cakupan_persen: number | null
}
export interface CatatanPdfSegmen {
  dokumen_id: number
  periode: string
  tanggal: string | null
  lebih_baru_dari_breakdown: boolean
  kurs_pdf?: KursPdf | null
  pendapatan_pdf?: PendapatanPdf | null
  galat_kurs_pdf?: string | null
  catatan: {
    id: number; nomor: number; judul_id: string; kategori: 'segmen' | 'mata_uang_asing'
    halaman_awal: number | null; halaman_akhir: number | null; teks: string
    parsed: PdfMataUangParsed | PdfSegmenParsed | null
  }[]
}
/** Ringkasan eksposur kurs dari seluruh catatan PDF; semua angka dalam satuan penuh mata uang pelapor. */
export interface KursPdf {
  mata_uang_pelapor: 'IDR' | 'USD' | null
  satuan_pdf: number | null
  laba_bersih: number | null
  posisi: {
    periode: string | null; nama: string; neto: number; arah: 'ASET' | 'LIABILITAS'
    dampak: { rupiah_melemah_persen: number; dampak: number }[]
    dampak_laba_bersih_persen: number[] | null
    per_mata_uang: { kode: string; neto_eq: number | null; aset_eq: number | null; liab_eq: number | null }[]
    cocok: boolean | null
    hanya_aset?: boolean
  } | null
  manajemen: {
    bentuk?: 'kalimat' | 'tabel'; keandalan?: 'tinggi' | 'sedang' | 'rendah' | null
    persen: number; sasaran: string | null; melemah: number; menguat: number
    melemah_laba_bersih_persen: number | null; menguat_laba_bersih_persen: number | null
    pembanding: { rendah: number | null; tinggi: number | null } | null; kutipan: string | null
  } | null
  pendapatan: { ekspor_persen: number | null; domestik_persen: number | null; tidak_dirinci_persen: number | null; cocok: boolean | null } | null
  pernyataan: {
    lindung_alami: boolean; dominan: string | null; rupiah_diakui: string[] | null; ada_derivatif: boolean; kutipan: string | null
  } | null
  kesimpulan: string | null
  peringatan: string[]
}
export interface PendapatanKelompok { nominal: number; persen: number | null; pembanding: number | null }
export interface PendapatanPdf {
  baris: { pihak: string; produk: string; wilayah: string | null; rincian: string | null; nominal: number; pembanding: number | null }[]
  total: number; total_pembanding: number | null; cocok: boolean | null
  ringkas: {
    wilayah: Record<string, PendapatanKelompok>
    produk: Record<string, PendapatanKelompok>
    pihak: Record<string, PendapatanKelompok>
    produk_wilayah: { produk: string; wilayah: string; nominal: number; persen: number | null }[]
    cakupan_wilayah_persen: number
  }
  satuan_pdf: number
  mata_uang: 'IDR' | 'USD' | null
}
export interface PdfMataUangParsed {
  format: 'kolom' | 'kolom_eq' | 'baris'
  mata_uang_pelapor: 'IDR' | 'USD' | null
  periode: string | null
  mata_uang: { kode: string; aset_asli: number | null; liab_asli: number | null; aset_eq: number | null; liab_eq: number | null
    neto_asli?: number | null; neto_eq?: number | null; kurs_implisit?: number | null }[]
  total: { aset_eq: number | null; liab_eq: number | null; neto_eq: number | null }
  terpapar: { nama: string; aset_eq: number; liab_eq: number; neto_eq: number } | null
  sensitivitas: { rupiah_melemah_persen: number; dampak: number }[] | null
  cocok: boolean | null
  peringatan: string[]
}
export interface PdfSegmenParsed {
  mata_uang: 'IDR' | 'USD' | null
  periode: string | null
  produk: { nama: string; pendapatan?: number; beban_pokok?: number; aset?: number; liabilitas?: number; laba?: number }[]
  geografi: { nama: string; pendapatan: number | null }[]
  konsolidasi: { pendapatan?: number; beban_pokok?: number; aset?: number; liabilitas?: number; laba?: number }
  cocok: { pendapatan?: boolean }
  peringatan: string[]
}
export interface SegmenRespons {
  tersedia: boolean
  pesan?: string
  catatan_pdf?: CatatanPdfSegmen | null
  periode_tersedia: { id: number; label: string; tahun: number; periode: string; mata_uang: string }[]
  periode?: { id: number; label: string; mata_uang: string; skala: number; pembanding: string | null }
  kontribusi: BlokKontribusi[]
  margin_segmen: { kategori: string; segmen: { nama: string; penjualan: number; cogs: number; laba_kotor: number; margin_persen: number | null }[] }[]
  negara_terbesar: { nama: string; persen: number | null; konsentrasi: BlokKontribusi['konsentrasi'] } | null
  eksposur?: {
    pangsa: Partial<Record<'PENJUALAN' | 'COGS' | 'ASET' | 'LIABILITAS', PangsaMataUang>>
    proksi: Partial<Record<'PENJUALAN' | 'COGS', PangsaMataUang>>
    proksi_dipakai: ('PENJUALAN' | 'COGS')[]
    sensitivitas: Sensitivitas | null
    kesimpulan: string | null
  }
  riwayat?: {
    id: number; label: string; mata_uang: string
    pendapatan_usd_persen: number | null; pendapatan_idr_persen: number | null
    biaya_usd_persen: number | null; biaya_idr_persen: number | null
    utang_usd_persen: number | null
    negara_terbesar: string | null; negara_terbesar_persen: number | null
  }[]
  kurs?: { pasangan: string; nilai: number; tanggal: string; sumber: string } | null
}

// ---------- Laporan sektoral ----------
export interface SektoralItem { kunci: string; label: string; jenis: 'angka' | 'persen' | 'uang'; satuan?: string }
export interface SektoralGrup { judul: string; item: SektoralItem[] }
export interface SektoralTurunanDef {
  kunci: string; label: string; satuan: string; arah_baik: 'tinggi' | 'rendah' | 'netral'; penjelasan: string
}
export interface SektoralPeriode {
  id: number; rekaman_id: number; label: string; tahun: number; periode: string; bulan: number | null; mata_uang: string; skala: number
  nilai: Record<string, number | null>; turunan: Record<string, number | null>; catatan: string
}
export interface SektoralRespons {
  tersedia: boolean
  pesan?: string
  kelompok: string
  kelompok_label: string
  judul?: string
  resource?: string
  jenis_contoh?: string
  grup?: SektoralGrup[]
  turunan_def?: SektoralTurunanDef[]
  periode: SektoralPeriode[]
}

// ---------- Kinerja per aset & simulator aset baru ----------
export interface AsetRiwayat { label: string; pendapatan: number | null; cogs: number | null; aset: number | null }
export interface AsetKinerjaItem {
  aset_id: number; nama: string; jenis: string | null; status: string | null; komoditas: string
  pendapatan: number | null; cogs: number | null; laba_kotor: number | null; margin_kotor: number | null
  aset: number | null; liabilitas: number | null; kontribusi_pendapatan: number | null
  pendapatan_setahun: number | null; cogs_setahun: number | null; perputaran_aset: number | null
  laba_kotor_atas_aset: number | null; pembiayaan_atas_aset: number | null
  kapasitas: number | null; kapasitas_satuan: string | null; kapasitas_jenis: string | null; utilisasi: number | null
  pendapatan_per_kapasitas: number | null; cogs_per_kapasitas: number | null; aset_per_kapasitas: number | null
  riwayat: AsetRiwayat[]
}
export interface PatokanAset {
  jumlah_aset: number; aset: string[]; kapasitas_satuan: string; jenis: string | null
  utilisasi: number | null; harga_per_unit: number | null; biaya_per_unit: number | null
  pendapatan_per_kapasitas: number | null; cogs_per_kapasitas: number | null; capex_per_kapasitas: number | null
  margin_kotor: number | null; catatan: string
}
export interface AsetKinerjaRespons {
  tersedia: boolean
  pesan?: string
  jumlah_aset?: number
  aset_berkapasitas?: number
  periode_tersedia: { id: number; label: string; tahun: number; periode: string; mata_uang: string }[]
  periode?: { id: number; label: string; bulan: number; mata_uang: string }
  total_penjualan?: number | null
  pendapatan_tertaut?: number
  cakupan_pendapatan?: number | null
  aset?: AsetKinerjaItem[]
  aset_tanpa_keuangan?: string[]
  patokan?: PatokanAset | null
  patokan_semua?: PatokanAset | null
  catatan?: string
}
export interface SimulasiTahun {
  tahun: number; tahun_operasi: number; utilisasi: number; volume: number; pendapatan: number
  biaya_variabel: number; biaya_tetap: number; ebitda: number; penyusutan: number; ebit: number; bunga: number
  laba_sebelum_pajak: number; pajak: number; laba_bersih: number; cicilan_pokok: number; sisa_utang: number
  fcf_proyek: number; fcf_ekuitas: number; dscr: number | null
}
export interface SimulasiRingkasan {
  npv_proyek: number; npv_ekuitas: number; irr_proyek: number | null; irr_ekuitas: number | null
  payback_proyek_tahun: number | null; payback_ekuitas_tahun: number | null
  modal_sendiri: number; utang_baru: number; capex: number; tahun_stabil: number
  pendapatan_stabil: number; ebitda_stabil: number; laba_bersih_stabil: number; bunga_stabil: number
  roi_ekuitas_stabil: number | null; roic_stabil: number | null; margin_ebitda_stabil: number | null
  dscr_min: number | null; laba_bersih_total: number
}
export interface SimulasiProForma {
  sumber_modal_sendiri: string
  der_sebelum?: number | null; der_sesudah?: number | null; der_sesudah_stabil?: number | null
  utang_berbunga_sebelum?: number; utang_berbunga_sesudah?: number
  kas_sebelum?: number | null; kas_sesudah?: number | null
  utang_neto_sebelum?: number | null; utang_neto_sesudah?: number | null
  utang_neto_per_ebitda_sebelum?: number | null; utang_neto_per_ebitda_sesudah_stabil?: number | null
  penjualan_sebelum: number | null; penjualan_tambahan_stabil: number; penjualan_naik_persen: number | null
  ebitda_sebelum: number | null; ebitda_tambahan_stabil: number; ebitda_naik_persen: number | null
  laba_bersih_sebelum: number | null; laba_bersih_tambahan_stabil: number; laba_bersih_naik_persen: number | null
}
export interface SimulasiRespons {
  siap: boolean
  pesan?: string
  pesan_patokan?: string
  mata_uang?: string | null
  parameter?: Record<string, number | string>
  tahunan?: SimulasiTahun[]
  ringkasan?: SimulasiRingkasan
  pro_forma?: SimulasiProForma | null
  sensitivitas?: { harga_faktor: number; utilisasi_faktor: number; npv: number; irr: number | null }[][]
  peringatan?: string[]
  patokan?: PatokanAset | null
  dasar?: { label: string; mata_uang: string } | null
  diisi_dari_patokan?: string[]
}

// ---------- Konsentrasi kepemilikan (HSC) ----------
export interface HscItem {
  // @serializer KonsentrasiKepemilikanSerializer
  id: number
  emiten: number
  emiten_kode: string
  nama_emiten: string
  arti_tanda: string
  tanggal_data: string
  tanggal_pengumuman: string | null
  nomor_pengumuman: string
  konsentrasi_top10: string
  baru: boolean
  tanda: string
}
export interface HscImporRespons {
  nomor: string | null
  tanggal_data: string | null
  tanggal_pengumuman: string | null
  jumlah_baris: number
  tersimpan: number
  diperbarui: number
  tidak_dikenal: string[]
  peringatan: string[]
  kering: boolean
}

// ---------- Impor data (proses latar) ----------
export interface TugasKatalog {
  kunci: string
  judul: string
  keterangan: string
  perintah: string
  bisa_kering: boolean
}
export interface TugasLangkah {
  kunci: string
  judul: string
  status: 'menunggu' | 'berjalan' | 'ok' | 'gagal'
  detik: number | null
  galat: string
}
export interface TugasJob {
  id: number
  status: 'berjalan' | 'selesai' | 'ada_galat'
  kering: boolean
  log: string
  mulai: string
  selesai: string | null
  langkah: TugasLangkah[]
}
export interface JenisBerkas {
  kunci: string; judul: string; ekstensi: string[]; kode: null | 'opsional' | 'subfolder'; ulang: boolean; periode: boolean; petunjuk: string
  berkas: { nama: string; ukuran: number; diubah: number }[]
}
export interface BerkasImporRespons { jenis: JenisBerkas[]; sibuk: boolean }
export interface TugasImporRespons {
  katalog: TugasKatalog[]
  urutan_semua: string[]
  job: TugasJob | null
}

// ---------- Direksi, komisaris & anak perusahaan ----------
export interface BoardMemberItem {
  // @serializer BoardMemberSerializer
  id: number
  emiten: number
  emiten_kode: string
  posisi_display: string
  nama: string
  posisi: string
  mulai_menjabat: string | null
  is_aktif: boolean
  latar_belakang_dan_pengalaman: string | null
  catatan_analisis: string
}
export interface AnakPerusahaanItem {
  // @serializer AnakPerusahaanSerializer
  id: number
  emiten: number
  emiten_kode: string
  jenis_display: string
  jenis: string
  nama: string
  bidang_usaha: string
  lokasi: string
  mata_uang: string
  jumlah_aset: string
  satuan: string
  status_operasi: string
  tahun_komersil: number | null
  persentase_kepemilikan: string
  catatan_analisis: string
}

// ---------- Radar pasar ----------
export interface RadarPerubahan { kode: string; persen: number; close: number }
export interface RadarSektor { sektor: string; jumlah: number; '1w': number | null; '1m': number | null; ytd: number | null }
export interface RadarLaporan {
  kode: string; nama: string; tahun: number; periode: string; tanggal_rilis: string; mata_uang: string
  laba: number | null; laba_yoy: number | null; pendapatan: number | null; pendapatan_yoy: number | null
}
export interface RadarRespons {
  tanggal_harga: string | null
  jumlah_emiten: number
  naik_turun: Record<string, { naik: number; turun: number; tetap: number }>
  gainers: Record<string, RadarPerubahan[]>
  losers: Record<string, RadarPerubahan[]>
  sektor: RadarSektor[]
  laporan_terbaru: RadarLaporan[]
  hsc: { tanggal_data: string | null; jumlah: number; baru: number }
  kesehatan: {
    emiten_aktif: number; dengan_klasifikasi: number; kelompok_terisi: number; dengan_jenis_saham: number
    dengan_laporan: number; harga_terakhir: string | null; makro_terakhir: string | null; hsc_terakhir: string | null
    cakupan_laporan: CakupanLaporan
  }
}
export interface CakupanLaporan {
  periode: string | null; emiten_aktif: number; sudah: number; belum: number; persen: number | null
  sebaran: { label: string; jumlah: number }[]; kode_belum: string[]
}

// ---------- Statistik KPI ----------
export interface KpiStatSeri {
  kode: string
  nama: string
  satuan: string
  arah_baik: 'TINGGI' | 'RENDAH' | 'NETRAL' | string
  deskripsi: string
  aset: string | null
  n: number
  memadai: boolean
  rata: number
  median: number
  std: number | null
  batas: { plus1: number; minus1: number; plus2: number; minus2: number } | null
  minimum: number
  maksimum: number
  terakhir: { tanggal: string; nilai: number; z: number | null }
  posisi: { kode: string; label: string; kesan: 'baik' | 'waspada' | 'normal' | 'netral' | string }
  titik: { tanggal: string; nilai: number; z: number | null }[]
  per_tahun: { tahun: number; n: number; rata: number; min: number; maks: number; perubahan_persen: number | null; vs_rata: number | null }[]
}
export interface KpiStatistikRespons { emiten: string; nama: string; kelompok_usaha: string; kpi: KpiStatSeri[] }


// ---- Dokumen PDF (catatan laporan keuangan, laporan tahunan, surat)
export interface DokumenPdf {
  id: number; emiten: number; emiten_kode: string; jenis: 'laporan_keuangan' | 'surat' | 'annual_report'; jenis_display: string
  tahun: number | null; periode: string; tanggal_periode: string | null; judul: string; nama_berkas: string; jumlah_halaman: number
  jumlah_catatan: number
}
export interface CatatanLaporan {
  id: number; emiten_kode: string; dokumen: number; nomor: number; judul_id: string; judul_en: string; kategori: string; penting: boolean
  halaman_awal: number | null; halaman_akhir: number | null; tahun: number | null; periode: string; jumlah_baris_angka: number; cuplikan: string
}
export interface BarisAngka { label: string; label_en: string; grup: string; nilai: number[] }
export interface CatatanLaporanDetail extends CatatanLaporan { teks: string; teks_id: string; teks_en: string; baris_angka: BarisAngka[] }
export interface HalamanDokumen { id: number; dokumen: number; nomor: number; bab: string; cuplikan: string; teks: string; teks_id: string; teks_en: string }

export interface DokumenRiset {
  // @serializer DokumenRisetSerializer
  id: number
  cakupan: 'emiten' | 'sektor' | 'makro'
  cakupan_display: string
  emiten: number | null
  emiten_kode: string | null
  sektor: string
  judul: string
  kategori: string
  kategori_display: string
  sumber: string
  tanggal_dokumen: string | null
  catatan: string
  tag: string
  nama_berkas: string
  ukuran: number
  hash_berkas: string
  status_teks: 'menunggu' | 'selesai' | 'kosong' | 'gagal'
  status_teks_display: string
  keterangan_teks: string
  ada_berkas: boolean
  panjang_teks: number
  cuplikan: string
  created_at: string
  updated_at: string
}

export type JenisAsetLain = 'KAS' | 'VALAS' | 'DEPOSITO' | 'OBLIGASI' | 'REKSADANA' | 'EMAS' | 'KRIPTO' | 'LAINNYA'

export interface AsetLain {
  // @serializer AsetLainSerializer
  id: number
  jenis: JenisAsetLain
  jenis_display: string
  nama: string
  institusi: string
  mata_uang: string
  jumlah: Desimal
  harga_per_unit: Desimal
  kurs_idr: Desimal
  nilai_modal_idr: Desimal
  bunga_persen: Desimal
  pajak_bunga_persen: Desimal
  tanggal_mulai: string | null
  tanggal_jatuh_tempo: string | null
  catatan: string
  nilai_asal: number | null
  nilai_idr: number | null
  untung_rugi: number | null
  untung_rugi_persen: number | null
  bunga_bersih_per_tahun: number | null
  bunga_berjalan: number | null
  nilai_saat_jatuh_tempo: number | null
  hari_ke_jatuh_tempo: number | null
  peringatan: string | null
  peringatan_tingkat: TingkatPeringatan | null
}
