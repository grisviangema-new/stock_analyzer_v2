import { Fragment, useState } from 'react'
import { Plus, SlidersHorizontal, Trash2, X } from 'lucide-react'
import { useSimpan, useSkema, useWatchlist } from '@/hooks/useApi'
import { ApiError } from '@/lib/api'
import { Button, Card, ErrorBox, Judul, Muat } from '@/components/ui'
import { BadgePeringatan, INPUT, Kolom, PilihEmiten } from '@/components/FormBantu'
import WatchlistEditor from '@/components/WatchlistEditor'
import PortofolioPanel from '@/components/PortofolioPanel'
import RencanaPanel from '@/components/RencanaPanel'
import AsetLainPanel from '@/components/AsetLainPanel'
import { angka, persen, warnaTanda } from '@/lib/format'
import { angkaInput, cekUrutanWatchlist } from '@/lib/rencanaHitung'
import { href } from '@/lib/router'
import type { Emiten, SkenarioItem, Watchlist } from '@/lib/types'

function FormTambah({ ada, status, onTutup }: {
  ada: Set<number>
  status: { value: string | number; display_name: string }[]
  onTutup: () => void
}) {
  const { simpan } = useSimpan('watchlist')
  const [pilih, setPilih] = useState<Emiten | null>(null)
  const [st, setSt] = useState('RISET')
  const [prioritas, setPrioritas] = useState('3')
  const [beli, setBeli] = useState('')
  const [cut, setCut] = useState('')
  const [jual, setJual] = useState('')
  const [alasan, setAlasan] = useState('')
  const galat = simpan.error instanceof ApiError ? simpan.error : null
  const lokal = cekUrutanWatchlist(angkaInput(beli), angkaInput(cut), angkaInput(jual))

  function kirim(e: React.FormEvent) {
    e.preventDefault()
    if (!pilih || Object.keys(lokal).length > 0) return
    simpan.mutate(
      {
        data: {
          emiten: pilih.id, status: st, prioritas: Number(prioritas), alasan,
          harga_target_beli: angkaInput(beli), harga_cut_loss: angkaInput(cut), harga_target_jual: angkaInput(jual),
        },
      },
      { onSuccess: onTutup },
    )
  }

  return (
    <Card judul="Tambah emiten ke watchlist" aksi={<button type="button" onClick={onTutup} aria-label="Tutup" className="text-slate-400 hover:text-slate-600"><X className="h-4 w-4" /></button>}>
      <form onSubmit={kirim} className="grid gap-3 md:grid-cols-3">
        <div className="md:col-span-3"><PilihEmiten nilai={pilih} onPilih={setPilih} terpakai={ada} keterangan="sudah di watchlist" galat={galat?.fields.emiten} /></div>
        <Kolom label="Status">
          <select className={INPUT} value={st} onChange={(e) => setSt(e.target.value)}>
            {status.map((c) => <option key={String(c.value)} value={String(c.value)}>{c.display_name}</option>)}
          </select>
        </Kolom>
        <Kolom label="Prioritas (1 = tertinggi)">
          <select className={INPUT} value={prioritas} onChange={(e) => setPrioritas(e.target.value)}>
            {[1, 2, 3, 4, 5].map((n) => <option key={n} value={n}>{n}</option>)}
          </select>
        </Kolom>
        <div className="hidden md:block" />
        <Kolom label="Target beli (Rp)" galat={lokal.harga_target_beli ?? galat?.fields.harga_target_beli}>
          <input className={INPUT} inputMode="decimal" value={beli} onChange={(e) => setBeli(e.target.value)} placeholder="opsional" />
        </Kolom>
        <Kolom label="Cut loss (Rp)" galat={lokal.harga_cut_loss ?? galat?.fields.harga_cut_loss}>
          <input className={INPUT} inputMode="decimal" value={cut} onChange={(e) => setCut(e.target.value)} placeholder="opsional" />
        </Kolom>
        <Kolom label="Target jual (Rp)" galat={lokal.harga_target_jual ?? galat?.fields.harga_target_jual}>
          <input className={INPUT} inputMode="decimal" value={jual} onChange={(e) => setJual(e.target.value)} placeholder="opsional" />
        </Kolom>
        <Kolom label="Alasan masuk watchlist" className="md:col-span-3">
          <textarea className={INPUT} rows={2} value={alasan} onChange={(e) => setAlasan(e.target.value)} placeholder="opsional" />
        </Kolom>

        <div className="flex items-center gap-2 md:col-span-3">
          <Button type="submit" disabled={!pilih || simpan.isPending || Object.keys(lokal).length > 0}>{simpan.isPending ? 'Menyimpan…' : 'Simpan'}</Button>
          <Button type="button" varian="abu" onClick={onTutup}>Batal</Button>
          <span className="text-xs text-slate-500">Skenario bear/base/bull diisi lewat tombol “Atur” di baris emitennya.</span>
        </div>
        {simpan.error && <div className="md:col-span-3"><ErrorBox error={simpan.error} /></div>}
      </form>
    </Card>
  )
}

