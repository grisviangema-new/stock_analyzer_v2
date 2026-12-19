import { useEffect, useMemo, useState } from 'react'
import { Check, Copy } from 'lucide-react'
import { useDaftar, useEmitenList } from '@/hooks/useApi'
import { Badge, Card, Empty, Judul, Petunjuk, Spinner, SubTabs } from '@/components/ui'
import { href, navigate } from '@/lib/router'
import { PANDUAN, type PanduanSektor } from '@/lib/panduanSektor'
import PanduanPortofolio from '@/components/PanduanPortofolio'
import PanduanBelajar from '@/components/PanduanBelajar'

interface KpiRingkas { kode: string; nama: string; kelompok_usaha: string }

const WARNA_SIKLUS: Record<string, 'hijau' | 'kuning' | 'merah' | 'biru'> = {
  Defensif: 'hijau', 'Semi-siklikal': 'kuning', Siklikal: 'merah', 'Pertumbuhan struktural': 'biru',
}

function bacaCentang(kode: string): Record<string, boolean> {
  try {
    const t = localStorage.getItem(`panduan-centang-${kode}`)
    return t ? (JSON.parse(t) as Record<string, boolean>) : {}
  } catch { return {} }
}
function simpanCentang(kode: string, v: Record<string, boolean>) {
  try { localStorage.setItem(`panduan-centang-${kode}`, JSON.stringify(v)) } catch { /* abaikan */ }
}

function Daftar({ item, warna = 'text-slate-700' }: { item: string[]; warna?: string }) {
  return (
    <ul className={`list-disc space-y-1 pl-5 text-sm leading-relaxed ${warna}`}>
      {item.map((x) => <li key={x}>{x}</li>)}
    </ul>
  )
}

function kerangkaCatatan(p: PanduanSektor): string {
  const baris = [
    `# Catatan analisis bisnis – ${p.nama}`, '', 'Emiten: ', 'Tanggal: ', '',
    '## Gambaran bisnis', p.ringkas, '', '## Pendorong pendapatan & laba',
    ...p.pendorong.map((x) => `- ${x}`), '', '## Metrik utama (isi angka)',
    ...p.metrik.map((m) => `- ${m.nama}: `), '', '## Pertanyaan yang harus dijawab',
    ...p.pertanyaan.map((x) => `- ${x}\n  Jawab: `), '', '## Risiko utama',
    ...p.risiko.map((x) => `- ${x}`), '', '## Kesimpulan', 'Kualitas bisnis: ', 'Valuasi: ', 'Keputusan: ',
  ]
  return baris.join('\n')
}

