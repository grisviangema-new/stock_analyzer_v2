// Hitungan watchlist / skenario / rencana di sisi frontend (pratinjau saat mengisi form).
// Cermin dari stock_app/management/rencana_hitung.py; angka resmi tetap dihitung backend.
// Berkas ini sengaja tanpa import agar bisa diuji dengan node.

export type Angka = number | null

/** "1.250" -> 1250, "1.250,5" -> 1250,5, "1250.5" -> 1250,5; kosong/tidak valid -> null. */
export function angkaInput(teks: string): Angka {
  const t = teks.trim().replace(/\s/g, '')
  if (t === '') return null
  const x = Number(t.replace(/\.(?=\d{3}(\D|$))/g, '').replace(',', '.'))
  return Number.isFinite(x) ? x : null
}

/** Nilai desimal dari API ("1500.00") -> teks isian ("1500"). */
export function teksInput(v: string | number | null | undefined): string {
  if (v === null || v === undefined || v === '') return ''
  const x = Number(v)
  return Number.isFinite(x) ? String(Math.round(x * 100) / 100) : ''
}

const bulat2 = (x: number) => Math.round(x * 100) / 100

export function jarakPersen(dari: Angka, ke: Angka): Angka {
  if (dari === null || ke === null || dari === 0) return null
  return bulat2(((ke - dari) / Math.abs(dari)) * 100)
}

/** Berapa persen harga masih di atas cut loss (terhadap harga); negatif = sudah menembus. */
export function jarakKeCutLoss(harga: Angka, cutLoss: Angka): Angka {
  if (harga === null || cutLoss === null || harga <= 0) return null
  return bulat2(((harga - cutLoss) / harga) * 100)
}

/** Imbalan : risiko; null bila urutan harga tidak masuk akal. */
export function rasioRisikoImbalan(masuk: Angka, cutLoss: Angka, target: Angka): Angka {
  if (masuk === null || cutLoss === null || target === null) return null
  const risiko = masuk - cutLoss
  const imbalan = target - masuk
  if (risiko <= 0 || imbalan <= 0) return null
  return bulat2(imbalan / risiko)
}

export interface TitikSkenario { harga: Angka; peluang: Angka }

/** Rata-rata target tertimbang peluang; skenario tanpa peluang diabaikan. */
export function nilaiHarapan(daftar: TitikSkenario[]): { nilai: Angka; totalPeluang: number } {
  let p = 0
  let hp = 0
  for (const { harga, peluang } of daftar) {
    if (harga === null || peluang === null || peluang <= 0) continue
    p += peluang
    hp += harga * peluang
  }
  return p > 0 ? { nilai: bulat2(hp / p), totalPeluang: bulat2(p) } : { nilai: null, totalPeluang: 0 }
}

export const URUTAN_SKENARIO = ['BEAR', 'BASE', 'BULL'] as const
export type JenisSkenario = (typeof URUTAN_SKENARIO)[number]

/** Pesan galat per skenario/field untuk urutan harga (bear < base < bull) dan total peluang (<= 100%). */
export function cekSkenario(harga: Partial<Record<JenisSkenario, Angka>>, peluang: Partial<Record<JenisSkenario, Angka>>): Record<string, string> {
  const galat: Record<string, string> = {}
  const ada = URUTAN_SKENARIO.filter((k) => harga[k] !== null && harga[k] !== undefined)
  for (let i = 1; i < ada.length; i++) {
    if ((harga[ada[i]] as number) <= (harga[ada[i - 1]] as number)) {
      galat[ada[i]] = `Target ${ada[i].toLowerCase()} harus lebih tinggi dari target ${ada[i - 1].toLowerCase()}.`
    }
  }
  const total = URUTAN_SKENARIO.reduce((a, k) => a + (peluang[k] ?? 0), 0)
  if (total > 100.0001) galat.peluang = `Total peluang ${bulat2(total)}% melebihi 100%.`
  return galat
}

/** Galat urutan harga untuk rencana (zona beli, cut loss, target); kunci = nama field. */
export function cekUrutanRencana(a: Angka, b: Angka, cut: Angka, t1: Angka, t2: Angka): Record<string, string> {
  const g: Record<string, string> = {}
  if (a !== null && b !== null && a > b) g.zona_beli_atas = 'Batas atas zona beli tidak boleh lebih rendah dari batas bawah.'
  const bawah = a ?? b
  if (cut !== null && bawah !== null && cut >= bawah) g.harga_cut_loss = 'Cut loss harus di bawah zona beli.'
  const atas = b ?? a
  if (t1 !== null && atas !== null && t1 <= atas) g.target_1 = 'Target 1 harus di atas zona beli.'
  if (t1 !== null && t2 !== null && t2 <= t1) g.target_2 = 'Target 2 harus lebih tinggi dari Target 1.'
  if (cut !== null && t1 !== null && cut >= t1 && !g.target_1) g.target_1 = 'Target 1 harus di atas cut loss.'
  return g
}

/** Galat urutan harga untuk watchlist: cut loss < target beli < target jual. */
export function cekUrutanWatchlist(beli: Angka, cut: Angka, jual: Angka): Record<string, string> {
  const g: Record<string, string> = {}
  if (beli !== null && jual !== null && jual <= beli) g.harga_target_jual = 'Target jual harus lebih tinggi dari target beli.'
  if (cut !== null && cut <= 0) g.harga_cut_loss = 'Cut loss harus lebih dari 0.'
  else if (cut !== null && beli !== null && cut >= beli) g.harga_cut_loss = 'Cut loss harus di bawah target beli.'
  else if (cut !== null && jual !== null && cut >= jual) g.harga_cut_loss = 'Cut loss harus di bawah target jual.'
  return g
}
