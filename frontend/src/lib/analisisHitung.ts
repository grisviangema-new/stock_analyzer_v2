// Hitungan murni (tanpa React) untuk formulir proyeksi laba rugi dan valuasi di halaman emiten.
// Dipisah dari komponen supaya mudah diuji. Semua persen berupa angka biasa (12 = 12%).

export type SknId = 'BEAR' | 'BASE' | 'BULL'

export interface MasukanSkenario {
  /** pertumbuhan pendapatan dibanding dasar (%) */
  tumbuh: number | null
  /** margin laba kotor (%): COGS = pendapatan x (1 - margin) */
  marginKotor: number | null
  /** margin laba bersih (%) */
  marginBersih: number | null
}

export interface HasilSkenario {
  pendapatan: number
  cogs: number | null
  labaKotor: number | null
  labaBersih: number
  eps: number | null
}

/** Semua angka dalam satuan penuh (bukan satuan skala laporan). `rasioInduk` = laba pemilik induk / laba bersih konsolidasi. */
export function hitungSkenario(
  dasarPendapatan: number,
  m: MasukanSkenario,
  opsi: { pakaiCogs: boolean; rasioInduk: number; kursIdr: number | null; saham: number | null },
): HasilSkenario | null {
  if (m.tumbuh === null || m.marginBersih === null) return null
  if (opsi.pakaiCogs && m.marginKotor === null) return null
  const pendapatan = dasarPendapatan * (1 + m.tumbuh / 100)
  const cogs = opsi.pakaiCogs && m.marginKotor !== null ? pendapatan * (1 - m.marginKotor / 100) : null
  const labaBersih = pendapatan * (m.marginBersih / 100)
  const eps = opsi.kursIdr !== null && opsi.saham !== null && opsi.saham > 0
    ? (labaBersih * opsi.rasioInduk * opsi.kursIdr) / opsi.saham
    : null
  return { pendapatan, cogs, labaKotor: cogs === null ? null : pendapatan - cogs, labaBersih, eps }
}

const batas = (x: number, lo: number, hi: number) => Math.min(hi, Math.max(lo, x))
const bulat1 = (x: number) => Math.round(x * 10) / 10

/** Saran awal tiga skenario dari kinerja historis (bisa diubah pengguna). Bear/Bull = Base -/+ 5 poin pertumbuhan dan -/+ 2 poin margin. */
export function saranSkenario(tumbuh: number | null, marginKotor: number | null, marginBersih: number | null): Record<SknId, MasukanSkenario> {
  const g = bulat1(batas(tumbuh ?? 5, -30, 60))
  const mk = marginKotor === null ? null : bulat1(batas(marginKotor, 0, 100))
  const mb = bulat1(batas(marginBersih ?? 5, -50, 100))
  const buat = (dg: number, dm: number): MasukanSkenario => ({
    tumbuh: bulat1(g + dg),
    marginKotor: mk === null ? null : bulat1(batas(mk + dm, 0, 100)),
    marginBersih: bulat1(mb + dm),
  })
  return { BEAR: buat(-5, -2), BASE: buat(0, 0), BULL: buat(5, 2) }
}

// ---------------------------------------------------------------- valuasi

export interface MasukanMetode { k: string; label: string; bantuan: string; satuan: string }

export interface DefMetode {
  id: string
  nama: string
  /** penjelasan satu kalimat: kapan dipakai */
  ringkas: string
  rumus: string
  masukan: MasukanMetode[]
  /** true = tidak ada kalkulator; nilai intrinsik diisi langsung dari hitungan di luar */
  manual?: boolean
}

