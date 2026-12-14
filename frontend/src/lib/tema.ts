import { useEffect, useState } from 'react'

/** Pilihan tema; disimpan di localStorage. Skrip kecil di index.html menerapkannya sebelum React dimuat (tanpa kedipan putih). */
export type Tema = 'terang' | 'gelap' | 'sistem'
const KUNCI = 'tema'
const MEDIA = '(prefers-color-scheme: dark)'

export function temaTersimpan(): Tema {
  try {
    const t = localStorage.getItem(KUNCI)
    return t === 'terang' || t === 'gelap' ? t : 'sistem'
  } catch {
    return 'sistem'
  }
}

export function terapkanTema(t: Tema) {
  const gelap = t === 'gelap' || (t === 'sistem' && window.matchMedia(MEDIA).matches)
  document.documentElement.classList.toggle('dark', gelap)
}

/** [tema, setTema]: menyimpan pilihan dan mengikuti perubahan tema sistem bila 'sistem'. */
export function useTema(): [Tema, (t: Tema) => void] {
  const [tema, setTema] = useState<Tema>(temaTersimpan)
  useEffect(() => {
    terapkanTema(tema)
    try {
      if (tema === 'sistem') localStorage.removeItem(KUNCI)
      else localStorage.setItem(KUNCI, tema)
    } catch { /* penyimpanan diblokir: tetap berlaku untuk sesi ini */ }
    if (tema !== 'sistem') return
    const mq = window.matchMedia(MEDIA)
    const ubah = () => terapkanTema('sistem')
    mq.addEventListener('change', ubah)
    return () => mq.removeEventListener('change', ubah)
  }, [tema])
  return [tema, setTema]
}
