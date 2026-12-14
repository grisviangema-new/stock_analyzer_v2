import { angka, judulField, keAngka } from '@/lib/format'

function nilaiTeks(v: unknown): string {
  if (v === null || v === undefined || v === '') return '—'
  if (typeof v === 'boolean') return v ? 'Ya' : 'Tidak'
  if (typeof v === 'number' || (typeof v === 'string' && /^-?\d+(\.\d+)?$/.test(v))) {
    const x = keAngka(v as string | number)
    return x === null ? String(v) : angka(x, 2)
  }
  if (Array.isArray(v)) return v.join(', ') || '—'
  if (typeof v === 'object') return JSON.stringify(v)
  return String(v)
}

/** Daftar label–nilai untuk objek apa pun; kunci teknis disembunyikan. */
export default function Kv({ data, sembunyi = [] }: { data: Record<string, unknown> | null | undefined; sembunyi?: string[] }) {
  if (!data) return <div className="py-3 text-sm text-slate-400">Belum ada data.</div>
  const skip = new Set(['id', 'created_at', 'updated_at', ...sembunyi])
  const item = Object.entries(data).filter(([k, v]) => !skip.has(k) && !k.endsWith('_id') && (v === null || typeof v !== 'object' || Array.isArray(v)))
  if (item.length === 0) return <div className="py-3 text-sm text-slate-400">Belum ada data.</div>
  return (
    <dl className="grid gap-x-6 gap-y-2 sm:grid-cols-2 lg:grid-cols-3">
      {item.map(([k, v]) => (
        <div key={k} className="min-w-0">
          <dt className="text-xs text-slate-500">{judulField(k)}</dt>
          <dd className="whitespace-pre-line break-words text-sm font-medium">{nilaiTeks(v)}</dd>
        </div>
      ))}
    </dl>
  )
}
