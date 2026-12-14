// Penghitung rumus aman (tanpa eval) untuk isian angka: mendukung + - * / ( ) dan pemisah ribuan.
// Mengikuti format Indonesia: titik = ribuan, koma = desimal.
// Contoh: "1200+350+75", "(1.500.000-250.000)/2", "12,5*4", "0,125*8".
// Angka dengan titik yang bukan pola ribuan (mis. "12.5" atau "0.125") ditolak dengan pesan jelas,
// bukan ditebak, supaya tidak ada angka keuangan yang salah baca diam-diam.
// Bila titik dan koma muncul bersamaan, yang terakhir dianggap desimal ("1,234.5" juga diterima).

export type HasilHitung = { ok: true; nilai: number } | { ok: false; pesan: string }

class Galat extends Error {}

function bacaAngka(tok: string): number {
  const titik = (tok.match(/\./g) ?? []).length
  const koma = (tok.match(/,/g) ?? []).length
  let s = tok
  if (titik > 0 && koma > 0) {
    const desimal = tok.lastIndexOf('.') > tok.lastIndexOf(',') ? '.' : ','
    const ribuan = desimal === '.' ? ',' : '.'
    s = tok.split(ribuan).join('').replace(desimal, '.')
  } else if (titik > 0) {
    if (!/^[1-9]\d{0,2}(\.\d{3})+$/.test(tok)) {
      throw new Galat(`"${tok}": titik dipakai untuk ribuan (1.234.567); untuk desimal pakai koma (12,5)`)
    }
    s = tok.split('.').join('')
  } else if (koma > 1) {
    if (!/^[1-9]\d{0,2}(,\d{3})+$/.test(tok)) throw new Galat(`Format angka "${tok}" tidak jelas`)
    s = tok.split(',').join('')
  } else if (koma === 1) {
    s = tok.replace(',', '.')
  }
  const n = Number(s)
  if (!Number.isFinite(n)) throw new Galat(`"${tok}" bukan angka`)
  return n
}

export function hitung(teks: string): HasilHitung {
  const src = teks.replace(/[\s_]/g, '').replace(/×/g, '*').replace(/÷/g, '/')
  if (src === '') return { ok: false, pesan: 'Kosong' }
  const tokens = src.match(/\d[\d.,]*|\.\d+|[-+*/()]|./g) ?? []
  let i = 0

  const lihat = () => tokens[i]
  const ambil = () => tokens[i++]

  function ekspresi(): number {
    let v = suku()
    while (lihat() === '+' || lihat() === '-') {
      const op = ambil()
      const r = suku()
      v = op === '+' ? v + r : v - r
    }
    return v
  }
  function suku(): number {
    let v = faktor()
    while (lihat() === '*' || lihat() === '/') {
      const op = ambil()
      const r = faktor()
      if (op === '/' && r === 0) throw new Galat('Dibagi nol')
      v = op === '*' ? v * r : v / r
    }
    return v
  }
  function faktor(): number {
    const t = ambil()
    if (t === undefined) throw new Galat('Rumus belum lengkap')
    if (t === '-') return -faktor()
    if (t === '+') return faktor()
    if (t === '(') {
      const v = ekspresi()
      if (ambil() !== ')') throw new Galat('Kurung belum ditutup')
      return v
    }
    if (/^[\d.]/.test(t)) return bacaAngka(t)
    throw new Galat(`Karakter "${t}" tidak dikenali`)
  }

  try {
    const nilai = ekspresi()
    if (i < tokens.length) throw new Galat(`Karakter "${tokens[i]}" tidak dikenali`)
    if (!Number.isFinite(nilai) || Math.abs(nilai) > 9e15) throw new Galat('Angka terlalu besar')
    return { ok: true, nilai }
  } catch (e) {
    return { ok: false, pesan: e instanceof Galat ? e.message : 'Rumus tidak valid' }
  }
}

/** Teks angka baku (titik desimal, tanpa pemisah ribuan, tanpa artefak floating point). */
export function angkaBaku(n: number): string {
  const s = n.toFixed(8).replace(/\.?0+$/, '')
  return s === '-0' || s === '' ? '0' : s
}

/** Teks angka untuk kotak isian (koma desimal, tanpa ribuan) dari angka. */
export function angkaTeksId(n: number): string {
  return angkaBaku(n).replace('.', ',')
}

/** Ubah angka baku dari API ("1234.5000") menjadi teks isian ("1234,5"). */
export function dariApi(teks: string): string {
  const t = teks.includes('.') ? teks.replace(/\.?0+$/, '') : teks
  return t.replace('.', ',')
}

/** True bila teks sudah berupa angka polos format Indonesia (tanpa ribuan/rumus). */
export function angkaPolos(teks: string): boolean {
  return /^-?\d+(,\d+)?$/.test(teks.trim())
}

/** Hasil hitung() dari isian formulir, atau null bila kosong / tidak valid. */
export function nilaiIsian(t: string | null | undefined): number | null {
  if (t === undefined || t === null || t.trim() === '') return null
  const h = hitung(t)
  return h.ok ? h.nilai : null
}

/** Angka -> teks isian formulir (format Indonesia), dibulatkan; kosong bila bukan angka. */
export function teksIsian(x: number | null | undefined, desimal = 2): string {
  return x === null || x === undefined || !Number.isFinite(x) ? '' : angkaTeksId(Math.round(x * 10 ** desimal) / 10 ** desimal)
}

/** Tepat 2 desimal (batas DecimalField di server); toFixed menghindari artefak seperti 124191594.34999999. */
export function duaDesimal(x: number): string {
  return x.toFixed(2)
}
