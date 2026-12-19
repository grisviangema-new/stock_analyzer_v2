import type { ButtonHTMLAttributes, ReactNode } from 'react'
import { AlertTriangle, Loader2 } from 'lucide-react'
import { keAngka, warnaTanda, type Nilai } from '@/lib/format'
import { href } from '@/lib/router'

/** Kode emiten sebagai tautan ke halaman emitennya. */
export function KodeEmiten({ k }: { k: string }) {
  return <a href={href(`/emiten/${k}`)} className="font-semibold text-sky-700 hover:underline">{k}</a>
}

export function Card({ judul, aksi, children, className = '' }: {
  judul?: ReactNode; aksi?: ReactNode; children: ReactNode; className?: string
}) {
  return (
    <section className={`rounded-lg border border-slate-200 bg-white shadow-sm ${className}`}>
      {(judul || aksi) && (
        <header className="flex items-center justify-between gap-2 border-b border-slate-100 px-4 py-3">
          <h2 className="text-sm font-semibold text-slate-700">{judul}</h2>
          {aksi}
        </header>
      )}
      <div className="p-4">{children}</div>
    </section>
  )
}

const WARNA = {
  abu: 'bg-slate-100 text-slate-700',
  hijau: 'bg-emerald-100 text-emerald-700',
  merah: 'bg-rose-100 text-rose-700',
  kuning: 'bg-amber-100 text-amber-800',
  biru: 'bg-sky-100 text-sky-700',
} as const

export function Badge({ children, warna = 'abu' }: { children: ReactNode; warna?: keyof typeof WARNA }) {
  return <span className={`inline-block rounded px-2 py-0.5 text-xs font-medium ${WARNA[warna]}`}>{children}</span>
}

export function Stat({ label, nilai, sub, tanda }: {
  label: string; nilai: ReactNode; sub?: ReactNode; tanda?: Nilai
}) {
  return (
    <div>
      <div className="text-xs text-slate-500">{label}</div>
      <div className={`text-lg font-semibold ${tanda !== undefined && keAngka(tanda) !== null ? warnaTanda(tanda) : ''}`}>{nilai}</div>
      {sub && <div className="text-xs text-slate-500">{sub}</div>}
    </div>
  )
}

export function Spinner({ teks = 'Memuat…' }: { teks?: string }) {
  return (
    <div className="flex items-center gap-2 py-6 text-sm text-slate-500">
      <Loader2 className="h-4 w-4 animate-spin" /> {teks}
    </div>
  )
}

export function ErrorBox({ error }: { error: unknown }) {
  const pesan = error instanceof Error ? error.message : 'Terjadi galat.'
  return (
    <div className="flex items-start gap-2 rounded-md border border-rose-200 bg-rose-50 p-3 text-sm text-rose-700">
      <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0" /> <span>{pesan}</span>
    </div>
  )
}

export function Empty({ teks = 'Belum ada data.' }: { teks?: string }) {
  return <div className="py-6 text-center text-sm text-slate-400">{teks}</div>
}

/** Tampilkan spinner / galat / kosong lalu isi, dari hasil useQuery. */
export function Muat<T>({ q, children, kosong }: {
  q: { isPending: boolean; error: unknown; data: T | undefined }
  children: (data: T) => ReactNode
  kosong?: string
}) {
  if (q.isPending) return <Spinner />
  if (q.error) return <ErrorBox error={q.error} />
  if (q.data === undefined || (Array.isArray(q.data) && q.data.length === 0)) return <Empty teks={kosong} />
  return <>{children(q.data)}</>
}

export function Button({ varian = 'utama', className = '', ...p }: ButtonHTMLAttributes<HTMLButtonElement> & {
  varian?: 'utama' | 'abu' | 'bahaya'
}) {
  const v = {
    utama: 'bg-sky-600 text-white hover:bg-sky-700',
    abu: 'bg-white text-slate-700 border border-slate-300 hover:bg-slate-50',
    bahaya: 'bg-rose-600 text-white hover:bg-rose-700',
  }[varian]
  return (
    <button
      {...p}
      className={`inline-flex items-center gap-1.5 rounded-md px-3 py-1.5 text-sm font-medium disabled:opacity-50 ${v} ${className}`}
    />
  )
}

export function Tabs<T extends string>({ tabs, aktif, onPilih }: {
  tabs: { id: T; label: string }[]; aktif: T; onPilih: (id: T) => void
}) {
  return (
    <div className="flex gap-1 overflow-x-auto border-b border-slate-200">
      {tabs.map((t) => (
        <button
          key={t.id}
          onClick={() => onPilih(t.id)}
          className={`whitespace-nowrap border-b-2 px-3 py-2 text-sm ${
            t.id === aktif ? 'border-sky-600 font-semibold text-sky-700' : 'border-transparent text-slate-500 hover:text-slate-700'
          }`}
        >
          {t.label}
        </button>
      ))}
    </div>
  )
}

/** Judul halaman, dengan satu kalimat penjelasan opsional (sub) tentang kegunaan halaman. */
export function Judul({ children, aksi, sub }: { children: ReactNode; aksi?: ReactNode; sub?: ReactNode }) {
  return (
    <div className="mb-4 flex flex-wrap items-start justify-between gap-2">
      <div className="min-w-0">
        <h1 className="text-xl font-bold text-slate-800">{children}</h1>
        {sub && <p className="mt-0.5 text-sm text-slate-500">{sub}</p>}
      </div>
      {aksi}
    </div>
  )
}

/** Sub-tab berbentuk pil, untuk tab di dalam tab. */
export function SubTabs<T extends string>({ tabs, aktif, onPilih }: {
  tabs: { id: T; label: string }[]; aktif: T; onPilih: (id: T) => void
}) {
  return (
    <div className="flex flex-wrap gap-1.5">
      {tabs.map((t) => (
        <button
          key={t.id}
          onClick={() => onPilih(t.id)}
          className={`rounded-full border px-3 py-1 text-sm ${
            t.id === aktif ? 'border-sky-600 bg-sky-600 font-medium text-white' : 'border-slate-300 bg-white text-slate-600 hover:bg-slate-50'
          }`}
        >
          {t.label}
        </button>
      ))}
    </div>
  )
}

/** Kotak petunjuk/penjelasan singkat di atas panel. */
export function Petunjuk({ children }: { children: ReactNode }) {
  return <div className="rounded-md border border-sky-100 bg-sky-50 px-3 py-2 text-sm text-sky-900">{children}</div>
}