export const METODE: DefMetode[] = [
  { id: 'RELATIVE_PE', nama: 'Relative P/E', ringkas: 'Laba per saham dikali PER yang Anda anggap wajar. Cocok untuk perusahaan yang labanya stabil.',
    rumus: 'EPS × PER target',
    masukan: [
      { k: 'eps', label: 'EPS', bantuan: 'laba per saham setahun', satuan: 'Rp' },
      { k: 'per', label: 'PER target', bantuan: 'mis. rata-rata PER historis', satuan: 'x' },
    ] },
  { id: 'RELATIVE_PBV', nama: 'Relative P/BV', ringkas: 'Nilai buku per saham dikali PBV wajar. Umum untuk bank dan perusahaan padat aset.',
    rumus: 'BVPS × PBV target',
    masukan: [
      { k: 'bvps', label: 'BVPS', bantuan: 'nilai buku per saham', satuan: 'Rp' },
      { k: 'pbv', label: 'PBV target', bantuan: 'mis. rata-rata PBV historis', satuan: 'x' },
    ] },
  { id: 'JUSTIFIED_PBV', nama: 'Justified P/BV (ROE)', ringkas: 'PBV wajar diturunkan dari ROE, pertumbuhan, dan imbal hasil yang diminta. Cocok untuk bank.',
    rumus: 'BVPS × (ROE − g) ÷ (k − g)',
    masukan: [
      { k: 'bvps', label: 'BVPS', bantuan: 'nilai buku per saham', satuan: 'Rp' },
      { k: 'roe', label: 'ROE berkelanjutan', bantuan: 'persen per tahun', satuan: '%' },
      { k: 'g', label: 'Pertumbuhan jangka panjang (g)', bantuan: 'persen per tahun', satuan: '%' },
      { k: 'k', label: 'Imbal hasil yang diminta (k)', bantuan: 'persen per tahun', satuan: '%' },
    ] },
  { id: 'GRAHAM', nama: 'Graham (akar EPS × BVPS)', ringkas: 'Rumus konservatif Benjamin Graham untuk saham dengan laba dan nilai buku positif.',
    rumus: '√(22,5 × EPS × BVPS)',
    masukan: [
      { k: 'eps', label: 'EPS', bantuan: 'laba per saham setahun', satuan: 'Rp' },
      { k: 'bvps', label: 'BVPS', bantuan: 'nilai buku per saham', satuan: 'Rp' },
    ] },
  { id: 'PETER_LYNCH', nama: 'Peter Lynch (PEG = 1)', ringkas: 'PER wajar dianggap sama dengan pertumbuhan laba (%). Cocok untuk saham bertumbuh.',
    rumus: 'EPS × pertumbuhan laba (%)',
    masukan: [
      { k: 'eps', label: 'EPS', bantuan: 'laba per saham setahun', satuan: 'Rp' },
      { k: 'growth', label: 'Pertumbuhan laba', bantuan: 'persen per tahun, wajar 5–25', satuan: '%' },
    ] },
  { id: 'DDM', nama: 'Dividend Discount Model', ringkas: 'Nilai sekarang dari dividen yang tumbuh stabil. Cocok untuk pembayar dividen konsisten.',
    rumus: 'DPS × (1 + g) ÷ (k − g)',
    masukan: [
      { k: 'dps', label: 'DPS', bantuan: 'dividen per saham setahun', satuan: 'Rp' },
      { k: 'g', label: 'Pertumbuhan dividen (g)', bantuan: 'persen per tahun', satuan: '%' },
      { k: 'k', label: 'Imbal hasil yang diminta (k)', bantuan: 'persen per tahun', satuan: '%' },
    ] },
  { id: 'DCF', nama: 'Discounted Cash Flow', ringkas: 'Arus kas bebas 5 tahun ke depan ditambah nilai akhir, didiskonto ke hari ini (per saham).',
    rumus: 'Σ FCF(1+g₁)ᵗ ÷ (1+r)ᵗ + nilai akhir',
    masukan: [
      { k: 'fcf', label: 'FCF per saham sekarang', bantuan: 'arus kas bebas ÷ saham beredar', satuan: 'Rp' },
      { k: 'g1', label: 'Pertumbuhan FCF 5 tahun (g₁)', bantuan: 'persen per tahun', satuan: '%' },
      { k: 'gt', label: 'Pertumbuhan akhir (gₜ)', bantuan: 'setelah tahun ke-5, 2–4', satuan: '%' },
      { k: 'r', label: 'Tingkat diskonto (r)', bantuan: 'persen per tahun', satuan: '%' },
    ] },
  { id: 'EV_EBITDA', nama: 'EV/EBITDA', ringkas: 'Hitung di luar (EBITDA × multiple − utang bersih, dibagi saham), lalu isi hasil per lembarnya.', rumus: '(EBITDA × multiple − utang bersih) ÷ saham', masukan: [], manual: true },
  { id: 'RNAV', nama: 'RNAV (properti)', ringkas: 'Nilai aset bersih setelah revaluasi, dihitung di luar lalu diisi per lembar saham.', rumus: 'NAV revaluasi ÷ saham', masukan: [], manual: true },
  { id: 'SOTP', nama: 'Sum of the Parts', ringkas: 'Jumlah nilai tiap lini bisnis, dihitung di luar lalu diisi per lembar saham.', rumus: 'Σ nilai segmen ÷ saham', masukan: [], manual: true },
]

