import { useState } from 'react'
import { Pencil, Plus, Trash2, X } from 'lucide-react'
import { useDaftar, useSimpan, useSkema } from '@/hooks/useApi'
import { ApiError } from '@/lib/api'
import { Badge, Button, Card, Empty, ErrorBox, Judul, Spinner } from '@/components/ui'
import { BadgePeringatan, INPUT, Kolom, PilihEmiten } from '@/components/FormBantu'
import { angka, persen, tanggal, warnaTanda } from '@/lib/format'
import { angkaInput, cekUrutanRencana, jarakPersen, rasioRisikoImbalan, teksInput } from '@/lib/rencanaHitung'
import { href } from '@/lib/router'
import type { Emiten, RencanaInvestasi } from '@/lib/types'

const JENIS = [{ value: 'INVESTASI', display_name: 'Investment plan (jangka panjang)' }, { value: 'TRADING', display_name: 'Trading plan (jangka pendek)' }]
const STATUS = [
  { value: 'RENCANA', display_name: 'Rencana (belum masuk)' }, { value: 'AKTIF', display_name: 'Aktif (sudah masuk)' },
  { value: 'SELESAI', display_name: 'Selesai' }, { value: 'BATAL', display_name: 'Dibatalkan' },
]

function FormRencana({ awal, onTutup }: { awal: RencanaInvestasi | null; onTutup: () => void }) {
  const skema = useSkema('rencana-investasi')
  const { simpan } = useSimpan('rencana-investasi')
  const jenisOpsi = skema.data?.jenis?.choices ?? JENIS
  const statusOpsi = skema.data?.status?.choices ?? STATUS
  const [pilih, setPilih] = useState<Emiten | null>(null)
  const [jenis, setJenis] = useState(awal?.jenis ?? 'INVESTASI')
  const [status, setStatus] = useState(awal?.status ?? 'RENCANA')
  const [zb, setZb] = useState(teksInput(awal?.zona_beli_bawah))
  const [za, setZa] = useState(teksInput(awal?.zona_beli_atas))
  const [cut, setCut] = useState(teksInput(awal?.harga_cut_loss))
  const [t1, setT1] = useState(teksInput(awal?.target_1))
  const [t2, setT2] = useState(teksInput(awal?.target_2))
  const [porsi, setPorsi] = useState(teksInput(awal?.alokasi_persen))
  const [horizon, setHorizon] = useState(awal?.horizon ?? '')
  const [alasan, setAlasan] = useState(awal?.alasan ?? '')
  const [keluar, setKeluar] = useState(awal?.kondisi_keluar ?? '')
  const [evaluasi, setEvaluasi] = useState(awal?.catatan_evaluasi ?? '')
  const [tinjau, setTinjau] = useState(awal?.tanggal_tinjau ?? '')
  const galat = simpan.error instanceof ApiError ? simpan.error : null

  const nZb = angkaInput(zb)
  const nZa = angkaInput(za)
  const nCut = angkaInput(cut)
  const nT1 = angkaInput(t1)
  const nT2 = angkaInput(t2)
  const nPorsi = angkaInput(porsi)
  const lokal = cekUrutanRencana(nZb, nZa, nCut, nT1, nT2)
  if (nPorsi !== null && (nPorsi < 0 || nPorsi > 100)) lokal.alokasi_persen = 'Porsi harus antara 0 dan 100%.'
  const masuk = nZb !== null && nZa !== null ? (nZb + nZa) / 2 : (nZb ?? nZa)
  const trading = jenis === 'TRADING'
  const lengkap = (awal !== null || pilih !== null) && Object.keys(lokal).length === 0

  function kirim(e: React.FormEvent) {
    e.preventDefault()
    if (!lengkap) return
    const data = {
      jenis, status, zona_beli_bawah: nZb, zona_beli_atas: nZa, harga_cut_loss: nCut, target_1: nT1, target_2: nT2,
      alokasi_persen: nPorsi, horizon, alasan, kondisi_keluar: keluar, catatan_evaluasi: evaluasi, tanggal_tinjau: tinjau || null,
    }
    simpan.mutate(awal ? { id: awal.id, data } : { data: { ...data, emiten: pilih?.id } }, { onSuccess: onTutup })
  }

  const g = (k: string) => lokal[k] ?? galat?.fields[k]
  return (
    <Card judul={awal ? `Ubah rencana ${awal.emiten_kode}` : 'Tambah trading plan / investment plan'}
      aksi={<button type="button" onClick={onTutup} aria-label="Tutup" className="text-slate-400 hover:text-slate-600"><X className="h-4 w-4" /></button>}>
      <form onSubmit={kirim} className="grid gap-3 md:grid-cols-4">
        <div className="md:col-span-4">
          {awal
            ? <div className="rounded-md border border-slate-200 bg-slate-50 px-3 py-1.5 text-sm"><b>{awal.emiten_kode}</b> <span className="text-slate-600">{awal.emiten_nama}</span></div>
            : <PilihEmiten nilai={pilih} onPilih={setPilih} galat={galat?.fields.emiten} />}
        </div>
        <Kolom label="Jenis rencana" className="md:col-span-2">
          <select className={INPUT} value={jenis} onChange={(e) => setJenis(e.target.value)}>
            {jenisOpsi.map((c) => <option key={String(c.value)} value={String(c.value)}>{c.display_name}</option>)}
          </select>
        </Kolom>
        <Kolom label="Status" className="md:col-span-2">
          <select className={INPUT} value={status} onChange={(e) => setStatus(e.target.value)}>
            {statusOpsi.map((c) => <option key={String(c.value)} value={String(c.value)}>{c.display_name}</option>)}
          </select>
        </Kolom>

        <Kolom label="Zona beli — bawah (Rp)" galat={g('zona_beli_bawah')}>
          <input className={INPUT} inputMode="decimal" value={zb} onChange={(e) => setZb(e.target.value)} />
        </Kolom>
        <Kolom label="Zona beli — atas (Rp)" galat={g('zona_beli_atas')}>
          <input className={INPUT} inputMode="decimal" value={za} onChange={(e) => setZa(e.target.value)} />
        </Kolom>
        <Kolom label="Cut loss (Rp)" galat={g('harga_cut_loss')}>
          <input className={INPUT} inputMode="decimal" value={cut} onChange={(e) => setCut(e.target.value)} />
        </Kolom>
        <Kolom label="Porsi dari portofolio (%)" galat={g('alokasi_persen')}>
          <input className={INPUT} inputMode="decimal" value={porsi} onChange={(e) => setPorsi(e.target.value)} placeholder="mis. 10" />
        </Kolom>
        <Kolom label="Target 1 (Rp)" galat={g('target_1')}>
          <input className={INPUT} inputMode="decimal" value={t1} onChange={(e) => setT1(e.target.value)} />
        </Kolom>
        <Kolom label="Target 2 (Rp)" galat={g('target_2')}>
          <input className={INPUT} inputMode="decimal" value={t2} onChange={(e) => setT2(e.target.value)} />
        </Kolom>
        <Kolom label="Jangka waktu" galat={g('horizon')}>
          <input className={INPUT} value={horizon} onChange={(e) => setHorizon(e.target.value)} placeholder={trading ? 'mis. 1–4 minggu' : 'mis. 3–5 tahun'} />
        </Kolom>
        <Kolom label="Tinjau ulang pada" galat={g('tanggal_tinjau')}>
          <input type="date" className={INPUT} value={tinjau} onChange={(e) => setTinjau(e.target.value)} />
        </Kolom>

        <div className="rounded bg-slate-50 px-3 py-2 text-sm md:col-span-4">
          Imbalan : risiko (Target 1, dari titik tengah zona beli):{' '}
          <b>{rasioRisikoImbalan(masuk, nCut, nT1) === null ? '—' : `${angka(rasioRisikoImbalan(masuk, nCut, nT1), 2)} : 1`}</b>
          {masuk !== null && nCut !== null && <> · risiko turun <b className="text-rose-600">{persen(jarakPersen(masuk, nCut), 1)}</b></>}
          {masuk !== null && nT1 !== null && <> · potensi Target 1 <b className="text-emerald-600">{persen(jarakPersen(masuk, nT1), 1)}</b></>}
          {masuk !== null && nT2 !== null && <> · Target 2 <b className="text-emerald-600">{persen(jarakPersen(masuk, nT2), 1)}</b></>}
        </div>

        <Kolom label={trading ? 'Setup / alasan masuk (pola, katalis, level kunci)' : 'Tesis investasi (mengapa bisnis ini layak dipegang)'} className="md:col-span-4" galat={galat?.fields.alasan}>
          <textarea className={INPUT} rows={3} value={alasan} onChange={(e) => setAlasan(e.target.value)} />
        </Kolom>
        <Kolom label="Kondisi keluar (selain cut loss/target): apa yang membuat Anda menjual?" className="md:col-span-2">
          <textarea className={INPUT} rows={3} value={keluar} onChange={(e) => setKeluar(e.target.value)}
            placeholder={trading ? 'mis. tembus support dengan volume besar, tidak bergerak 2 minggu' : 'mis. laba bersih turun 2 kuartal berturut-turut, DER > 2x, valuasi > nilai wajar'} />
        </Kolom>
        <Kolom label="Catatan evaluasi (pelajaran, hasil akhir)" className="md:col-span-2">
          <textarea className={INPUT} rows={3} value={evaluasi} onChange={(e) => setEvaluasi(e.target.value)} />
        </Kolom>

        <div className="flex items-center gap-2 md:col-span-4">
          <Button type="submit" disabled={!lengkap || simpan.isPending}>{simpan.isPending ? 'Menyimpan…' : 'Simpan'}</Button>
          <Button type="button" varian="abu" onClick={onTutup}>Batal</Button>
          {Object.keys(lokal).length > 0 && <span className="text-xs text-rose-600">Perbaiki isian yang ditandai dulu.</span>}
        </div>
        {simpan.error && Object.keys(galat?.fields ?? {}).length === 0 && <div className="md:col-span-4"><ErrorBox error={simpan.error} /></div>}
      </form>
    </Card>
  )
}

