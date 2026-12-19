import { useEffect, useRef, useState, type FormEvent, type ReactNode } from 'react'
import { BarChart3, BookOpen, Building2, Clock, Database, FileUp, Filter, Globe, LineChart, LayoutDashboard, Menu, Monitor, Moon, Scale, Search, Star, Sun, X } from 'lucide-react'
import { bacaEmitenTerakhir, href } from '@/lib/router'
import { useTema, type Tema } from '@/lib/tema'

type ItemMenu = { path: string; label: string; ket: string; ikon: typeof Sun; awal: string }

/** Menu dikelompokkan menurut alur kerja: lihat gambaran besar -> cari & dalami emiten -> kelola portofolio -> rawat data. */
export const GRUP_MENU: { judul: string; item: ItemMenu[] }[] = [
  {
    judul: '',
    item: [{ path: '/', label: 'Beranda', ket: 'Ringkasan pasar, watchlist, dan peluang hari ini', ikon: LayoutDashboard, awal: '' }],
  },
  {
    judul: 'Analisis makro',
    item: [
      { path: '/makro', label: 'Makro & Sektor', ket: 'Indikator ekonomi, peristiwa makro, analisis sektor', ikon: Globe, awal: '/makro' },
      { path: '/panduan', label: 'Panduan Sektor', ket: 'Cara menganalisis tiap sektor dan metrik kuncinya', ikon: BookOpen, awal: '/panduan' },
    ],
  },
  {
    judul: 'Analisis emiten',
    item: [
      { path: '/emiten', label: 'Daftar Emiten', ket: 'Semua emiten; klik untuk membuka analisis lengkap', ikon: Building2, awal: '/emiten' },
      { path: '/screener', label: 'Screener', ket: 'Saring saham dengan kriteria pertumbuhan & valuasi', ikon: Filter, awal: '/screener' },
      { path: '/banding', label: 'Bandingkan', ket: 'Bandingkan beberapa emiten berdampingan', ikon: Scale, awal: '/banding' },
      { path: '/kpi', label: 'Kinerja KPI', ket: 'KPI operasional dari tahun ke tahun', ikon: LineChart, awal: '/kpi' },
    ],
  },
  {
    judul: 'Portofolio',
    item: [{ path: '/watchlist', label: 'Watchlist & Portofolio', ket: 'Rencana beli/jual, portofolio, dan alokasi aset', ikon: Star, awal: '/watchlist' }],
  },
  {
    judul: 'Kelola data',
    item: [
      { path: '/impor', label: 'Impor Data', ket: 'Impor laporan keuangan, harga, dan pdf', ikon: FileUp, awal: '/impor' },
      { path: '/data', label: 'Data Manual', ket: 'Tambah atau ubah data satu per satu', ikon: Database, awal: '/data' },
    ],
  },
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

function aktif(path: string, m: ItemMenu): boolean {
  return m.awal === '' ? path === '/' : path === m.awal || path.startsWith(`${m.awal}/`)
}

export default function Layout({ path, children }: { path: string; children: ReactNode }) {
  const [buka, setBuka] = useState(false)
  const [tema, setTema] = useTema()
  const [terakhir, setTerakhir] = useState(bacaEmitenTerakhir)
  useEffect(() => {
    const segarkan = () => setTerakhir(bacaEmitenTerakhir())
    window.addEventListener('emiten-terakhir', segarkan)
    return () => window.removeEventListener('emiten-terakhir', segarkan)
  }, [])
  const nav = (
    <nav className="flex flex-col gap-3 p-3">
      {GRUP_MENU.map((g) => (
        <div key={g.judul || 'utama'} className="flex flex-col gap-0.5">
          {g.judul && <div className="px-3 pb-1 text-[11px] font-semibold uppercase tracking-wide text-slate-400">{g.judul}</div>}
          {g.item.map((m) => {
            const Ikon = m.ikon
            const on = aktif(path, m)
            return (
              <a
                key={m.path}
                href={href(m.path)}
                title={m.ket}
                aria-current={on ? 'page' : undefined}
                onClick={() => setBuka(false)}
                className={`flex items-center gap-2 rounded-md px-3 py-1.5 text-sm ${
                  on ? 'bg-sky-50 font-semibold text-sky-700' : 'text-slate-600 hover:bg-slate-100'
                }`}
              >
                <Ikon className="h-4 w-4 shrink-0" /> {m.label}
              </a>
            )
          })}
        </div>
      ))}
      {terakhir.length > 0 && (
        <div>
          <div className="flex items-center gap-1 px-3 pb-1 text-[11px] font-semibold uppercase tracking-wide text-slate-400">
            <Clock className="h-3 w-3" /> Terakhir dibuka
          </div>
          <div className="flex flex-wrap gap-1 px-3">
            {terakhir.map((k) => (
              <a key={k} href={href(`/emiten/${k}`)} onClick={() => setBuka(false)}
                className={`rounded border px-1.5 py-0.5 text-xs font-medium ${
                  path === `/emiten/${k}` ? 'border-sky-300 bg-sky-50 text-sky-700' : 'border-slate-200 text-slate-600 hover:bg-slate-100'
                }`}>{k}</a>
            ))}
          </div>
        </div>
      )}
    </nav>
  )
  // Tekan "/" di mana saja (selain saat mengetik) untuk langsung ke kotak cari emiten.
  const refCari = useRef<HTMLInputElement>(null)
  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      const t = e.target as HTMLElement | null
      if (e.key !== '/' || e.ctrlKey || e.metaKey || e.altKey) return
      if (t && (t.isContentEditable || ['INPUT', 'TEXTAREA', 'SELECT'].includes(t.tagName))) return
      e.preventDefault()
      if (window.matchMedia('(min-width: 768px)').matches) refCari.current?.focus()
      else setBuka(true)
    }
    window.addEventListener('keydown', onKey)
    return () => window.removeEventListener('keydown', onKey)
  }, [])
  const cari = (e: FormEvent<HTMLFormElement>) => {
    e.preventDefault()
    const kode = String(new FormData(e.currentTarget).get('kode') ?? '').trim().toUpperCase()
    if (kode) { location.hash = `#/emiten/${kode}`; e.currentTarget.reset(); setBuka(false) }
  }
  const kotakCari = (
    <form onSubmit={cari} className="relative mx-3 mb-1">
      <Search className="absolute left-2 top-2 h-4 w-4 text-slate-400" />
      <input ref={refCari} name="kode" maxLength={4} placeholder="Cari kode emiten…" aria-label="Cari kode emiten" title="Ketik kode emiten lalu Enter. Tekan / untuk ke sini."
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
