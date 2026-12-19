import { useEffect, useState } from 'react'

// Router sederhana berbasis hash (#/emiten/BBCA). Tanpa library tambahan.
function bacaHash(): string {
  const h = window.location.hash.replace(/^#/, '')
  return h === '' ? '/' : h
}

export function useRoute(): string {
  const [path, setPath] = useState(bacaHash)
  useEffect(() => {
    const onChange = () => setPath(bacaHash())
    window.addEventListener('hashchange', onChange)
    return () => window.removeEventListener('hashchange', onChange)
  }, [])
  return path
}

export function navigate(path: string): void {
  window.location.hash = path
}

export function href(path: string): string {
  return `#${path}`
}

/** Cocokkan pola seperti "/emiten/:kode" dan kembalikan parameternya (atau null). */
export function cocok(pola: string, path: string): Record<string, string> | null {
  const ps = pola.split('/').filter(Boolean)
  const xs = path.split('?')[0].split('/').filter(Boolean)
  if (ps.length !== xs.length) return null
  const out: Record<string, string> = {}
  for (let i = 0; i < ps.length; i++) {
    if (ps[i].startsWith(':')) out[ps[i].slice(1)] = decodeURIComponent(xs[i])
    else if (ps[i] !== xs[i]) return null
  }
  return out
}

/** Parameter query pada hash, mis. "#/data/breakdown?emiten=PSAB" -> queryParam('emiten') = 'PSAB'. */
export function queryParam(nama: string): string {
  const q = bacaHash().split('?')[1] ?? ''
  return new URLSearchParams(q).get(nama) ?? ''
}

/** Alamat halaman Data Manual untuk satu jenis data; bila sedang di halaman emiten, otomatis disaring ke emiten itu. */
export function hrefData(resource: string, kode?: string): string {
  const k = kode ?? /^\/emiten\/([^/?]+)/.exec(bacaHash())?.[1]
  return `#/data/${resource}${k ? `?emiten=${encodeURIComponent(k)}` : ''}`
}

/**
 * State tab yang ikut tersimpan di alamat (#/makro?tab=sektor), jadi tab tidak hilang saat halaman
 * di-refresh dan alamatnya bisa disimpan/dibagikan. Memakai replaceState agar tombol Back tetap
 * kembali ke halaman sebelumnya, bukan ke tab sebelumnya.
 */
export function useTabUrl<T extends string>(nama: string, bawaan: T, pilihan: readonly T[]): [T, (v: T) => void] {
  const baca = (): T => {
    const v = queryParam(nama) as T
    return pilihan.includes(v) ? v : bawaan
  }
  const [nilai, setNilai] = useState<T>(baca)
  useEffect(() => {
    const onChange = () => setNilai(baca())
    window.addEventListener('hashchange', onChange)
    return () => window.removeEventListener('hashchange', onChange)
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [])
  const ubah = (v: T) => {
    setNilai(v)
    const [jalur, q = ''] = bacaHash().split('?')
    const p = new URLSearchParams(q)
    if (v === bawaan) p.delete(nama)
    else p.set(nama, v)
    const s = p.toString()
    history.replaceState(null, '', `#${jalur}${s ? `?${s}` : ''}`)
  }
  return [nilai, ubah]
}

const KUNCI_TERAKHIR = 'emiten_terakhir'

/** Emiten yang terakhir dibuka (maks. 6), disimpan di browser untuk akses cepat di menu samping. */
export function bacaEmitenTerakhir(): string[] {
  try {
    const v = JSON.parse(localStorage.getItem(KUNCI_TERAKHIR) ?? '[]')
    return Array.isArray(v) ? v.filter((x): x is string => typeof x === 'string').slice(0, 6) : []
  } catch { return [] }
}

export function catatEmitenTerakhir(kode: string): void {
  const k = kode.toUpperCase()
  const daftar = [k, ...bacaEmitenTerakhir().filter((x) => x !== k)].slice(0, 6)
  try { localStorage.setItem(KUNCI_TERAKHIR, JSON.stringify(daftar)) } catch { /* abaikan */ }
  window.dispatchEvent(new Event('emiten-terakhir'))
}
