import { useState } from 'react'
import { Pencil, Plus, Trash2, X } from 'lucide-react'
import { useDaftar, useSimpan } from '@/hooks/useApi'
import { ApiError } from '@/lib/api'
import { Badge, Button, Card, ErrorBox, Judul, Muat, Stat } from '@/components/ui'
import { BadgePeringatan, INPUT, Kolom, PilihEmiten } from '@/components/FormBantu'
import { angka, persen, rupiah, tanggal, warnaTanda } from '@/lib/format'
import { angkaInput, teksInput } from '@/lib/rencanaHitung'
import { href } from '@/lib/router'
import type { Emiten, PosisiPortofolio } from '@/lib/types'

function FormPosisi({ ada, awal, onTutup }: { ada: Set<number>; awal: PosisiPortofolio | null; onTutup: () => void }) {
  const { simpan } = useSimpan('posisi-portofolio')
  const [pilih, setPilih] = useState<Emiten | null>(null)
  const [lot, setLot] = useState(awal ? String(awal.jumlah_lot) : '')
  const [rata, setRata] = useState(awal ? teksInput(awal.harga_rata_rata) : '')
  const [tgl, setTgl] = useState(awal?.tanggal_beli ?? '')
  const [catatan, setCatatan] = useState(awal?.catatan ?? '')
  const galat = simpan.error instanceof ApiError ? simpan.error : null
  const nLot = angkaInput(lot)
  const nRata = angkaInput(rata)
  const lokal = {
    lot: nLot !== null && (!Number.isInteger(nLot) || nLot < 1) ? 'Jumlah lot harus bilangan bulat minimal 1.' : null,
    rata: nRata !== null && nRata <= 0 ? 'Harga rata-rata harus lebih dari 0.' : null,
  }
  const lengkap = (awal !== null || pilih !== null) && nLot !== null && nRata !== null && !lokal.lot && !lokal.rata

  function kirim(e: React.FormEvent) {
    e.preventDefault()
    if (!lengkap) return
    const data = { jumlah_lot: nLot, harga_rata_rata: nRata, tanggal_beli: tgl || null, catatan }
    simpan.mutate(awal ? { id: awal.id, data } : { data: { ...data, emiten: pilih?.id } }, { onSuccess: onTutup })
  }

  return (
    <Card judul={awal ? `Ubah posisi ${awal.emiten_kode}` : 'Tambah posisi portofolio'}
      aksi={<button type="button" onClick={onTutup} aria-label="Tutup" className="text-slate-400 hover:text-slate-600"><X className="h-4 w-4" /></button>}>
      <form onSubmit={kirim} className="grid gap-3 md:grid-cols-4">
        <div className="md:col-span-4">
          {awal
            ? <div className="rounded-md border border-slate-200 bg-slate-50 px-3 py-1.5 text-sm"><b>{awal.emiten_kode}</b> <span className="text-slate-600">{awal.emiten_nama}</span></div>
            : <PilihEmiten nilai={pilih} onPilih={setPilih} terpakai={ada} keterangan="sudah di portofolio" galat={galat?.fields.emiten} />}
        </div>
        <Kolom label="Jumlah lot (1 lot = 100 lembar)" galat={lokal.lot ?? galat?.fields.jumlah_lot}>
          <input className={INPUT} inputMode="numeric" value={lot} onChange={(e) => setLot(e.target.value)} />
        </Kolom>
        <Kolom label="Harga beli rata-rata (Rp)" galat={lokal.rata ?? galat?.fields.harga_rata_rata}>
          <input className={INPUT} inputMode="decimal" value={rata} onChange={(e) => setRata(e.target.value)} />
        </Kolom>
        <Kolom label="Tanggal beli pertama" galat={galat?.fields.tanggal_beli}>
          <input type="date" className={INPUT} value={tgl} onChange={(e) => setTgl(e.target.value)} />
        </Kolom>
        <Kolom label="Catatan">
          <input className={INPUT} value={catatan} onChange={(e) => setCatatan(e.target.value)} placeholder="opsional" />
        </Kolom>
        <div className="flex items-center gap-2 md:col-span-4">
          <Button type="submit" disabled={!lengkap || simpan.isPending}>{simpan.isPending ? 'Menyimpan…' : 'Simpan'}</Button>
          <Button type="button" varian="abu" onClick={onTutup}>Batal</Button>
          <span className="text-xs text-slate-500">Isi lot total dan harga rata-rata setelah semua pembelian (bukan per transaksi).</span>
        </div>
        {simpan.error && !galat?.fields.emiten && Object.keys(galat?.fields ?? {}).length === 0 && <div className="md:col-span-4"><ErrorBox error={simpan.error} /></div>}
      </form>
    </Card>
  )
}

