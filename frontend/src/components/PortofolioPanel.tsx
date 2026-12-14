import { useState } from 'react'
import { Pencil, Plus, Trash2, X } from 'lucide-react'
import { useDaftar, useSimpan } from '@/hooks/useApi'
import { ApiError } from '@/lib/api'
import { Badge, Button, Card, Empty, ErrorBox, Judul, KodeEmiten, Spinner, Stat } from '@/components/ui'
import { BadgePeringatan, INPUT, Kolom, PilihEmiten } from '@/components/FormBantu'
import { angka, persen, rupiah, tanggal, warnaTanda } from '@/lib/format'
import { angkaInput, teksInput } from '@/lib/rencanaHitung'
import { FormAset, LABEL_JENIS, modalAset, TabelAsetLain, URUTAN_JENIS_ASET, WARNA_KELAS } from '@/components/AsetLain'
import type { AsetLain, Emiten, PosisiPortofolio } from '@/lib/types'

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

interface Kelas { kode: string; label: string; modal: number; pasar: number }

/** Alokasi per kelas aset, at cost (modal) dan at market value (nilai pasar). */
function Alokasi({ kelas }: { kelas: Kelas[] }) {
  const totalModal = kelas.reduce((a, k) => a + k.modal, 0)
  const totalPasar = kelas.reduce((a, k) => a + k.pasar, 0)
  const urut = [...kelas].sort((a, b) => b.pasar - a.pasar)
  const ur = totalPasar - totalModal
  const Batang = ({ judul, nilai, total }: { judul: string; nilai: (k: Kelas) => number; total: number }) => (
    <div>
      <div className="mb-1 text-xs text-slate-500">{judul}</div>
      <div className="flex h-3 overflow-hidden rounded bg-slate-100">
        {total > 0 && urut.map((k) => <span key={k.kode} className={WARNA_KELAS[k.kode] ?? 'bg-slate-400'} style={{ width: `${(nilai(k) / total) * 100}%` }} title={`${k.label}: ${persen((nilai(k) / total) * 100, 1)}`} />)}
      </div>
    </div>
  )
  return (
    <Card judul="Alokasi portofolio">
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <Stat label="Total modal (at cost)" nilai={rupiah(totalModal)} />
        <Stat label="Total nilai pasar (at market)" nilai={rupiah(totalPasar)} />
        <Stat label="Untung / rugi" nilai={rupiah(ur)} tanda={ur} />
        <Stat label="Imbal hasil" nilai={persen(totalModal > 0 ? (ur / totalModal) * 100 : null, 2)} tanda={totalModal > 0 ? ur : null} />
      </div>
      <div className="mt-4 space-y-2">
        <Batang judul="At cost" nilai={(k) => k.modal} total={totalModal} />
        <Batang judul="At market value" nilai={(k) => k.pasar} total={totalPasar} />
      </div>
      <div className="mt-3 overflow-x-auto">
        <table className="w-full min-w-[36rem] text-sm">
          <thead>
            <tr className="text-left text-xs uppercase text-slate-500">
              <th className="px-2 py-1">Kelas aset</th>
              <th className="px-2 py-1 text-right">Modal</th>
              <th className="px-2 py-1 text-right">% at cost</th>
              <th className="px-2 py-1 text-right">Nilai pasar</th>
              <th className="px-2 py-1 text-right">% at market</th>
              <th className="px-2 py-1 text-right">Untung / rugi</th>
            </tr>
          </thead>
          <tbody>
            {urut.map((k) => (
              <tr key={k.kode} className="border-t border-slate-100">
                <td className="px-2 py-1.5"><span className={`mr-2 inline-block h-2.5 w-2.5 rounded-sm ${WARNA_KELAS[k.kode] ?? 'bg-slate-400'}`} />{k.label}</td>
                <td className="px-2 py-1.5 text-right tabular-nums">{rupiah(k.modal)}</td>
                <td className="px-2 py-1.5 text-right tabular-nums">{totalModal > 0 ? persen((k.modal / totalModal) * 100, 1) : '—'}</td>
                <td className="px-2 py-1.5 text-right tabular-nums">{rupiah(k.pasar)}</td>
                <td className="px-2 py-1.5 text-right tabular-nums font-medium">{totalPasar > 0 ? persen((k.pasar / totalPasar) * 100, 1) : '—'}</td>
                <td className={`px-2 py-1.5 text-right tabular-nums ${warnaTanda(k.pasar - k.modal)}`}>{rupiah(k.pasar - k.modal)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </Card>
  )
}

function TabelSaham({ rows, totalPasar, onUbah }: { rows: PosisiPortofolio[]; totalPasar: number; onUbah: (p: PosisiPortofolio) => void }) {
  const { hapus } = useSimpan('posisi-portofolio')
  const [konfirmasi, setKonfirmasi] = useState<number | null>(null)
  const setForm = onUbah
  return (
    <Card judul={`Saham (${rows.length})`}>
      {hapus.error && <ErrorBox error={hapus.error} />}
      <div className="mb-3"><Sektor rows={rows} /></div>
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
                  <KodeEmiten k={p.emiten_kode} />{' '}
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
                  {p.nilai_pasar !== null && totalPasar > 0 ? persen((p.nilai_pasar / totalPasar) * 100, 1) : '—'}
                  {p.rencana?.alokasi_persen != null && (
                    <div className={`text-xs ${p.nilai_pasar !== null && totalPasar > 0 && (p.nilai_pasar / totalPasar) * 100 - Number(p.rencana.alokasi_persen) > 2 ? 'text-rose-600' : 'text-slate-400'}`} title="Porsi yang direncanakan">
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
        Cut loss, Target 1, dan porsi rencana diambil dari watchlist &amp; rencana emiten itu (tombol “Atur” di Watchlist).
        Bobot = nilai pasar posisi ÷ total nilai pasar seluruh portofolio (saham + aset lain).
      </p>
    </Card>
  )
}

/** Portofolio gabungan: saham + kas, valas, deposito, obligasi, reksa dana, emas, dll.
 *  Alokasi ditampilkan at cost (modal) dan at market value (nilai pasar). */
export default function PortofolioPanel() {
  const q = useDaftar<PosisiPortofolio>('posisi-portofolio')
  const qa = useDaftar<AsetLain>('aset-lain')
  const [formSaham, setFormSaham] = useState<'baru' | PosisiPortofolio | null>(null)
  const [formAset, setFormAset] = useState<'baru' | AsetLain | null>(null)
  const saham = q.data ?? []
  const aset = qa.data ?? []
  const ada = new Set(saham.map((p) => p.emiten))

  const kelas: Kelas[] = []
  if (saham.length > 0) {
    kelas.push({
      kode: 'Saham', label: 'Saham',
      modal: saham.reduce((a, p) => a + (p.nilai_modal ?? 0), 0),
      pasar: saham.reduce((a, p) => a + (p.nilai_pasar ?? p.nilai_modal ?? 0), 0),
    })
  }
  for (const j of URUTAN_JENIS_ASET) {
    const isi = aset.filter((a) => a.jenis === j && a.nilai_idr !== null)
    if (isi.length === 0) continue
    kelas.push({ kode: j, label: LABEL_JENIS[j], modal: isi.reduce((s, a) => s + (modalAset(a) ?? 0), 0), pasar: isi.reduce((s, a) => s + (a.nilai_idr ?? 0), 0) })
  }
  const totalPasar = kelas.reduce((a, k) => a + k.pasar, 0)
  const valas = aset.filter((a) => a.mata_uang !== 'IDR').reduce((s, a) => s + (a.nilai_idr ?? 0), 0)
  const tanpaHarga = saham.filter((p) => p.nilai_pasar === null).length
  const bahaya = saham.filter((p) => p.peringatan_tingkat === 'bahaya').length + aset.filter((a) => a.peringatan_tingkat === 'bahaya').length

  return (
    <section>
      <Judul aksi={formSaham === null && formAset === null && (
        <span className="flex flex-wrap gap-2">
          <Button onClick={() => setFormSaham('baru')}><Plus className="h-4 w-4" /> Tambah saham</Button>
          <Button onClick={() => setFormAset('baru')}><Plus className="h-4 w-4" /> Tambah kas / aset lain</Button>
        </span>
      )}>Portofolio</Judul>
      {formSaham !== null && (
        <div className="mb-4">
          <FormPosisi key={formSaham === 'baru' ? 'baru' : formSaham.id} ada={ada} awal={formSaham === 'baru' ? null : formSaham} onTutup={() => setFormSaham(null)} />
        </div>
      )}
      {formAset !== null && (
        <div className="mb-4">
          <FormAset key={formAset === 'baru' ? 'baru' : formAset.id} awal={formAset === 'baru' ? null : formAset} onTutup={() => setFormAset(null)} />
        </div>
      )}
      {q.isPending || qa.isPending ? <Spinner /> : q.error || qa.error ? <ErrorBox error={q.error ?? qa.error} /> : kelas.length === 0 && saham.length === 0 && aset.length === 0 ? (
        <Empty teks="Portofolio masih kosong. Tambahkan saham yang Anda miliki, atau kas, USD, deposito, obligasi, reksa dana, dan emas." />
      ) : (
        <div className="space-y-4">
          {kelas.length > 0 && <Alokasi kelas={kelas} />}
          {(tanpaHarga > 0 || bahaya > 0 || valas > 0) && (
            <div className="flex flex-wrap gap-x-4 gap-y-1 text-xs text-slate-500">
              {bahaya > 0 && <span className="text-rose-600">{bahaya} aset perlu perhatian (menembus cut loss / lewat jatuh tempo)</span>}
              {tanpaHarga > 0 && <span>{tanpaHarga} saham belum ada harga pasar, dihitung memakai modal</span>}
              {valas > 0 && totalPasar > 0 && <span>Eksposur mata uang asing {persen((valas / totalPasar) * 100, 1)} ({rupiah(valas)})</span>}
            </div>
          )}
          {saham.length > 0 && <TabelSaham rows={saham} totalPasar={totalPasar} onUbah={setFormSaham} />}
          {aset.length > 0 && <TabelAsetLain rows={aset} totalPasar={totalPasar} onUbah={setFormAset} />}
        </div>
      )}
    </section>
  )
}