function Level({ label, nilai, sub, warna }: { label: string; nilai: string; sub?: string | null; warna?: string }) {
  return (
    <div>
      <div className="text-xs text-slate-500">{label}</div>
      <div className="font-semibold tabular-nums">{nilai}</div>
      {sub && <div className={`text-xs ${warna ?? ''}`}>{sub}</div>}
    </div>
  )
}

function Teks({ judul, isi }: { judul: string; isi: string }) {
  if (!isi.trim()) return null
  return (
    <div>
      <div className="text-xs font-medium text-slate-500">{judul}</div>
      <p className="whitespace-pre-line text-sm text-slate-700">{isi}</p>
    </div>
  )
}

function KartuRencana({ r, onUbah }: { r: RencanaInvestasi; onUbah: () => void }) {
  const { simpan, hapus } = useSimpan('rencana-investasi')
  const [konfirmasi, setKonfirmasi] = useState(false)
  const zona = r.zona_beli_bawah !== null || r.zona_beli_atas !== null
    ? (r.zona_beli_bawah === r.zona_beli_atas || r.zona_beli_atas === null ? angka(r.zona_beli_bawah, 0)
      : r.zona_beli_bawah === null ? angka(r.zona_beli_atas, 0) : `${angka(r.zona_beli_bawah, 0)} – ${angka(r.zona_beli_atas, 0)}`)
    : '—'
  const berjalan = r.status === 'RENCANA' || r.status === 'AKTIF'
  const lewatTinjau = berjalan && r.tanggal_tinjau !== null && r.tanggal_tinjau < new Date().toISOString().slice(0, 10)
  return (
    <section className="rounded-lg border border-slate-200 bg-white shadow-sm">
      <header className="flex flex-wrap items-center justify-between gap-2 border-b border-slate-100 px-4 py-2.5">
        <div className="flex flex-wrap items-center gap-2">
          <a href={href(`/emiten/${r.emiten_kode}`)} className="font-semibold text-sky-700 hover:underline">{r.emiten_kode}</a>
          <span className="text-sm text-slate-500">{r.emiten_nama}</span>
          <Badge warna={r.jenis === 'TRADING' ? 'kuning' : 'biru'}>{r.jenis_display}</Badge>
          <BadgePeringatan tingkat={r.peringatan_tingkat} teks={r.peringatan} />
          {r.posisi_lot !== null && <Badge warna="hijau">Dimiliki {angka(r.posisi_lot, 0)} lot</Badge>}
        </div>
        <div className="flex items-center gap-2">
          <select value={r.status} disabled={simpan.isPending} aria-label={`Status rencana ${r.emiten_kode}`}
            onChange={(e) => simpan.mutate({ id: r.id, data: { status: e.target.value } })}
            className="rounded border border-slate-300 px-1 py-0.5 text-sm">
            {STATUS.map((c) => <option key={c.value} value={c.value}>{c.display_name}</option>)}
          </select>
          {konfirmasi ? (
            <span className="inline-flex items-center gap-2 text-xs">
              <span className="text-slate-600">Hapus rencana?</span>
              <Button varian="bahaya" className="!px-2 !py-0.5 text-xs" disabled={hapus.isPending}
                onClick={() => hapus.mutate(r.id, { onSettled: () => setKonfirmasi(false) })}>Ya, hapus</Button>
              <Button varian="abu" className="!px-2 !py-0.5 text-xs" onClick={() => setKonfirmasi(false)}>Batal</Button>
            </span>
          ) : (
            <>
              <button type="button" title="Ubah rencana" aria-label={`Ubah rencana ${r.emiten_kode}`} className="rounded p-1 text-slate-400 hover:bg-sky-50 hover:text-sky-700" onClick={onUbah}><Pencil className="h-4 w-4" /></button>
              <button type="button" title="Hapus rencana" aria-label={`Hapus rencana ${r.emiten_kode}`} className="rounded p-1 text-slate-400 hover:bg-rose-50 hover:text-rose-600" onClick={() => setKonfirmasi(true)}><Trash2 className="h-4 w-4" /></button>
            </>
          )}
        </div>
      </header>
      <div className="space-y-3 p-4">
        {(simpan.error || hapus.error) && <ErrorBox error={simpan.error ?? hapus.error} />}
        <div className="grid grid-cols-2 gap-x-6 gap-y-3 sm:grid-cols-4 lg:grid-cols-7">
          <Level label="Harga sekarang" nilai={angka(r.harga_terakhir, 0)} />
          <Level label="Zona beli" nilai={zona} />
          <Level label="Cut loss" nilai={angka(r.harga_cut_loss, 0)} sub={r.jarak_cut_loss_persen === null ? null : r.jarak_cut_loss_persen >= 0 ? `${persen(r.jarak_cut_loss_persen, 1)} di bawah harga` : `harga sudah ${persen(-r.jarak_cut_loss_persen, 1)} di bawah cut loss`} warna={r.jarak_cut_loss_persen !== null && r.jarak_cut_loss_persen < 0 ? 'text-rose-600' : 'text-slate-500'} />
          <Level label="Target 1" nilai={angka(r.target_1, 0)} sub={r.potensi_target_1_persen === null ? null : persen(r.potensi_target_1_persen, 1)} warna={warnaTanda(r.potensi_target_1_persen)} />
          <Level label="Target 2" nilai={angka(r.target_2, 0)} sub={r.potensi_target_2_persen === null ? null : persen(r.potensi_target_2_persen, 1)} warna={warnaTanda(r.potensi_target_2_persen)} />
          <Level label="Imbalan : risiko" nilai={r.rasio_risiko_imbalan === null ? '—' : `${angka(r.rasio_risiko_imbalan, 1)} : 1`} sub={r.harga_masuk_acuan === null ? null : `dari ${angka(r.harga_masuk_acuan, 0)}`} />
          <Level label="Porsi portofolio" nilai={r.alokasi_persen === null ? '—' : `${angka(r.alokasi_persen, 0)}%`} sub={r.horizon || null} />
        </div>
        <div className="grid gap-3 md:grid-cols-3">
          <Teks judul={r.jenis === 'TRADING' ? 'Setup / alasan masuk' : 'Tesis investasi'} isi={r.alasan} />
          <Teks judul="Kondisi keluar" isi={r.kondisi_keluar} />
          <Teks judul="Catatan evaluasi" isi={r.catatan_evaluasi} />
        </div>
        <div className="flex flex-wrap gap-x-4 text-xs text-slate-500">
          <span>Dibuat {tanggal(r.tanggal_dibuat)}</span>
          {r.tanggal_tinjau && <span className={lewatTinjau ? 'font-medium text-rose-600' : ''}>Tinjau ulang {tanggal(r.tanggal_tinjau)}{lewatTinjau ? ' (terlewat)' : ''}</span>}
        </div>
      </div>
    </section>
  )
}

