export type Nilai = string | number | null | undefined

export function keAngka(n: Nilai): number | null {
  if (n === null || n === undefined || n === '') return null
  const x = typeof n === 'number' ? n : Number(n)
  return Number.isFinite(x) ? x : null
}

const KOSONG = '—'

export function angka(n: Nilai, desimal = 2): string {
  let x = keAngka(n)
  if (x === null) return KOSONG
  if (Math.abs(x) < 0.5 * 10 ** -desimal) x = 0 // hindari tampilan "-0"
  return x.toLocaleString('id-ID', { maximumFractionDigits: desimal, minimumFractionDigits: 0 })
}

export function persen(n: Nilai, desimal = 2): string {
  const x = keAngka(n)
  return x === null ? KOSONG : `${angka(x, desimal)}%`
}

/** Rupiah ringkas: 1,2 T / 350 M / 12 jt. Input dianggap rupiah penuh. */
export function rupiah(n: Nilai): string {
  const x = keAngka(n)
  if (x === null) return KOSONG
  const a = Math.abs(x)
  const s = x < 0 ? '-' : ''
  if (a >= 1e12) return `${s}Rp ${angka(a / 1e12, 2)} T`
  if (a >= 1e9) return `${s}Rp ${angka(a / 1e9, 2)} M`
  if (a >= 1e6) return `${s}Rp ${angka(a / 1e6, 2)} jt`
  return `${s}Rp ${angka(a, 0)}`
}

/** Jumlah lembar saham: "12,35 miliar" / "850 juta" / "1.250.000". */
export function lembar(n: Nilai): string {
  const x = keAngka(n)
  if (x === null) return KOSONG
  if (Math.abs(x) >= 1e9) return `${angka(x / 1e9, 2)} miliar`
  if (Math.abs(x) >= 1e6) return `${angka(x / 1e6, 1)} juta`
  return angka(x, 0)
}

/** Angka besar ringkas tanpa simbol mata uang (untuk nilai laporan yang sudah berskala). */
export function ringkas(n: Nilai): string {
  const x = keAngka(n)
  if (x === null) return KOSONG
  const a = Math.abs(x)
  const s = x < 0 ? '-' : ''
  if (a >= 1e12) return `${s}${angka(a / 1e12, 2)} T`
  if (a >= 1e9) return `${s}${angka(a / 1e9, 2)} M`
  if (a >= 1e6) return `${s}${angka(a / 1e6, 2)} jt`
  return `${s}${angka(a, 2)}`
}

export function tanggal(s: string | null | undefined): string {
  if (!s) return KOSONG
  const d = new Date(s.length <= 10 ? `${s}T00:00:00` : s)
  if (Number.isNaN(d.getTime())) return s
  return d.toLocaleDateString('id-ID', { day: 'numeric', month: 'short', year: 'numeric' })
}

/** "Nov 26" (bulan + tahun 2 digit) untuk sumbu grafik. */
export function bulanTahun(s: string | null | undefined): string {
  if (!s) return KOSONG
  const d = new Date(s.length <= 10 ? `${s}T00:00:00` : s)
  if (Number.isNaN(d.getTime())) return s
  return d.toLocaleDateString('id-ID', { month: 'short', year: '2-digit' })
}

/** "nama_field_ini" -> "Nama field ini" */
export function judulField(k: string): string {
  const t = k.replace(/_/g, ' ')
  return t.charAt(0).toUpperCase() + t.slice(1)
}

/** Kelas warna untuk angka positif/negatif. */
export function warnaTanda(n: Nilai): string {
  const x = keAngka(n)
  if (x === null || x === 0) return 'text-slate-500'
  return x > 0 ? 'text-emerald-600' : 'text-rose-600'
}

/** Uang yang disimpan dalam satuan `skala` (mis. 1000000000 = miliar) -> teks mudah dibaca: "Rp 17,84 triliun", "Rp 350 miliar", "Rp 12 juta". */
export function uang(n: Nilai, skala: Nilai = 1, mataUang = 'IDR'): string {
  const x = keAngka(n)
  if (x === null) return KOSONG
  const penuh = x * (keAngka(skala) ?? 1)
  const a = Math.abs(penuh)
  const s = penuh < 0 ? '-' : ''
  const awal = mataUang === 'USD' ? 'US$ ' : 'Rp '
  if (a >= 1e12) return `${s}${awal}${angka(a / 1e12, 2)} triliun`
  if (a >= 1e9) return `${s}${awal}${angka(a / 1e9, a >= 1e11 ? 0 : 1)} miliar`
  if (a >= 1e6) return `${s}${awal}${angka(a / 1e6, 1)} juta`
  return `${s}${awal}${angka(a, 0)}`
}

/** Penjelasan singkat skala untuk judul: 1000000000 -> "miliar". */
export function namaSkala(skala: Nilai): string {
  const k = keAngka(skala) ?? 1
  return ({ 1: 'rupiah penuh', 1e3: 'ribu', 1e6: 'juta', 1e9: 'miliar', 1e12: 'triliun' } as Record<number, string>)[k] ?? String(k)
}

export type UnitUang = 'otomatis' | 'juta' | 'miliar' | 'triliun'
export const PEMBAGI_UNIT = { juta: 1e6, miliar: 1e9, triliun: 1e12 } as const

/** Satuan sumbu otomatis dari nilai terbesar (nilai dalam mata uang penuh). */
export function pilihUnit(maksAbs: number, mataUang: string): 'juta' | 'miliar' | 'triliun' {
  if (mataUang === 'USD') return maksAbs >= 1e10 ? 'miliar' : 'juta'
  if (maksAbs >= 5e12) return 'triliun'
  if (maksAbs >= 5e8) return 'miliar'
  return 'juta'
}

/** "IDR, dalam miliar" / "USD, dalam jutaan" untuk judul sumbu. */
export function judulUnit(mataUang: string, unit: 'juta' | 'miliar' | 'triliun'): string {
  return `${mataUang}, dalam ${unit === 'juta' ? 'jutaan' : unit}`
}

/** Tanggal hari ini "YYYY-MM-DD" menurut zona waktu lokal (nilai default input type="date"). */
export function hariIniIso(): string {
  const d = new Date()
  return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`
}

/** Daftar teks unik (tanpa kosong), terurut. */
export function unikUrut(a: (string | null | undefined)[]): string[] {
  return [...new Set(a.filter((x): x is string => Boolean(x)))].sort((x, y) => x.localeCompare(y, 'id'))
}
