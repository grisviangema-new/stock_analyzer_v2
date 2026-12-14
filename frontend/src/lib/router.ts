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