type Saring = 'berjalan' | 'SELESAI' | 'BATAL' | 'semua'

/** Trading plan & investment plan per emiten: zona beli, cut loss, target, porsi, kondisi keluar, dan jadwal tinjau. */
export default function RencanaPanel() {
  const q = useDaftar<RencanaInvestasi>('rencana-investasi')
  const [form, setForm] = useState<'baru' | RencanaInvestasi | null>(null)
  const [saring, setSaring] = useState<Saring>('berjalan')
  const opsi: { id: Saring; teks: string }[] = [
    { id: 'berjalan', teks: 'Berjalan' }, { id: 'SELESAI', teks: 'Selesai' }, { id: 'BATAL', teks: 'Dibatalkan' }, { id: 'semua', teks: 'Semua' },
  ]
  return (
    <section>
      <Judul aksi={form === null && <Button onClick={() => setForm('baru')}><Plus className="h-4 w-4" /> Tambah rencana</Button>}>Trading plan &amp; investment plan</Judul>
      {form !== null && (
        <div className="mb-4">
          <FormRencana key={form === 'baru' ? 'baru' : form.id} awal={form === 'baru' ? null : form} onTutup={() => setForm(null)} />
        </div>
      )}
      {q.isPending ? <Spinner /> : q.error ? <ErrorBox error={q.error} /> : (
        <RencanaDaftar rows={q.data ?? []} saring={saring} setSaring={setSaring} opsi={opsi} onUbah={setForm} />
      )}
    </section>
  )
}

