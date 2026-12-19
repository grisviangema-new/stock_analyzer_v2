import { Fragment, useState } from 'react'
import { Plus, SlidersHorizontal, Trash2, X } from 'lucide-react'
import { useSimpan, useSkema, useWatchlist } from '@/hooks/useApi'
import { ApiError } from '@/lib/api'
import { Badge, Button, Card, ErrorBox, Judul, KodeEmiten, Muat } from '@/components/ui'
import { BadgePeringatan, INPUT, Kolom, PilihEmiten } from '@/components/FormBantu'
import WatchlistEditor from '@/components/WatchlistEditor'
import PortofolioPanel from '@/components/PortofolioPanel'
import { angka, persen, tanggal, warnaTanda } from '@/lib/format'
import { angkaInput, cekUrutanRencana } from '@/lib/rencanaHitung'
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
  const [jenis, setJenis] = useState('INVESTASI')
  const [beli, setBeli] = useState('')
  const [cut, setCut] = useState('')
  const [jual, setJual] = useState('')
  const [alasan, setAlasan] = useState('')
  const galat = simpan.error instanceof ApiError ? simpan.error : null
  const lokal = cekUrutanRencana(null, angkaInput(beli), angkaInput(cut), angkaInput(jual), null)

  function kirim(e: React.FormEvent) {
    e.preventDefault()
    if (!pilih || Object.keys(lokal).length > 0) return
    simpan.mutate(
      {
        data: {
          emiten: pilih.id, status: st, jenis, prioritas: Number(prioritas), alasan,
          zona_beli_atas: angkaInput(beli), harga_cut_loss: angkaInput(cut), target_1: angkaInput(jual),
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
        <Kolom label="Jenis rencana">
          <select className={INPUT} value={jenis} onChange={(e) => setJenis(e.target.value)}>
            <option value="INVESTASI">Investment plan (jangka panjang)</option>
            <option value="TRADING">Trading plan (jangka pendek)</option>
          </select>
        </Kolom>
        <Kolom label="Target beli / zona beli atas (Rp)" galat={lokal.zona_beli_atas ?? galat?.fields.zona_beli_atas}>
          <input className={INPUT} inputMode="decimal" value={beli} onChange={(e) => setBeli(e.target.value)} placeholder="opsional" />
        </Kolom>
        <Kolom label="Cut loss (Rp)" galat={lokal.harga_cut_loss ?? galat?.fields.harga_cut_loss}>
          <input className={INPUT} inputMode="decimal" value={cut} onChange={(e) => setCut(e.target.value)} placeholder="opsional" />
        </Kolom>
        <Kolom label="Target 1 / target jual (Rp)" galat={lokal.target_1 ?? galat?.fields.target_1}>
          <input className={INPUT} inputMode="decimal" value={jual} onChange={(e) => setJual(e.target.value)} placeholder="opsional" />
        </Kolom>
        <Kolom label="Alasan / tesis" className="md:col-span-3">
          <textarea className={INPUT} rows={2} value={alasan} onChange={(e) => setAlasan(e.target.value)} placeholder="opsional" />
        </Kolom>

        <div className="flex items-center gap-2 md:col-span-3">
          <Button type="submit" disabled={!pilih || simpan.isPending || Object.keys(lokal).length > 0}>{simpan.isPending ? 'Menyimpan…' : 'Simpan'}</Button>
          <Button type="button" varian="abu" onClick={onTutup}>Batal</Button>
          <span className="text-xs text-slate-500">Rencana lengkap (zona beli bawah, target 2, porsi, kondisi keluar, skenario) diisi lewat tombol “Atur”.</span>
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
        <Judul aksi={!tambah && <Button onClick={() => setTambah(true)}><Plus className="h-4 w-4" /> Tambah emiten</Button>} sub="Saham yang dipantau beserta rencana beli/jual (zona beli, target, cut loss). Portofolio dan alokasi aset ada di bawah.">Watchlist &amp; rencana trading/investasi</Judul>
        {simpan.error && <ErrorBox error={simpan.error} />}
        {hapus.error && <ErrorBox error={hapus.error} />}
        {tambah && <div className="mb-4"><FormTambah ada={ada} status={status} onTutup={() => setTambah(false)} /></div>}
        <Muat q={q} kosong="Watchlist masih kosong. Klik “Tambah emiten” untuk mulai.">
          {(rows) => {
            const grup = new Map<string, Watchlist[]>()
            const urutStatus = status.map((c) => String(c.value))
            for (const w of [...rows].sort((a, b) => urutStatus.indexOf(a.status) - urutStatus.indexOf(b.status) || a.prioritas - b.prioritas)) {
              const arr = grup.get(w.status_display) ?? []
              arr.push(w)
              grup.set(w.status_display, arr)
            }
            const hariIni = new Date().toISOString().slice(0, 10)
            return (
              <div className="space-y-4">
                {[...grup.entries()].map(([nama, items]) => (
                  <Card key={nama} judul={`${nama} (${items.length})`}>
                    <div className="overflow-x-auto">
                      <table className="w-full min-w-[64rem] text-left text-sm">
                        <thead>
                          <tr className="text-xs uppercase text-slate-500">
                            <th className="px-2 py-1">Emiten</th>
                            <th className="px-2 py-1 text-right">Harga</th>
                            <th className="px-2 py-1 text-right">Zona beli</th>
                            <th className="px-2 py-1 text-right">Cut loss</th>
                            <th className="px-2 py-1 text-right">Target 1 / 2</th>
                            <th className="px-2 py-1 text-right" title="Imbalan : risiko untuk Target 1">R : R</th>
                            <th className="px-2 py-1 text-right" title="Porsi dari portofolio yang direncanakan">Porsi</th>
                            <th className="px-2 py-1">Skenario</th>
                            <th className="px-2 py-1">Status</th>
                            <th className="px-2 py-1 text-right">Aksi</th>
                          </tr>
                        </thead>
                        <tbody>
                          {items.map((w) => {
                            const lewatTinjau = w.tanggal_tinjau !== null && w.tanggal_tinjau < hariIni && w.status !== 'SELESAI' && w.status !== 'HINDARI'
                            const zona = w.zona_beli_bawah !== null && w.zona_beli_atas !== null && w.zona_beli_bawah !== w.zona_beli_atas
                              ? `${angka(w.zona_beli_bawah, 0)}–${angka(w.zona_beli_atas, 0)}` : angka(w.zona_beli_atas ?? w.zona_beli_bawah, 0)
                            return (
                              <Fragment key={w.id}>
                                <tr className="border-t border-slate-100 align-top">
                                  <td className="px-2 py-2">
                                    <KodeEmiten k={w.emiten_kode} />{' '}
                                    <span className="text-slate-500">{w.emiten_nama}</span>
                                    <div className="mt-1 flex flex-wrap gap-1">
                                      <Badge warna={w.jenis === 'TRADING' ? 'kuning' : 'biru'}>{w.jenis === 'TRADING' ? 'Trading' : 'Investasi'}</Badge>
                                      {w.posisi_lot !== null && <Badge warna="hijau">Dimiliki {angka(w.posisi_lot, 0)} lot</Badge>}
                                      {w.horizon && <Badge>{w.horizon}</Badge>}
                                      {lewatTinjau && <Badge warna="merah">Tinjau ulang {tanggal(w.tanggal_tinjau)}</Badge>}
                                      <BadgePeringatan tingkat={w.peringatan_tingkat} teks={w.peringatan} />
                                    </div>
                                    {w.alasan && <div className="mt-1 line-clamp-2 max-w-md text-xs text-slate-500" title={w.alasan}>{w.alasan}</div>}
                                  </td>
                                  <td className="px-2 py-2 text-right tabular-nums">{angka(w.harga_terakhir, 0)}</td>
                                  <td className="px-2 py-2 text-right tabular-nums">
                                    {zona}
                                    {w.selisih_ke_zona_beli_persen !== null && (
                                      <div className={`text-xs ${warnaTanda(-w.selisih_ke_zona_beli_persen)}`} title="Selisih harga sekarang ke batas atas zona beli (negatif = sudah di area beli)">{persen(w.selisih_ke_zona_beli_persen, 1)}</div>
                                    )}
                                  </td>
                                  <td className="px-2 py-2 text-right tabular-nums">
                                    {angka(w.harga_cut_loss, 0)}
                                    {w.jarak_cut_loss_persen !== null && <div className={`text-xs ${warnaTanda(w.jarak_cut_loss_persen)}`} title="Harga sekarang masih berapa persen di atas cut loss">{persen(w.jarak_cut_loss_persen, 1)}</div>}
                                  </td>
                                  <td className="px-2 py-2 text-right tabular-nums">
                                    {angka(w.target_1, 0)}{w.target_2 !== null && <span className="text-slate-400"> / {angka(w.target_2, 0)}</span>}
                                    {w.potensi_target_1_persen !== null && <div className={`text-xs ${warnaTanda(w.potensi_target_1_persen)}`} title="Potensi naik ke Target 1 dari harga sekarang">{persen(w.potensi_target_1_persen, 1)}</div>}
                                  </td>
                                  <td className="px-2 py-2 text-right tabular-nums">{w.rasio_risiko_imbalan === null ? '—' : `${angka(w.rasio_risiko_imbalan, 1)} : 1`}</td>
                                  <td className="px-2 py-2 text-right tabular-nums">{w.alokasi_persen === null ? '—' : `${angka(w.alokasi_persen, 0)}%`}</td>
                                  <td className="px-2 py-2"><RingkasSkenario w={w} /></td>
                                  <td className="px-2 py-2">
                                    <select
                                      value={w.status}
                                      disabled={simpan.isPending}
                                      aria-label={`Status ${w.emiten_kode}`}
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
                                        <button type="button" title="Atur rencana: zona beli, cut loss, target, porsi, tesis, skenario" aria-label={`Atur rencana ${w.emiten_kode}`}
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
                                    <td colSpan={10} className="px-2 pb-3">
                                      <WatchlistEditor key={w.id} w={w} onTutup={() => setAtur(null)} />
                                    </td>
                                  </tr>
                                )}
                              </Fragment>
                            )
                          })}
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
    </div>
  )
}