export function cariMetode(id: string): DefMetode | undefined {
  return METODE.find((m) => m.id === id)
}

type Nilai = number | null | undefined
const ada = (x: Nilai): x is number => x !== null && x !== undefined && Number.isFinite(x)

/** Nilai intrinsik per lembar (Rp) atau null bila masukan belum lengkap / tidak memenuhi syarat rumus. */
export function hitungIntrinsik(metode: string, v: Record<string, Nilai>): number | null {
  const g = (k: string): number | null => (ada(v[k]) ? (v[k] as number) : null)
  switch (metode) {
    case 'RELATIVE_PE': {
      const eps = g('eps'), per = g('per')
      return eps !== null && per !== null && eps > 0 && per > 0 ? eps * per : null
    }
    case 'RELATIVE_PBV': {
      const b = g('bvps'), p = g('pbv')
      return b !== null && p !== null && b > 0 && p > 0 ? b * p : null
    }
    case 'JUSTIFIED_PBV': {
      const b = g('bvps'), roe = g('roe'), gg = g('g'), k = g('k')
      if (b === null || roe === null || gg === null || k === null || b <= 0 || k <= gg) return null
      const hasil = (b * (roe - gg)) / (k - gg)
      return hasil > 0 ? hasil : null
    }
    case 'GRAHAM': {
      const eps = g('eps'), b = g('bvps')
      return eps !== null && b !== null && eps > 0 && b > 0 ? Math.sqrt(22.5 * eps * b) : null
    }
    case 'PETER_LYNCH': {
      const eps = g('eps'), gr = g('growth')
      return eps !== null && gr !== null && eps > 0 && gr > 0 ? eps * gr : null
    }
    case 'DDM': {
      const dps = g('dps'), gg = g('g'), k = g('k')
      if (dps === null || gg === null || k === null || dps <= 0 || k <= gg) return null
      return (dps * (1 + gg / 100)) / ((k - gg) / 100)
    }
    case 'DCF': {
      const fcf = g('fcf'), g1 = g('g1'), gt = g('gt'), r = g('r')
      if (fcf === null || g1 === null || gt === null || r === null || fcf <= 0 || r <= gt || r <= 0) return null
      let pv = 0
      let arus = fcf
      for (let t = 1; t <= 5; t++) {
        arus *= 1 + g1 / 100
        pv += arus / (1 + r / 100) ** t
      }
      const akhir = (arus * (1 + gt / 100)) / ((r - gt) / 100)
      return pv + akhir / (1 + r / 100) ** 5
    }
    default:
      return null
  }
}

export interface HasilMos {
  mos: number | null
  upside: number | null
  hargaBeliIdeal: number | null
}

/** Sama dengan Valuasi.save() di backend: MOS = (intrinsik − harga) / intrinsik. */
export function hitungMos(intrinsik: number | null, harga: number | null, targetMos: number | null): HasilMos {
  if (intrinsik === null || harga === null || intrinsik <= 0) {
    return { mos: null, upside: null, hargaBeliIdeal: intrinsik !== null && targetMos !== null ? intrinsik * (1 - targetMos / 100) : null }
  }
  return {
    mos: ((intrinsik - harga) / intrinsik) * 100,
    upside: harga > 0 ? ((intrinsik - harga) / harga) * 100 : null,
    hargaBeliIdeal: targetMos !== null ? intrinsik * (1 - targetMos / 100) : null,
  }
}
