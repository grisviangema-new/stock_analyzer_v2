import { useState, type FormEvent, type ReactNode } from 'react'
import { BarChart3, BookOpen, Building2, Database, FileUp, Filter, Globe, LineChart, LayoutDashboard, Menu, Monitor, Moon, Scale, Search, Star, Sun, X } from 'lucide-react'
import { href } from '@/lib/router'
import { useTema, type Tema } from '@/lib/tema'

const MENU = [
  { path: '/', label: 'Dashboard', ikon: LayoutDashboard, awal: '' },
  { path: '/emiten', label: 'Emiten', ikon: Building2, awal: '/emiten' },
  { path: '/watchlist', label: 'Watchlist', ikon: Star, awal: '/watchlist' },
  { path: '/makro', label: 'Makro & Sektor', ikon: Globe, awal: '/makro' },
  { path: '/panduan', label: 'Panduan Sektor', ikon: BookOpen, awal: '/panduan' },
  { path: '/kpi', label: 'Kinerja KPI', ikon: LineChart, awal: '/kpi' },
  { path: '/screener', label: 'Screener', ikon: Filter, awal: '/screener' },
  { path: '/banding', label: 'Bandingkan', ikon: Scale, awal: '/banding' },
  { path: '/impor', label: 'Impor Data', ikon: FileUp, awal: '/impor' },
  { path: '/data', label: 'Data Manual', ikon: Database, awal: '/data' },
]

const PILIHAN_TEMA: { id: Tema; label: string; ikon: typeof Sun }[] = [
  { id: 'terang', label: 'Terang', ikon: Sun },
  { id: 'gelap', label: 'Gelap', ikon: Moon },
  { id: 'sistem', label: 'Ikuti sistem', ikon: Monitor },
]

/** Tombol tiga pilihan tema; pilihan disimpan di browser. */
function PilihTema({ tema, setTema }: { tema: Tema; setTema: (t: Tema) => void }) {
  return (
    <div role="radiogroup" aria-label="Tema" className="inline-flex rounded-md border border-slate-200 bg-slate-50 p-0.5">
      {PILIHAN_TEMA.map(({ id, label, ikon: Ikon }) => (
        <button
          key={id} type="button" role="radio" aria-checked={tema === id} title={`Tema: ${label}`} aria-label={label}
          onClick={() => setTema(id)}
          className={`rounded p-1.5 ${tema === id ? 'bg-white text-sky-600 shadow-sm' : 'text-slate-500 hover:text-slate-700'}`}
        >
          <Ikon className="h-3.5 w-3.5" />
        </button>
      ))}
    </div>
  )
}

function aktif(path: string, m: (typeof MENU)[number]): boolean {
  return m.awal === '' ? path === '/' : path === m.awal || path.startsWith(`${m.awal}/`)
}

export default function Layout({ path, children }: { path: string; children: ReactNode }) {
  const [buka, setBuka] = useState(false)
  const [tema, setTema] = useTema()
  const nav = (
    <nav className="flex flex-col gap-1 p-3">
      {MENU.map((m) => {
        const Ikon = m.ikon
        return (
          <a
            key={m.path}
            href={href(m.path)}
            onClick={() => setBuka(false)}
            className={`flex items-center gap-2 rounded-md px-3 py-2 text-sm ${
              aktif(path, m) ? 'bg-sky-50 font-semibold text-sky-700' : 'text-slate-600 hover:bg-slate-100'
            }`}
          >
            <Ikon className="h-4 w-4" /> {m.label}
          </a>
        )
      })}
    </nav>
  )
  const cari = (e: FormEvent<HTMLFormElement>) => {
    e.preventDefault()
    const kode = String(new FormData(e.currentTarget).get('kode') ?? '').trim().toUpperCase()
    if (kode) { location.hash = `#/emiten/${kode}`; e.currentTarget.reset(); setBuka(false) }
  }
  const kotakCari = (
    <form onSubmit={cari} className="relative mx-3 mb-1">
      <Search className="absolute left-2 top-2 h-4 w-4 text-slate-400" />
      <input name="kode" maxLength={4} placeholder="Kode emiten, Enter" aria-label="Cari kode emiten"
        className="w-full rounded-md border border-slate-200 py-1.5 pl-8 pr-2 text-sm uppercase placeholder:normal-case focus:border-sky-400 focus:outline-none" />
    </form>
  )
  return (
    <div className="min-h-screen md:flex">
      <aside className="hidden w-56 shrink-0 border-r border-slate-200 bg-white md:sticky md:top-0 md:block md:h-screen md:overflow-y-auto">
        <div className="flex items-center gap-2 px-4 py-4 text-base font-bold text-slate-800">
          <BarChart3 className="h-5 w-5 text-sky-600" /> Monitor Saham
        </div>
        {kotakCari}
        {nav}
        <div className="px-6 pb-4 pt-2"><PilihTema tema={tema} setTema={setTema} /></div>
      </aside>
      <div className="flex items-center justify-between border-b border-slate-200 bg-white px-4 py-3 md:hidden">
        <div className="flex items-center gap-2 font-bold"><BarChart3 className="h-5 w-5 text-sky-600" /> Monitor Saham</div>
        <div className="flex items-center gap-3">
          <PilihTema tema={tema} setTema={setTema} />
          <button onClick={() => setBuka(!buka)} aria-label="Menu">{buka ? <X className="h-5 w-5" /> : <Menu className="h-5 w-5" />}</button>
        </div>
      </div>
      {buka && <div className="border-b border-slate-200 bg-white md:hidden">{kotakCari}{nav}</div>}
      <main className="min-w-0 flex-1 p-4 md:p-6">{children}</main>
    </div>
  )
}
