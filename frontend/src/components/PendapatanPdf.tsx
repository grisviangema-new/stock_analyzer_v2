import { Badge, Card } from '@/components/ui'
import { PALET } from '@/components/GrafikKeuangan'
import { angka, uang } from '@/lib/format'
import type { PendapatanKelompok, PendapatanPdf as Tipe } from '@/lib/types'

const TH = 'px-2 py-1.5 text-right text-xs font-medium text-slate-500'
const TD = 'px-2 py-1.5 text-right tabular-nums'

function Kelompok({ judul, data, mu }: { judul: string; data: Record<string, PendapatanKelompok>; mu: string }) {
  const baris = Object.entries(data).filter(([, v]) => v.nominal).sort((a, b) => b[1].nominal - a[1].nominal)
  if (baris.length === 0) return null
  const ada = baris.some(([, v]) => v.pembanding !== null && v.pembanding !== 0)
  return (
    <div>
      <div className="mb-1 text-xs font-medium text-slate-600">{judul}</div>
      <div className="overflow-x-auto">
        <table className="w-full min-w-[420px] text-sm">
          <thead>
            <tr className="border-b border-slate-200">
              <th className="px-2 py-1.5 text-left text-xs font-medium text-slate-500">Nama</th>
              <th className={TH}>Periode ini</th>
              <th className={TH}>Porsi</th>
              {ada && <th className={TH}>Periode pembanding</th>}
              {ada && <th className={TH}>Perubahan</th>}
            </tr>
          </thead>
          <tbody>
            {baris.map(([nama, v], i) => {
              const tumbuh = v.pembanding ? ((v.nominal - v.pembanding) / v.pembanding) * 100 : null
              return (
                <tr key={nama} className="border-b border-slate-100 align-top">
                  <td className="px-2 py-1.5">
                    <div className="font-medium">{nama}</div>
                    <div className="mt-1 h-1.5 w-full rounded bg-slate-100">
                      <div className="h-1.5 rounded" style={{ width: `${Math.min(100, v.persen ?? 0)}%`, background: PALET[i % PALET.length] }} />
                    </div>
                  </td>
                  <td className={TD}>{uang(v.nominal, 1, mu)}</td>
                  <td className={TD}>{v.persen === null ? '—' : `${angka(v.persen, 1)}%`}</td>
                  {ada && <td className={TD}>{v.pembanding ? uang(v.pembanding, 1, mu) : '—'}</td>}
                  {ada && <td className={`${TD} ${tumbuh === null ? '' : tumbuh < 0 ? 'text-rose-600' : 'text-emerald-700'}`}>
                    {tumbuh === null ? '—' : `${tumbuh >= 0 ? '+' : '−'}${angka(Math.abs(tumbuh), 1)}%`}
                  </td>}
                </tr>
              )
            })}
          </tbody>
        </table>
      </div>
    </div>
  )
}

/** Peta pendapatan dari catatan "Pendapatan usaha" PDF: domestik vs ekspor, produk/jasa, pihak berelasi, dan silang produk × wilayah. */
export default function PendapatanPdf({ p, periode }: { p: Tipe | null | undefined; periode?: string }) {
  if (!p) return null
  const mu = p.mata_uang ?? 'IDR'
  const r = p.ringkas
  const silang = r.produk_wilayah.filter((x) => x.nominal)
  return (
    <Card
      judul={<>Peta pendapatan menurut catatan PDF{periode ? ` · ${periode}` : ''}</>}
      aksi={p.cocok === false ? <Badge warna="kuning">jumlah baris ≠ total</Badge> : <Badge warna="hijau">jumlah baris cocok dengan total</Badge>}
    >
      <div className="space-y-4">
        <p className="text-sm text-slate-700">
          Total pendapatan usaha <b>{uang(p.total, 1, mu)}</b>
          {p.total_pembanding ? <span className="text-xs text-slate-500"> (pembanding {uang(p.total_pembanding, 1, mu)})</span> : null}.
          {r.cakupan_wilayah_persen < 99.5 && <span className="ml-1 text-xs text-amber-700">Hanya {angka(r.cakupan_wilayah_persen, 0)}% yang dirinci menurut wilayah.</span>}
        </p>
        <Kelompok judul="Domestik vs ekspor" data={r.wilayah} mu={mu} />
        <Kelompok judul="Produk / jenis usaha" data={r.produk} mu={mu} />
        <Kelompok judul="Pihak ketiga vs berelasi" data={r.pihak} mu={mu} />
        {silang.length > 1 && (
          <div>
            <div className="mb-1 text-xs font-medium text-slate-600">Produk × wilayah</div>
            <ul className="space-y-0.5 text-sm">
              {silang.map((x) => (
                <li key={`${x.produk}|${x.wilayah}`} className="flex justify-between gap-2 tabular-nums">
                  <span>{x.produk} <span className="text-slate-500">· {x.wilayah}</span></span>
                  <span>{uang(x.nominal, 1, mu)} · <b>{x.persen === null ? '—' : `${angka(x.persen, 1)}%`}</b></span>
                </li>
              ))}
            </ul>
          </div>
        )}
        <p className="text-xs text-slate-400">Dibaca dari catatan pendapatan usaha pada PDF; bandingkan dengan teks asli bila ada angka yang janggal.</p>
      </div>
    </Card>
  )
}