function RencanaDaftar({ rows, saring, setSaring, opsi, onUbah }: {
  rows: RencanaInvestasi[]; saring: Saring; setSaring: (s: Saring) => void; opsi: { id: Saring; teks: string }[]; onUbah: (r: RencanaInvestasi) => void
}) {
  const tampil = rows.filter((r) => saring === 'semua' || (saring === 'berjalan' ? r.status === 'RENCANA' || r.status === 'AKTIF' : r.status === saring))
    .sort((a, b) => (a.status === b.status ? a.emiten_kode.localeCompare(b.emiten_kode) : a.status === 'AKTIF' ? -1 : b.status === 'AKTIF' ? 1 : 0))
  if (rows.length === 0) {
    return <Empty teks="Belum ada rencana. Klik “Tambah rencana” untuk menuliskan zona beli, cut loss, target, dan kondisi keluar sebelum membeli." />
  }
  return (
    <div className="space-y-3">
      <div className="flex flex-wrap gap-1.5">
        {opsi.map((o) => (
          <button key={o.id} type="button" onClick={() => setSaring(o.id)}
            className={`rounded-full border px-3 py-0.5 text-xs ${saring === o.id ? 'border-sky-600 bg-sky-600 text-white' : 'border-slate-300 bg-white text-slate-600 hover:bg-slate-50'}`}>
            {o.teks} ({rows.filter((r) => o.id === 'semua' || (o.id === 'berjalan' ? r.status === 'RENCANA' || r.status === 'AKTIF' : r.status === o.id)).length})
          </button>
        ))}
      </div>
      {tampil.length === 0 ? <Empty teks="Tidak ada rencana pada kelompok ini." /> : tampil.map((r) => <KartuRencana key={r.id} r={r} onUbah={() => onUbah(r)} />)}
    </div>
  )
}