const SINGKAT: Record<SkenarioItem['skenario'], string> = { BEAR: 'Bear', BASE: 'Base', BULL: 'Bull' }

function RingkasSkenario({ w }: { w: Watchlist }) {
  if (w.skenario.length === 0) return <span className="text-slate-400">—</span>
  return (
    <div className="space-y-0.5 text-xs leading-snug">
      {[...w.skenario].sort((a, b) => Number(a.harga_target) - Number(b.harga_target)).map((s) => (
        <div key={s.id} className="whitespace-nowrap" title={s.asumsi || undefined}>
          <span className="text-slate-500">{SINGKAT[s.skenario]}</span> {angka(s.harga_target, 0)}{' '}
          <span className={warnaTanda(s.potensi_persen)}>({persen(s.potensi_persen, 0)})</span>
          {s.probabilitas !== null && <span className="text-slate-400"> · {angka(s.probabilitas, 0)}%</span>}
        </div>
      ))}
      {w.nilai_harapan !== null && (
        <div className="whitespace-nowrap border-t border-slate-100 pt-0.5 font-medium">
          Harapan {angka(w.nilai_harapan, 0)} <span className={warnaTanda(w.potensi_nilai_harapan_persen)}>({persen(w.potensi_nilai_harapan_persen, 0)})</span>
        </div>
      )}
    </div>
  )
}

