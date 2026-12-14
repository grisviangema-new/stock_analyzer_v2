import { useMemo, useState } from 'react'
import { useDaftar } from '@/hooks/useApi'
import LineChart from '@/components/LineChart'
import { Spinner } from '@/components/ui'
import { angka, persen, tanggal } from '@/lib/format'

interface Harga { tanggal: string; close: number | string | null; volume?: number | string | null }
const RENTANG = [
  { id: '6b', label: '6 bulan', hari: 183 },
  { id: '1t', label: '1 tahun', hari: 366 },
  { id: '3t', label: '3 tahun', hari: 1096 },
  { id: 'semua', label: 'Semua', hari: 0 },
] as const
type IdRentang = (typeof RENTANG)[number]['id']

/** Grafik harga penutupan saham satu emiten (dari tabel Harga saham) dengan pilihan rentang waktu. */
export default function HargaGrafik({ kode }: { kode: string }) {
  const q = useDaftar<Harga>('harga-saham', { emiten_kode: kode })
  const [rentang, setRentang] = useState<IdRentang>('1t')

  const semua = useMemo(
    () => (q.data ?? [])
      .map((h) => ({ t: h.tanggal, v: Number(h.close) }))
      .filter((h) => h.t && Number.isFinite(h.v) && h.v > 0)
      .sort((a, b) => a.t.localeCompare(b.t)),
    [q.data],
  )
  const titik = useMemo(() => {
    const r = RENTANG.find((x) => x.id === rentang)
    if (!r || r.hari === 0 || semua.length === 0) return semua
    const batas = new Date(semua[semua.length - 1].t)
    batas.setDate(batas.getDate() - r.hari)
    const potong = semua.filter((h) => new Date(h.t) >= batas)
    return potong.length >= 2 ? potong : semua
  }, [semua, rentang])

  if (q.isPending) return <Spinner teks="Memuat harga…" />
  if (semua.length < 2) {
    return <p className="mt-4 text-xs text-slate-400">Grafik harga belum tersedia (butuh minimal 2 data harga). Jalankan Impor Data → Sinkron harga saham.</p>
  }
  const awal = titik[0]
  const akhir = titik[titik.length - 1]
  const ubah = awal.v > 0 ? ((akhir.v - awal.v) / awal.v) * 100 : null
  const tinggi = Math.max(...titik.map((h) => h.v))
  const rendah = Math.min(...titik.map((h) => h.v))
  return (
    <div className="mt-4 border-t border-slate-100 pt-3">
      <div className="mb-1 flex flex-wrap items-center justify-between gap-2">
        <div className="text-xs font-semibold uppercase tracking-wide text-slate-600">Grafik harga penutupan</div>
        <div className="flex gap-1">
          {RENTANG.map((r) => (
            <button key={r.id} onClick={() => setRentang(r.id)}
              className={`rounded border px-2 py-0.5 text-xs ${rentang === r.id ? 'border-sky-600 bg-sky-600 text-white' : 'border-slate-300 text-slate-600 hover:bg-slate-50'}`}>
              {r.label}
            </button>
          ))}
        </div>
      </div>
      <LineChart
        label={titik.map((h) => h.t.slice(0, 7))}
        labelDetail={titik.map((h) => tanggal(h.t))}
        seri={[{ nama: kode, warna: '#0284c7', data: titik.map((h) => h.v) }]}
        format={(n) => angka(n, 0)}
        tinggi={220}
        tanpaNol
      />
      <p className="mt-1 text-xs text-slate-500">
        {tanggal(awal.t)} → {tanggal(akhir.t)}: Rp {angka(awal.v, 0)} → Rp {angka(akhir.v, 0)}
        {ubah !== null && <b className={ubah >= 0 ? 'text-emerald-700' : 'text-rose-700'}> ({ubah >= 0 ? '+' : ''}{persen(ubah, 1)})</b>}
        {' '}· tertinggi Rp {angka(tinggi, 0)} · terendah Rp {angka(rendah, 0)} · {titik.length} titik data
      </p>
    </div>
  )
}
