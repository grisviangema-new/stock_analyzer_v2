import type { ReactNode } from 'react'
import { judulField } from '@/lib/format'

export interface Kolom<T> {
  kunci: string
  judul?: string
  /** teks bantuan saat kursor di judul kolom (mis. nama lengkap) */
  bantuan?: string
  render?: (baris: T) => ReactNode
  kanan?: boolean
  /** kolom menempel di tepi saat tabel digeser mendatar */
  tetap?: 'kiri' | 'kanan'
}

function tampil(v: unknown): ReactNode {
  if (v === null || v === undefined || v === '') return '—'
  if (typeof v === 'boolean') return v ? 'Ya' : 'Tidak'
  if (Array.isArray(v)) return v.join(', ') || '—'
  if (typeof v === 'object') return JSON.stringify(v)
  const s = String(v)
  return s.length > 80 ? `${s.slice(0, 80)}…` : s
}

const TETAP = {
  kiri: 'sticky left-0 z-10 border-r border-slate-100',
  kanan: 'sticky right-0 z-10 border-l border-slate-100',
}

export default function DataTable<T extends object>({ kolom, baris, onKlik, kunciBaris }: {
  kolom: Kolom<T>[]; baris: T[]; onKlik?: (b: T) => void; kunciBaris: (b: T, i: number) => string | number
}) {
  return (
    <div className="overflow-x-auto rounded-md border border-slate-200">
      <table className="w-full border-collapse text-left text-sm">
        <thead>
          <tr className="bg-slate-50 text-xs font-semibold text-slate-600">
            {kolom.map((k) => (
              <th
                key={k.kunci}
                title={k.bantuan}
                className={`border-b border-slate-200 px-3 py-2.5 ${k.kanan ? 'text-right' : ''} ${k.tetap ? `${TETAP[k.tetap]} bg-slate-50` : ''}`}
              >
                {k.judul ?? judulField(k.kunci)}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {baris.map((b, i) => (
            <tr
              key={kunciBaris(b, i)}
              onClick={onKlik ? () => onKlik(b) : undefined}
              className={`group border-b border-slate-100 last:border-b-0 ${onKlik ? 'cursor-pointer' : ''}`}
            >
              {kolom.map((k) => (
                <td
                  key={k.kunci}
                  className={`bg-white px-3 py-2.5 group-hover:bg-sky-50 ${k.kanan ? 'whitespace-nowrap text-right tabular-nums' : ''} ${k.tetap ? TETAP[k.tetap] : ''}`}
                >
                  {k.render ? k.render(b) : tampil((b as Record<string, unknown>)[k.kunci])}
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}