export default function WatchlistPage() {
  const q = useWatchlist()
  const skema = useSkema('watchlist')
  const { simpan, hapus } = useSimpan('watchlist')
  const status = skema.data?.status?.choices ?? []
  const [tambah, setTambah] = useState(false)
  const [konfirmasi, setKonfirmasi] = useState<number | null>(null)
  const [atur, setAtur] = useState<number | null>(null)
  const ada = new Set((q.data ?? []).map((w) => w.emiten))

  return (
    <div className="space-y-8">
      <section>
        <Judul aksi={!tambah && <Button onClick={() => setTambah(true)}><Plus className="h-4 w-4" /> Tambah emiten</Button>}>Watchlist</Judul>
        {simpan.error && <ErrorBox error={simpan.error} />}
        {hapus.error && <ErrorBox error={hapus.error} />}
        {tambah && <div className="mb-4"><FormTambah ada={ada} status={status} onTutup={() => setTambah(false)} /></div>}
        <Muat q={q} kosong="Watchlist masih kosong. Klik “Tambah emiten” untuk mulai.">
          {(rows) => {
            const grup = new Map<string, Watchlist[]>()
            for (const w of [...rows].sort((a, b) => a.prioritas - b.prioritas)) {
              const arr = grup.get(w.status_display) ?? []
              arr.push(w)
              grup.set(w.status_display, arr)
            }
            return (
              <div className="space-y-4">
                {[...grup.entries()].map(([nama, items]) => (
                  <Card key={nama} judul={`${nama} (${items.length})`}>
                    <div className="overflow-x-auto">
                      <table className="w-full min-w-[56rem] text-left text-sm">
                        <thead>
                          <tr className="text-xs uppercase text-slate-500">
                            <th className="px-2 py-1">Emiten</th>
                            <th className="px-2 py-1 text-right">Harga</th>
                            <th className="px-2 py-1 text-right">Target beli</th>
                            <th className="px-2 py-1 text-right">Cut loss</th>
                            <th className="px-2 py-1 text-right">Target jual</th>
                            <th className="px-2 py-1 text-right" title="Imbalan : risiko">R : R</th>
                            <th className="px-2 py-1">Skenario</th>
                            <th className="px-2 py-1">Status</th>
                            <th className="px-2 py-1 text-right">Aksi</th>
                          </tr>
                        </thead>
                        <tbody>
                          {items.map((w) => (
                            <Fragment key={w.id}>
                              <tr className="border-t border-slate-100 align-top">
                                <td className="px-2 py-2">
                                  <a href={href(`/emiten/${w.emiten_kode}`)} className="font-semibold text-sky-700 hover:underline">{w.emiten_kode}</a>{' '}
                                  <span className="text-slate-500">{w.emiten_nama}</span>
                                  {w.peringatan && <div className="mt-1"><BadgePeringatan tingkat={w.peringatan_tingkat} teks={w.peringatan} /></div>}
                                </td>
                                <td className="px-2 py-2 text-right tabular-nums">{angka(w.harga_terakhir, 0)}</td>
                                <td className="px-2 py-2 text-right tabular-nums">
                                  {angka(w.harga_target_beli, 0)}
                                  {w.selisih_ke_target_beli_persen !== null && (
                                    <div className={`text-xs ${warnaTanda(-w.selisih_ke_target_beli_persen)}`} title="Selisih harga sekarang ke target beli (negatif = sudah di area beli)">{persen(w.selisih_ke_target_beli_persen, 1)}</div>
                                  )}
                                </td>
                                <td className="px-2 py-2 text-right tabular-nums">
                                  {angka(w.harga_cut_loss, 0)}
                                  {w.jarak_cut_loss_persen !== null && <div className={`text-xs ${warnaTanda(w.jarak_cut_loss_persen)}`} title="Harga sekarang masih berapa persen di atas cut loss">{persen(w.jarak_cut_loss_persen, 1)}</div>}
                                </td>
                                <td className="px-2 py-2 text-right tabular-nums">
                                  {angka(w.harga_target_jual, 0)}
                                  {w.potensi_target_jual_persen !== null && <div className={`text-xs ${warnaTanda(w.potensi_target_jual_persen)}`} title="Potensi naik dari harga sekarang">{persen(w.potensi_target_jual_persen, 1)}</div>}
                                </td>
                                <td className="px-2 py-2 text-right tabular-nums">{w.rasio_risiko_imbalan === null ? '—' : `${angka(w.rasio_risiko_imbalan, 1)} : 1`}</td>
                                <td className="px-2 py-2"><RingkasSkenario w={w} /></td>
                                <td className="px-2 py-2">
                                  <select
                                    value={w.status}
                                    disabled={simpan.isPending}
                                    onChange={(e) => simpan.mutate({ id: w.id, data: { status: e.target.value } })}
                                    className="rounded border border-slate-300 px-1 py-0.5 text-sm"
                                  >
                                    {status.map((c) => <option key={String(c.value)} value={String(c.value)}>{c.display_name}</option>)}
                                  </select>
                                </td>
                                <td className="px-2 py-2 text-right">
                                  {konfirmasi === w.id ? (
                                    <span className="inline-flex items-center gap-2 text-xs">
                                      <span className="text-slate-600">Hapus {w.emiten_kode}?</span>
                                      <Button varian="bahaya" className="!px-2 !py-0.5 text-xs" disabled={hapus.isPending}
                                        onClick={() => hapus.mutate(w.id, { onSettled: () => setKonfirmasi(null) })}>Ya, hapus</Button>
                                      <Button varian="abu" className="!px-2 !py-0.5 text-xs" onClick={() => setKonfirmasi(null)}>Batal</Button>
                                    </span>
                                  ) : (
                                    <span className="inline-flex items-center gap-1">
                                      <button type="button" title="Atur target, cut loss, dan skenario" aria-label={`Atur harga ${w.emiten_kode}`}
                                        className={`inline-flex items-center gap-1 rounded px-1.5 py-1 text-xs hover:bg-sky-50 ${atur === w.id ? 'bg-sky-100 text-sky-800' : 'text-sky-700'}`}
                                        onClick={() => setAtur(atur === w.id ? null : w.id)}>
                                        <SlidersHorizontal className="h-3.5 w-3.5" /> Atur
                                      </button>
                                      <button type="button" title={`Hapus ${w.emiten_kode} dari watchlist`} aria-label={`Hapus ${w.emiten_kode}`}
                                        className="rounded p-1 text-slate-400 hover:bg-rose-50 hover:text-rose-600" onClick={() => setKonfirmasi(w.id)}>
                                        <Trash2 className="h-4 w-4" />
                                      </button>
                                    </span>
                                  )}
                                </td>
                              </tr>
                              {atur === w.id && (
                                <tr>
                                  <td colSpan={9} className="px-2 pb-3">
                                    <WatchlistEditor key={w.id} w={w} onTutup={() => setAtur(null)} />
                                  </td>
                                </tr>
                              )}
                            </Fragment>
                          ))}
                        </tbody>
                      </table>
                    </div>
                  </Card>
                ))}
              </div>
            )
          }}
        </Muat>
      </section>

      <PortofolioPanel />
      <AsetLainPanel />
      <RencanaPanel />
    </div>
  )
}
