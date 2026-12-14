import { useState } from 'react'
import { useRadar, useRingkasanMakro } from '@/hooks/useApi'
import { Badge, Card, KodeEmiten as Kode, Muat, SubTabs } from '@/components/ui'
import { angka, persen, ringkas, tanggal, warnaTanda } from '@/lib/format'
import { href } from '@/lib/router'
import type { RadarLaporan, RadarPerubahan } from '@/lib/types'

type Jendela = '1w' | '1m' | 'ytd'
const JENDELA = [
  { id: '1w' as Jendela, label: '1 minggu' },
  { id: '1m' as Jendela, label: '1 bulan' },
  { id: 'ytd' as Jendela, label: 'Tahun berjalan' },
]
const KUNCI = ['IHSG', 'USDIDR', 'BI_RATE', 'SBN10Y', 'BRENT', 'EMAS', 'BATUBARA_NEWC', 'CPO', 'VIX', 'DXY']

function Daftar({ baris }: { baris: RadarPerubahan[] }) {
  if (baris.length === 0) return <p className="text-sm text-slate-400">Tidak ada.</p>
  return (
    <ul className="space-y-1 text-sm">
      {baris.map((b) => (
        <li key={b.kode} className="flex justify-between gap-2">
          <Kode k={b.kode} />
          <span className="tabular-nums text-slate-500">{angka(b.close, 0)}</span>
          <span className={`w-16 text-right tabular-nums ${warnaTanda(b.persen)}`}>{persen(b.persen, 1)}</span>
        </li>
      ))}
    </ul>
  )
}

/** Nilai (laba/pendapatan) + pertumbuhan YoY bila laporan periode yang sama tahun lalu tersedia. */
function NilaiYoy({ label, nilai, yoy, uang }: { label: string; nilai: number | null; yoy: number | null; uang: string }) {
  if (nilai === null) return null
  return (
    <span>
      {label} <span className={nilai < 0 ? 'text-rose-600' : 'text-slate-700'}>{uang === 'IDR' ? '' : `${uang} `}{ringkas(nilai)}</span>
      {yoy !== null && <span className={`ml-1 ${warnaTanda(yoy)}`}>({yoy > 0 ? '+' : ''}{persen(yoy, 0)} YoY)</span>}
    </span>
  )
}

function BarisLaporan({ l }: { l: RadarLaporan }) {
  return (
    <li className="flex flex-wrap items-center justify-between gap-x-3 gap-y-0.5">
      <span><Kode k={l.kode} /> <span className="text-xs text-slate-500">{l.periode} {l.tahun} · {tanggal(l.tanggal_rilis)}</span></span>
      <span className="flex gap-3 text-xs tabular-nums text-slate-500">
        <NilaiYoy label="pendapatan" nilai={l.pendapatan ?? null} yoy={l.pendapatan_yoy} uang={l.mata_uang ?? 'IDR'} />
        <NilaiYoy label="laba" nilai={l.laba} yoy={l.laba_yoy} uang={l.mata_uang ?? 'IDR'} />
      </span>
    </li>
  )
}

function Indikator() {
  const q = useRingkasanMakro(0)
  if (!q.data) return null
  const peta = new Map(q.data.indikator.map((i) => [i.kode, i]))
  const ada = KUNCI.map((k) => peta.get(k)).filter((i) => i && i.ada_data)
  if (ada.length === 0) return null
  return (
    <div className="mb-4 grid grid-cols-2 gap-2 sm:grid-cols-3 lg:grid-cols-5">
      {ada.map((i) => {
        const p = i!.perubahan['4w']?.persen ?? null
        return (
          <a key={i!.kode} href={href('/makro')} className="rounded-lg border border-slate-200 bg-white p-2.5 hover:border-sky-300">
            <div className="text-xs text-slate-500">{i!.nama}</div>
            <div className="text-base font-semibold tabular-nums">{angka(i!.nilai, 2)}</div>
            <div className={`text-xs tabular-nums ${warnaTanda(p)}`}>{p === null ? '—' : `${persen(p, 1)} /4mgg`}</div>
          </a>
        )
      })}
    </div>
  )
}