function Isi({ p }: { p: PanduanSektor }) {
  const kpi = useDaftar<KpiRingkas>('kpi-definisi', { kelompok_usaha: p.kode })
  const emiten = useEmitenList({ kelompok_usaha: p.kode })
  const dilacak = useMemo(() => new Set((kpi.data ?? []).map((k) => k.kode)), [kpi.data])
  const [centang, setCentang] = useState<Record<string, boolean>>(() => bacaCentang(p.kode))
  const [tersalin, setTersalin] = useState(false)
  useEffect(() => { setCentang(bacaCentang(p.kode)); setTersalin(false) }, [p.kode])

  const ubah = (q: string) => {
    const baru = { ...centang, [q]: !centang[q] }
    setCentang(baru); simpanCentang(p.kode, baru)
  }
  const selesai = p.pertanyaan.filter((q) => centang[q]).length
  const salin = async () => {
    try { await navigator.clipboard.writeText(kerangkaCatatan(p)); setTersalin(true); setTimeout(() => setTersalin(false), 2000) } catch { /* abaikan */ }
  }

  return (
    <div className="space-y-4">
      <Card judul={p.nama} aksi={<Badge warna={WARNA_SIKLUS[p.siklus]}>{p.siklus}</Badge>}>
        <p className="text-sm leading-relaxed text-slate-700">{p.ringkas}</p>
        {p.jenisUmum.length > 0 && (
          <p className="mt-2 text-xs text-slate-500">Jenis saham yang lazim: {p.jenisUmum.join(', ')}</p>
        )}
        <div className="mt-3 text-xs font-semibold uppercase tracking-wide text-slate-500">Pendorong utama</div>
        <div className="mt-1"><Daftar item={p.pendorong} /></div>
      </Card>

      <Card judul="Metrik yang perlu dibaca">
        <div className="overflow-x-auto">
          <table className="w-full text-sm">
            <thead>
              <tr className="border-b border-slate-200 text-left text-xs uppercase text-slate-500">
                <th className="py-2 pr-3">Metrik</th><th className="py-2 pr-3">Artinya</th><th className="py-2">Cara membaca</th>
              </tr>
            </thead>
            <tbody>
              {p.metrik.map((m) => (
                <tr key={m.nama} className="border-b border-slate-100 align-top">
                  <td className="py-2 pr-3 font-medium text-slate-800">
                    {m.nama}
                    {m.kpi && dilacak.has(m.kpi) && (
                      <div className="mt-1"><a href={href(`/kpi/${m.kpi}`)}><Badge warna="hijau">Dilacak di app</Badge></a></div>
                    )}
                  </td>
                  <td className="py-2 pr-3 text-slate-600">{m.arti}</td>
                  <td className="py-2 text-slate-600">{m.baca}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </Card>

      <div className="grid gap-4 md:grid-cols-2">
        <Card judul="Cara membaca laporan keuangan"><Daftar item={p.laporan} /></Card>
        <Card judul="Data eksternal yang dipantau"><Daftar item={p.eksternal} /></Card>
        <Card judul="Valuasi yang cocok"><Daftar item={p.valuasiCocok} warna="text-emerald-800" /></Card>
        <Card judul="Valuasi yang perlu hati-hati"><Daftar item={p.valuasiHatiHati} warna="text-amber-800" /></Card>
      </div>

      <Card judul="Risiko utama"><Daftar item={p.risiko} warna="text-rose-800" /></Card>

      <Card
        judul={`Checklist pertanyaan (${selesai}/${p.pertanyaan.length})`}
        aksi={
          <button type="button" onClick={salin}
            className="inline-flex items-center gap-1 rounded border border-slate-300 px-2 py-1 text-xs text-slate-700 hover:bg-slate-50">
            {tersalin ? <Check className="h-3.5 w-3.5" /> : <Copy className="h-3.5 w-3.5" />}
            {tersalin ? 'Tersalin' : 'Salin kerangka catatan'}
          </button>
        }
      >
        <ul className="space-y-2">
          {p.pertanyaan.map((q) => (
            <li key={q}>
              <label className="flex cursor-pointer items-start gap-2 text-sm text-slate-700">
                <input type="checkbox" className="mt-1" checked={!!centang[q]} onChange={() => ubah(q)} />
                <span className={centang[q] ? 'text-slate-400 line-through' : ''}>{q}</span>
              </label>
            </li>
          ))}
        </ul>
        <p className="mt-3 text-xs text-slate-400">Centang hanya tersimpan di browser ini sebagai pengingat pribadi.</p>
      </Card>

      <Card judul={`Emiten di kelompok ini${emiten.data ? ` (${emiten.data.length})` : ''}`}>
        {emiten.isPending ? <Spinner /> : !emiten.data?.length ? (
          <Empty teks="Belum ada emiten pada kelompok ini. Isi kelompok usaha di halaman emiten." />
        ) : (
          <div className="flex flex-wrap gap-2">
            {emiten.data.map((e) => (
              <a key={e.emiten} href={href(`/emiten/${e.emiten}`)} title={e.nama}
                className="rounded border border-slate-200 bg-white px-2 py-1 text-sm text-sky-700 hover:bg-sky-50">
                {e.emiten}
              </a>
            ))}
          </div>
        )}
      </Card>
    </div>
  )
}

// Tab tambahan di luar daftar sektor: panduan portofolio mengikuti makro dan jalur belajar.
const TAB_KHUSUS = [
  { id: 'PORTOFOLIO', label: 'Portofolio & Makro' },
  { id: 'BELAJAR', label: 'Belajar analisis' },
]

export default function PanduanSektorPage({ kode }: { kode?: string }) {
  const k = (kode ?? '').toUpperCase()
  const khusus = TAB_KHUSUS.find((t) => t.id === k)
  const terpilih = PANDUAN.find((p) => p.kode === k) ?? PANDUAN[0]
  const tabs = PANDUAN.map((p) => ({ id: p.kode, label: p.nama.split(/[&,/]/)[0].trim() }))
  tabs.splice(1, 0, ...TAB_KHUSUS)
  return (
    <div className="space-y-4">
      <Judul>Panduan Sektor</Judul>
      <Petunjuk>
        Rujukan untuk menyusun analisis bisnis per kelompok usaha: apa yang menggerakkan laba, metrik yang dibaca,
        valuasi yang cocok, risiko, dan pertanyaan yang harus terjawab. Tab Portofolio & Makro membantu menyusun dan mengubah
        portofolio sesuai kondisi makro; tab Belajar analisis berisi jalur belajar makro, mikro, dan lainnya.
        Ini kerangka berpikir, bukan rekomendasi.
      </Petunjuk>
      <SubTabs tabs={tabs} aktif={khusus?.id ?? terpilih.kode} onPilih={(id) => navigate(`/panduan/${id}`)} />
      {khusus?.id === 'PORTOFOLIO' ? <PanduanPortofolio /> : khusus?.id === 'BELAJAR' ? <PanduanBelajar /> : <Isi p={terpilih} />}
    </div>
  )
}
