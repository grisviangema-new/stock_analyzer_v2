import { useState } from 'react'
import { ArrowDown, ArrowRight, ArrowUp } from 'lucide-react'
import { useRingkasanMakro } from '@/hooks/useApi'
import { Badge, Card, ErrorBox, Spinner, SubTabs } from '@/components/ui'
import { formatNilai, formatUbah } from '@/pages/IndikatorMakroPanel'
import { tanggal } from '@/lib/format'
import { href } from '@/lib/router'
import { PANDUAN } from '@/lib/panduanSektor'
import {
  INDIKATOR_KUNCI, LANGKAH_SUSUN, PEMICU_UBAH, PRINSIP_PORTOFOLIO, SKENARIO,
  type AlokasiArah, type SektorDampak, type SkenarioMakro,
} from '@/lib/panduanPortofolio'

const NAMA_SEKTOR = new Map(PANDUAN.map((p) => [p.kode, p.nama]))

function Daftar({ item, warna = 'text-slate-700' }: { item: string[]; warna?: string }) {
  return (
    <ul className={`list-disc space-y-1 pl-5 text-sm leading-relaxed ${warna}`}>
      {item.map((x) => <li key={x}>{x}</li>)}
    </ul>
  )
}

function IndikatorSaatIni({ sorot }: { sorot: Set<string> }) {
  const q = useRingkasanMakro(13)
  if (q.isPending) return <Spinner />
  if (q.error) return <ErrorBox error={q.error} />
  const per = new Map(q.data.indikator.map((d) => [d.kode, d]))
  const baris = INDIKATOR_KUNCI.map((k) => per.get(k)).filter((d) => d !== undefined)
  if (!baris.length) return <p className="text-sm text-slate-500">Belum ada indikator makro. Jalankan sinkron data atau isi Data Manual.</p>
  return (
    <div className="overflow-x-auto">
      <table className="w-full text-sm">
        <thead>
          <tr className="border-b border-slate-200 text-left text-xs uppercase text-slate-500">
            <th className="py-2 pr-3">Indikator</th><th className="py-2 pr-3 text-right">Terakhir</th>
            <th className="py-2 pr-3 text-right">1 bulan</th><th className="py-2 pr-3 text-right">3 bulan</th><th className="py-2">Per</th>
          </tr>
        </thead>
        <tbody>
          {baris.map((d) => (
            <tr key={d.kode} className={`border-b border-slate-100 ${sorot.has(d.kode) ? 'bg-sky-50' : ''}`}>
              <td className="py-1.5 pr-3">
                <div className="font-medium text-slate-800">{d.nama}</div>
                <div className="text-xs text-slate-400">{d.kode}</div>
              </td>
              <td className="py-1.5 pr-3 text-right tabular-nums">{d.ada_data ? formatNilai(d.nilai, d.satuan) : '—'}</td>
              <td className="py-1.5 pr-3 text-right text-xs tabular-nums text-slate-600">{formatUbah(d.perubahan['4w'], d.satuan)}</td>
              <td className="py-1.5 pr-3 text-right text-xs tabular-nums text-slate-600">{formatUbah(d.perubahan['13w'], d.satuan)}</td>
              <td className={`py-1.5 text-xs ${d.ada_data && d.usang ? 'text-amber-700' : 'text-slate-500'}`}>
                {d.ada_data ? `${tanggal(d.tanggal_data)}${d.usang ? ' (usang)' : ''}` : 'belum ada data'}
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}

function DaftarSektor({ item, warna }: { item: SektorDampak[]; warna: 'hijau' | 'merah' }) {
  return (
    <ul className="space-y-2">
      {item.map((s) => (
        <li key={s.kode + s.alasan} className="text-sm">
          <a href={href(`/panduan/${s.kode}`)} className="hover:underline"><Badge warna={warna}>{NAMA_SEKTOR.get(s.kode) ?? s.kode}</Badge></a>
          <div className="mt-0.5 text-slate-600">{s.alasan}</div>
        </li>
      ))}
    </ul>
  )
}

const IKON_ARAH = {
  naik: <ArrowUp className="h-4 w-4 text-emerald-600" />,
  tetap: <ArrowRight className="h-4 w-4 text-slate-400" />,
  turun: <ArrowDown className="h-4 w-4 text-rose-600" />,
}
const LABEL_ARAH = { naik: 'Tambah', tetap: 'Pertahankan', turun: 'Kurangi' }

function Alokasi({ item }: { item: AlokasiArah[] }) {
  return (
    <ul className="space-y-2">
      {item.map((a) => (
        <li key={a.aset} className="flex items-start gap-2 text-sm">
          <span className="mt-0.5">{IKON_ARAH[a.arah]}</span>
          <div>
            <span className="font-medium text-slate-800">{a.aset}</span>
            <span className="ml-1 text-xs text-slate-500">({LABEL_ARAH[a.arah]})</span>
            <div className="text-slate-600">{a.catatan}</div>
          </div>
        </li>
      ))}
    </ul>
  )
}

function Skenario({ s }: { s: SkenarioMakro }) {
  return (
    <div className="space-y-4">
      <Card judul={s.nama}>
        <p className="text-sm leading-relaxed text-slate-700">{s.ringkas}</p>
        <div className="mt-3 text-xs font-semibold uppercase tracking-wide text-slate-500">Tanda-tandanya</div>
        <div className="mt-1"><Daftar item={s.tanda} /></div>
        <p className="mt-2 text-xs text-slate-500">Indikator yang dicek: {s.indikator.join(', ')} (disorot di tabel kondisi saat ini).</p>
      </Card>
      <div className="grid gap-4 md:grid-cols-2">
        <Card judul="Sektor yang cenderung diuntungkan"><DaftarSektor item={s.diuntungkan} warna="hijau" /></Card>
        <Card judul="Sektor yang cenderung dirugikan"><DaftarSektor item={s.dirugikan} warna="merah" /></Card>
        <Card judul="Arah alokasi aset"><Alokasi item={s.alokasi} /></Card>
        <Card judul="Langkah mengubah portofolio"><Daftar item={s.langkah} /></Card>
      </div>
      <Card judul="Jebakan yang sering terjadi"><Daftar item={s.jebakan} warna="text-amber-800" /></Card>
    </div>
  )
}

export default function PanduanPortofolio() {
  const [pilih, setPilih] = useState(SKENARIO[0].id)
  const s = SKENARIO.find((x) => x.id === pilih) ?? SKENARIO[0]
  return (
    <div className="space-y-4">
      <Card judul="Prinsip dasar"><Daftar item={PRINSIP_PORTOFOLIO} /></Card>

      <Card judul="Langkah menyusun atau mengubah portofolio">
        <ol className="space-y-2">
          {LANGKAH_SUSUN.map((l) => (
            <li key={l.judul} className="text-sm">
              <div className="font-medium text-slate-800">{l.judul}</div>
              <div className="text-slate-600">{l.isi}</div>
            </li>
          ))}
        </ol>
        <p className="mt-3 text-xs text-slate-500">
          Portofolio dan rencana per saham dicatat di <a className="text-sky-700 hover:underline" href={href('/watchlist')}>Watchlist & Portofolio</a>;
          grafik indikator lengkap ada di <a className="text-sky-700 hover:underline" href={href('/makro')}>Makro & Sektor</a>.
        </p>
      </Card>

      <Card judul="Kondisi makro saat ini (dari data app)"><IndikatorSaatIni sorot={new Set(s.indikator)} /></Card>

      <div>
        <div className="mb-2 text-sm font-semibold text-slate-700">Pilih skenario yang paling mendekati kondisi sekarang</div>
        <SubTabs tabs={SKENARIO.map((x) => ({ id: x.id, label: x.nama }))} aktif={s.id} onPilih={setPilih} />
      </div>
      <Skenario s={s} />

      <Card judul="Kapan perlu meninjau ulang portofolio"><Daftar item={PEMICU_UBAH} /></Card>
      <p className="text-xs text-slate-400">
        Arah dampak adalah kecenderungan umum, bukan kepastian. Kondisi nyata sering campuran beberapa skenario, dan setiap emiten bisa berbeda
        dari sektornya (cek utang valas, porsi ekspor, dan kekuatan harga di halaman emiten).
      </p>
    </div>
  )
}