function Sektor({ rows }: { rows: PosisiPortofolio[] }) {
  const per = new Map<string, number>()
  let total = 0
  for (const r of rows) {
    if (r.nilai_pasar === null) continue
    per.set(r.sektor ?? 'Tanpa sektor', (per.get(r.sektor ?? 'Tanpa sektor') ?? 0) + r.nilai_pasar)
    total += r.nilai_pasar
  }
  if (total <= 0) return null
  const urut = [...per.entries()].sort((a, b) => b[1] - a[1])
  return (
    <div>
      <div className="mb-1 text-xs font-medium text-slate-600">Bobot per sektor</div>
      <ul className="space-y-1">
        {urut.map(([nama, nilai]) => (
          <li key={nama} className="flex items-center gap-2 text-xs">
            <span className="w-40 shrink-0 truncate" title={nama}>{nama}</span>
            <span className="h-2 flex-1 overflow-hidden rounded bg-slate-100"><span className="block h-full bg-sky-500" style={{ width: `${(nilai / total) * 100}%` }} /></span>
            <span className="w-12 text-right tabular-nums">{persen((nilai / total) * 100, 1)}</span>
          </li>
        ))}
      </ul>
    </div>
  )
}

/** Portofolio: posisi saham yang dimiliki, untung/rugi, bobot, dan jarak ke cut loss / target dari rencananya. */
export default function PortofolioPanel() {
  const q = useDaftar<PosisiPortofolio>('posisi-portofolio')
  const { hapus } = useSimpan('posisi-portofolio')
  const [form, setForm] = useState<'baru' | PosisiPortofolio | null>(null)
  const [konfirmasi, setKonfirmasi] = useState<number | null>(null)
  const ada = new Set((q.data ?? []).map((p) => p.emiten))

  return (
    <section>
      <Judul aksi={form === null && <Button onClick={() => setForm('baru')}><Plus className="h-4 w-4" /> Tambah posisi</Button>}>Portofolio</Judul>
      {hapus.error && <ErrorBox error={hapus.error} />}
      {form !== null && (
        <div className="mb-4">
          <FormPosisi key={form === 'baru' ? 'baru' : form.id} ada={ada} awal={form === 'baru' ? null : form} onTutup={() => setForm(null)} />
        </div>
      )}
      <Muat q={q} kosong="Belum ada posisi. Klik “Tambah posisi” untuk mencatat saham yang Anda miliki.">
        {(rows) => {
          const modal = rows.reduce((a, r) => a + (r.nilai_modal ?? 0), 0)
          const lengkap = rows.filter((r) => r.nilai_pasar !== null)
          const pasar = lengkap.reduce((a, r) => a + (r.nilai_pasar ?? 0), 0)
          const modalLengkap = lengkap.reduce((a, r) => a + (r.nilai_modal ?? 0), 0)
          const ur = pasar - modalLengkap
          const urPct = modalLengkap > 0 ? (ur / modalLengkap) * 100 : null
          const bahaya = rows.filter((r) => r.peringatan_tingkat === 'bahaya').length
          const tanpaHarga = rows.length - lengkap.length
          return (
            <div className="space-y-4">
              <Card>
                <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-5">
                  <Stat label="Posisi" nilai={rows.length} sub={bahaya > 0 ? <span className="text-rose-600">{bahaya} menembus cut loss</span> : undefined} />
                  <Stat label="Modal" nilai={rupiah(modal)} />
                  <Stat label="Nilai pasar" nilai={rupiah(pasar)} sub={tanpaHarga > 0 ? `${tanpaHarga} posisi belum ada harga` : undefined} />
                  <Stat label="Untung / rugi" nilai={rupiah(ur)} tanda={ur} />
                  <Stat label="Imbal hasil" nilai={persen(urPct, 2)} tanda={urPct} />
                </div>
                <div className="mt-4"><Sektor rows={rows} /></div>
              </Card>
              <Card judul={`Posisi (${rows.length})`}>
                <div className="overflow-x-auto">
                  <table className="w-full min-w-[60rem] text-left text-sm">
                    <thead>
                      <tr className="text-xs uppercase text-slate-500">
                        <th className="px-2 py-1">Emiten</th>
                        <th className="px-2 py-1 text-right">Lot</th>
                        <th className="px-2 py-1 text-right">Rata-rata</th>
                        <th className="px-2 py-1 text-right">Harga</th>
                        <th className="px-2 py-1 text-right">Nilai pasar</th>
                        <th className="px-2 py-1 text-right">Untung / rugi</th>
                        <th className="px-2 py-1 text-right">Bobot</th>
                        <th className="px-2 py-1 text-right">Cut loss</th>
                        <th className="px-2 py-1 text-right">Target 1</th>
                        <th className="px-2 py-1">Rencana</th>
                        <th className="px-2 py-1 text-right">Aksi</th>
                      </tr>
                    </thead>
                    <tbody>
                      {[...rows].sort((a, b) => (b.nilai_pasar ?? 0) - (a.nilai_pasar ?? 0)).map((p) => (
                        <tr key={p.id} className="border-t border-slate-100 align-top">
                          <td className="px-2 py-2">
                            <a href={href(`/emiten/${p.emiten_kode}`)} className="font-semibold text-sky-700 hover:underline">{p.emiten_kode}</a>{' '}
                            <span className="text-slate-500">{p.emiten_nama}</span>
                            {p.tanggal_beli && <div className="text-xs text-slate-400">sejak {tanggal(p.tanggal_beli)}</div>}
                            {p.peringatan && <div className="mt-1"><BadgePeringatan tingkat={p.peringatan_tingkat} teks={p.peringatan} /></div>}
                          </td>
                          <td className="px-2 py-2 text-right tabular-nums">{angka(p.jumlah_lot, 0)}</td>
                          <td className="px-2 py-2 text-right tabular-nums">{angka(p.harga_rata_rata, 0)}</td>
                          <td className="px-2 py-2 text-right tabular-nums">{angka(p.harga_terakhir, 0)}</td>
                          <td className="px-2 py-2 text-right tabular-nums">{angka(p.nilai_pasar, 0)}</td>
                          <td className={`px-2 py-2 text-right tabular-nums ${warnaTanda(p.untung_rugi)}`}>
                            {angka(p.untung_rugi, 0)}
                            <div className="text-xs">{persen(p.untung_rugi_persen, 1)}</div>
                          </td>
                          <td className="px-2 py-2 text-right tabular-nums">
                            {persen(p.bobot_persen, 1)}
                            {p.rencana?.alokasi_persen != null && (
                              <div className={`text-xs ${p.rencana.selisih_bobot_persen !== null && p.rencana.selisih_bobot_persen > 2 ? 'text-rose-600' : 'text-slate-400'}`} title="Porsi yang direncanakan">
                                rencana {angka(p.rencana.alokasi_persen, 0)}%
                              </div>
                            )}
                          </td>
                          <td className="px-2 py-2 text-right tabular-nums">
                            {p.rencana ? angka(p.rencana.harga_cut_loss, 0) : '—'}
                            {p.rencana?.jarak_cut_loss_persen != null && <div className={`text-xs ${warnaTanda(p.rencana.jarak_cut_loss_persen)}`}>{persen(p.rencana.jarak_cut_loss_persen, 1)}</div>}
                          </td>
                          <td className="px-2 py-2 text-right tabular-nums">
                            {p.rencana ? angka(p.rencana.target_1, 0) : '—'}
                            {p.rencana?.potensi_target_1_persen != null && <div className={`text-xs ${warnaTanda(p.rencana.potensi_target_1_persen)}`}>{persen(p.rencana.potensi_target_1_persen, 1)}</div>}
                          </td>
                          <td className="px-2 py-2">
                            {p.rencana
                              ? <span className="inline-flex flex-wrap gap-1"><Badge warna={p.rencana.jenis === 'TRADING' ? 'kuning' : 'biru'}>{p.rencana.jenis_display}</Badge><Badge>{p.rencana.status_display}</Badge></span>
                              : <span className="text-xs text-amber-700">belum ada rencana</span>}
                          </td>
                          <td className="px-2 py-2 text-right">
                            {konfirmasi === p.id ? (
                              <span className="inline-flex items-center gap-2 text-xs">
                                <span className="text-slate-600">Hapus {p.emiten_kode}?</span>
                                <Button varian="bahaya" className="!px-2 !py-0.5 text-xs" disabled={hapus.isPending}
                                  onClick={() => hapus.mutate(p.id, { onSettled: () => setKonfirmasi(null) })}>Ya, hapus</Button>
                                <Button varian="abu" className="!px-2 !py-0.5 text-xs" onClick={() => setKonfirmasi(null)}>Batal</Button>
                              </span>
                            ) : (
                              <span className="inline-flex items-center gap-1">
                                <button type="button" title={`Ubah posisi ${p.emiten_kode}`} aria-label={`Ubah ${p.emiten_kode}`}
                                  className="rounded p-1 text-slate-400 hover:bg-sky-50 hover:text-sky-700" onClick={() => setForm(p)}><Pencil className="h-4 w-4" /></button>
                                <button type="button" title={`Hapus ${p.emiten_kode} dari portofolio`} aria-label={`Hapus ${p.emiten_kode}`}
                                  className="rounded p-1 text-slate-400 hover:bg-rose-50 hover:text-rose-600" onClick={() => setKonfirmasi(p.id)}><Trash2 className="h-4 w-4" /></button>
                              </span>
                            )}
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
                <p className="mt-3 text-xs text-slate-500">
                  Cut loss dan Target 1 diambil dari rencana (bagian di bawah); lencana peringatan memakai cut loss/target jual watchlist bila belum ada rencana.
                  Bobot = nilai pasar posisi ÷ total nilai pasar portofolio.
                </p>
              </Card>
            </div>
          )
        }}
      </Muat>
    </section>
  )
}