export default function RadarPasar() {
  const q = useRadar()
  const [w, setW] = useState<Jendela>('1m')
  return (
    <div className="mb-6">
      <Indikator />
      <Muat q={q}>
        {(d) => {
          const nt = d.naik_turun[w]
          const sehat = d.kesehatan
          return (
            <div className="grid gap-4 lg:grid-cols-2">
              <Card judul={`Pergerakan saham${d.tanggal_harga ? ` (per ${tanggal(d.tanggal_harga)})` : ''}`}>
                {!d.tanggal_harga ? (
                  <p className="text-sm text-slate-400">Belum ada data harga. Jalankan impor harga di menu Impor Data.</p>
                ) : (
                  <>
                    <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
                      <SubTabs tabs={JENDELA} aktif={w} onPilih={setW} />
                      {nt && <span className="text-xs text-slate-500">
                        <span className="text-emerald-600">{nt.naik} naik</span> · <span className="text-rose-600">{nt.turun} turun</span> · {nt.tetap} tetap
                        dari {d.jumlah_emiten} emiten aktif
                      </span>}
                    </div>
                    <div className="grid gap-4 sm:grid-cols-2">
                      <div><div className="mb-1 text-xs font-semibold text-emerald-700">Top naik</div><Daftar baris={d.gainers[w] ?? []} /></div>
                      <div><div className="mb-1 text-xs font-semibold text-rose-700">Top turun</div><Daftar baris={d.losers[w] ?? []} /></div>
                    </div>
                  </>
                )}
              </Card>

              <Card judul="Panas sektor (median perubahan harga)">
                {d.sektor.length === 0 ? (
                  <p className="text-sm text-slate-400">Belum ada data. Pastikan klasifikasi sektor emiten terisi.</p>
                ) : (
                  <table className="w-full text-sm">
                    <thead><tr className="text-left text-xs text-slate-500">
                      <th className="font-medium">Sektor</th><th className="text-right font-medium">1 mgg</th>
                      <th className="text-right font-medium">1 bln</th><th className="text-right font-medium">YTD</th>
                    </tr></thead>
                    <tbody>
                      {d.sektor.map((s) => (
                        <tr key={s.sektor} className="border-t border-slate-100">
                          <td className="py-1">{s.sektor} <span className="text-xs text-slate-400">({s.jumlah})</span></td>
                          {([s['1w'], s['1m'], s.ytd] as (number | null)[]).map((x, i) => (
                            <td key={i} className={`text-right tabular-nums ${warnaTanda(x)}`}>{persen(x, 1)}</td>
                          ))}
                        </tr>
                      ))}
                    </tbody>
                  </table>
                )}
              </Card>

              <Card judul="Laporan keuangan terbaru dirilis">
                {d.laporan_terbaru.length === 0 ? (
                  <p className="text-sm text-slate-400">Belum ada laporan. Gunakan Impor Data → Laporan IDX.</p>
                ) : (
                  <ul className="space-y-1.5 text-sm">
                    {d.laporan_terbaru.map((l) => <BarisLaporan key={`${l.kode}-${l.tahun}-${l.periode}`} l={l} />)}
                  </ul>
                )}
              </Card>

              <Card judul="Kesehatan data">
                <ul className="space-y-1 text-sm">
                  <li className="flex justify-between"><span>Emiten aktif</span><b>{sehat.emiten_aktif}</b></li>
                  <li className="flex justify-between"><span>Punya klasifikasi sektor</span><b>{sehat.dengan_klasifikasi}</b></li>
                  <li className="flex justify-between"><span>Kelompok usaha terisi (bukan Umum)</span><b>{sehat.kelompok_terisi}</b></li>
                  <li className="flex justify-between"><span>Jenis saham terisi</span><b>{sehat.dengan_jenis_saham}</b></li>
                  <li className="flex justify-between"><span>Punya laporan keuangan</span><b>{sehat.dengan_laporan}</b></li>
                  <li className="flex justify-between"><span>Harga terakhir</span><b>{tanggal(sehat.harga_terakhir)}</b></li>
                  <li className="flex justify-between"><span>Makro terakhir</span><b>{tanggal(sehat.makro_terakhir)}</b></li>
                  <li className="flex justify-between">
                    <span>HSC terakhir</span>
                    <span><b>{tanggal(d.hsc.tanggal_data)}</b> {d.hsc.jumlah > 0 && <Badge warna="biru">{d.hsc.jumlah} saham{d.hsc.baru ? `, ${d.hsc.baru} baru` : ''}</Badge>}</span>
                  </li>
                </ul>
                <a href={href('/impor')} className="mt-3 inline-block text-sm text-sky-700 hover:underline">Perbarui data di Impor Data →</a>
              </Card>
            </div>
          )
        }}
      </Muat>
    </div>
  )
}
