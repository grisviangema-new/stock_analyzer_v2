import { useState, type ReactNode } from 'react'
import { useDaftar } from '@/hooks/useApi'
import { Badge } from '@/components/ui'
import type { Emiten, TingkatPeringatan } from '@/lib/types'

export const INPUT = 'w-full rounded-md border border-slate-300 px-2 py-1.5 text-sm'

/** Label + isian + pesan galat (dari validasi lokal atau backend). */
export function Kolom({ label, galat, children, className = '' }: {
  label: string; galat?: string | string[] | null; children: ReactNode; className?: string
}) {
  const pesan = Array.isArray(galat) ? galat.join(' ') : galat
  return (
    <label className={`block text-xs text-slate-600 ${className}`}>
      {label}
      {children}
      {pesan && <span className="mt-0.5 block text-rose-600">{pesan}</span>}
    </label>
  )
}

/** Lencana peringatan harga: bahaya = merah, waspada = kuning, baik = hijau. */
export function BadgePeringatan({ tingkat, teks }: { tingkat: TingkatPeringatan | null | undefined; teks: string | null | undefined }) {
  if (!tingkat || !teks) return null
  return <Badge warna={tingkat === 'bahaya' ? 'merah' : tingkat === 'waspada' ? 'kuning' : 'hijau'}>{teks}</Badge>
}

/** Cari emiten dengan mengetik kode/nama. `terpakai` = id emiten yang tidak boleh dipilih (mis. sudah ada di daftar). */
export function PilihEmiten({ nilai, onPilih, terpakai, keterangan = 'sudah ada', galat }: {
  nilai: Emiten | null
  onPilih: (e: Emiten | null) => void
  terpakai?: Set<number>
  keterangan?: string
  galat?: string[] | null
}) {
  const [kata, setKata] = useState('')
  const cari = useDaftar<Emiten>('emiten', { search: kata.trim() }, kata.trim().length >= 2 && !nilai)
  const hasil = (cari.data ?? []).slice(0, 8)
  return (
    <div>
      <label className="text-xs text-slate-600">Emiten (ketik kode atau nama, minimal 2 huruf)</label>
      {nilai ? (
        <div className="mt-1 flex items-center justify-between rounded-md border border-sky-200 bg-sky-50 px-3 py-1.5 text-sm">
          <span><b>{nilai.emiten}</b> <span className="text-slate-600">{nilai.nama}</span></span>
          <button type="button" className="text-xs text-sky-700 hover:underline" onClick={() => { onPilih(null); setKata('') }}>ganti</button>
        </div>
      ) : (
        <div className="relative">
          <input className={INPUT} value={kata} onChange={(e) => setKata(e.target.value)} placeholder="mis. BBCA" autoFocus />
          {kata.trim().length >= 2 && (
            <ul className="absolute z-10 mt-1 max-h-56 w-full overflow-auto rounded-md border border-slate-200 bg-white shadow-lg">
              {cari.isPending && <li className="px-3 py-2 text-sm text-slate-400">Mencari…</li>}
              {!cari.isPending && hasil.length === 0 && <li className="px-3 py-2 text-sm text-slate-400">Tidak ditemukan.</li>}
              {hasil.map((e) => (
                <li key={e.id}>
                  <button type="button" disabled={terpakai?.has(e.id)}
                    className="flex w-full items-center justify-between px-3 py-1.5 text-left text-sm hover:bg-slate-50 disabled:cursor-not-allowed disabled:text-slate-300"
                    onClick={() => onPilih(e)}>
                    <span><b>{e.emiten}</b> {e.nama}</span>
                    {terpakai?.has(e.id) && <span className="text-xs">{keterangan}</span>}
                  </button>
                </li>
              ))}
            </ul>
          )}
        </div>
      )}
      {galat && galat.length > 0 && <p className="mt-1 text-xs text-rose-600">{galat.join(' ')}</p>}
    </div>
  )
}
