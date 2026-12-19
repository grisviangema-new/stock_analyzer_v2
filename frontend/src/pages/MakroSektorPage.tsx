import { useState } from 'react'
import { Pencil, Plus, Trash2 } from 'lucide-react'
import { useDaftar, useSimpan } from '@/hooks/useApi'
import { Badge, Button, Card, ErrorBox, Judul, KodeEmiten, Muat, Tabs } from '@/components/ui'
import { FormAnalisisSektor, FormPeristiwaMakro, kelompokSektor, useOpsiSektor } from '@/components/FormMakroSektor'
import IndikatorMakroPanel from '@/pages/IndikatorMakroPanel'
import { tanggal } from '@/lib/format'
import { useTabUrl } from '@/lib/router'
import type { KlasifikasiDetail, Makro, Sektor } from '@/lib/types'
import DokumenRisetPanel from '@/components/DokumenRisetPanel'

type Mode = 'daftar' | 'baru' | number

/** Tombol tambah + formulir tambah/ubah untuk satu daftar; anak = isi daftar bila mode 'daftar'. */
function Kelola({ namaBaru, judulForm, mode, setMode, form, children }: {
  namaBaru: string; judulForm: string; mode: Mode; setMode: (m: Mode) => void; form: React.ReactNode; children: React.ReactNode
}) {
  if (mode !== 'daftar') {
    return <Card judul={mode === 'baru' ? `Tambah ${judulForm}` : `Ubah ${judulForm}`}>{form}</Card>
  }
  return (
    <div className="space-y-3">
      <div className="flex justify-end"><Button onClick={() => setMode('baru')}><Plus className="h-4 w-4" /> {namaBaru}</Button></div>
      {children}
    </div>
  )
}

function Aksi({ kunci, id, nama, onUbah }: { kunci: string; id: number; nama: string; onUbah: () => void }) {
  const { hapus } = useSimpan(kunci)
  return (
    <div className="flex items-center gap-1">
      <Button varian="abu" className="!px-2 !py-1 !text-xs" onClick={onUbah}><Pencil className="h-3.5 w-3.5" /> Ubah</Button>
      <Button varian="bahaya" className="!px-2 !py-1 !text-xs" disabled={hapus.isPending}
        onClick={() => { if (window.confirm(`Hapus "${nama}"?`)) hapus.mutate(id) }}><Trash2 className="h-3.5 w-3.5" /> Hapus</Button>
      {hapus.error && <ErrorBox error={hapus.error} />}
    </div>
  )
}

/** Sektor terdampak diringkas per sektor / sub-sektor, dengan label diuntungkan / dirugikan. */
function BarisSektor({ judul, daftar, warna, opsi }: {
  judul: string; daftar: KlasifikasiDetail[]; warna: 'hijau' | 'merah'; opsi: KlasifikasiDetail[]
}) {
  if (!daftar.length) return null
  const perId = new Map(daftar.map((k) => [k.id, k]))
  const grup = kelompokSektor(daftar.map((k) => k.id), perId, opsi)
  return (
    <div className="flex flex-wrap items-center gap-1.5">
      <span className="text-xs font-medium text-slate-500">{judul}:</span>
      {grup.map(([label]) => <Badge key={label} warna={warna}>{label}</Badge>)}
    </div>
  )
}

const WARNA_DAMPAK = { HIGH: 'merah', MEDIUM: 'kuning', LOW: 'abu' } as const

function DaftarMakro() {
  const [mode, setMode] = useState<Mode>('daftar')
  const q = useDaftar<Makro>('makro', { ordering: '-tanggal_peristiwa' })
  const { opsi } = useOpsiSektor()
  const rekaman = typeof mode === 'number' ? (q.data ?? []).find((m) => m.id === mode) ?? null : null
  const tutup = () => setMode('daftar')
  return (
    <Kelola namaBaru="Tambah peristiwa makro" judulForm="peristiwa makro" mode={mode} setMode={setMode}
      form={<FormPeristiwaMakro key={String(mode)} rekaman={rekaman} onSelesai={tutup} onBatal={tutup} />}>
    <Muat q={q} kosong="Belum ada peristiwa makro. Klik Tambah peristiwa makro.">
      {(rows) => (
        <div className="space-y-3">
          {rows.map((m) => (
            <Card key={m.id} aksi={<Aksi kunci="makro" id={m.id} nama={m.judul_peristiwa} onUbah={() => setMode(m.id)} />}
              judul={<span className="flex flex-wrap items-center gap-2">
                <span className="text-base text-slate-800">{m.judul_peristiwa}</span>
                <Badge warna={WARNA_DAMPAK[m.tingkat_dampak as keyof typeof WARNA_DAMPAK] ?? 'abu'}>Dampak {m.tingkat_dampak_display}</Badge>
                {m.status !== 'AKTIF' && <Badge>{m.status_display}</Badge>}
              </span>}>
              <div className="text-xs text-slate-500">
                {tanggal(m.tanggal_peristiwa)} · {m.kategori_display} · {m.horizon_waktu_display}
                {m.url_sumber && <> · <a href={m.url_sumber} target="_blank" rel="noreferrer" className="text-sky-700 hover:underline">sumber</a></>}
              </div>
              {m.narasi_utama && <p className="mt-2 whitespace-pre-line text-sm text-slate-700">{m.narasi_utama}</p>}
              {(m.dampak_level_1 || m.dampak_level_2 || m.dampak_level_3) && (
                <div className="mt-3 grid gap-2 md:grid-cols-3">
                  {([['Global / makro', m.dampak_level_1], ['Pasar Indonesia', m.dampak_level_2], ['Bisnis / sektor', m.dampak_level_3]] as const).map(([j, isi], i) => isi ? (
                    <div key={j} className="rounded-md bg-slate-50 p-2">
                      <div className="text-xs font-semibold text-slate-500">{i + 1}. {j}</div>
                      <p className="whitespace-pre-line text-sm text-slate-700">{isi}</p>
                    </div>
                  ) : null)}
                </div>
              )}
              {(m.sektor_diuntungkan_detail?.length > 0 || m.sektor_dirugikan_detail?.length > 0 || m.emiten_terkait_kode.length > 0) && (
                <div className="mt-3 space-y-1.5 text-sm">
                  <BarisSektor judul="Diuntungkan" daftar={m.sektor_diuntungkan_detail ?? []} warna="hijau" opsi={opsi} />
                  <BarisSektor judul="Dirugikan" daftar={m.sektor_dirugikan_detail ?? []} warna="merah" opsi={opsi} />
                  {m.emiten_terkait_kode.length > 0 && (
                    <div className="flex flex-wrap items-center gap-1.5">
                      <span className="text-xs font-medium text-slate-500">Emiten:</span>
                      {m.emiten_terkait_kode.map((k) => <KodeEmiten key={k} k={k} />)}
                    </div>
                  )}
                </div>
              )}
            </Card>
          ))}
        </div>
      )}
    </Muat>
    </Kelola>
  )
}

const WARNA_OUTLOOK = { OVERWEIGHT: 'hijau', NEUTRAL: 'abu', UNDERWEIGHT: 'merah' } as const

/** Katalis ditulis satu poin per baris; tampil sebagai daftar berpoin. */
function Poin({ judul, isi, warna }: { judul: string; isi: string; warna: string }) {
  const baris = isi.split('\n').map((x) => x.replace(/^\s*[-•*]\s*/, '').trim()).filter(Boolean)
  if (baris.length === 0) return null
  return (
    <div>
      <div className={`text-xs font-semibold ${warna}`}>{judul}</div>
      <ul className="ml-4 list-disc text-sm text-slate-700">{baris.map((b, i) => <li key={i}>{b}</li>)}</ul>
    </div>
  )
}

function DaftarSektor() {
  const [mode, setMode] = useState<Mode>('daftar')
  const q = useDaftar<Sektor>('sektor', { ordering: '-tanggal_analisis' })
  const rekaman = typeof mode === 'number' ? (q.data ?? []).find((s) => s.id === mode) ?? null : null
  const tutup = () => setMode('daftar')
  return (
    <Kelola namaBaru="Tambah analisis sektor" judulForm="analisis sektor" mode={mode} setMode={setMode}
      form={<FormAnalisisSektor key={String(mode)} rekaman={rekaman} onSelesai={tutup} onBatal={tutup} />}>
    <Muat q={q} kosong="Belum ada analisis sektor. Klik Tambah analisis sektor.">
      {(rows) => (
        <div className="space-y-3">
          {rows.map((s) => (
            <Card key={s.id} aksi={<Aksi kunci="sektor" id={s.id} nama={s.nama_sektor} onUbah={() => setMode(s.id)} />}
              judul={<span className="flex flex-wrap items-center gap-2">
                <span className="text-base text-slate-800">{s.nama_sektor}</span>
                <Badge warna={WARNA_OUTLOOK[s.outlook as keyof typeof WARNA_OUTLOOK] ?? 'abu'}>{s.outlook_display}</Badge>
                <Badge warna="biru">{s.fase_siklus_display.replace(/\s*\(.*\)$/, '')}</Badge>
              </span>}>
              <div className="text-xs text-slate-500">
                {tanggal(s.tanggal_analisis)}{s.peristiwa_makro_judul.length > 0 && <> · terkait: {s.peristiwa_makro_judul.join(', ')}</>}
              </div>
              {s.kesimpulan && <p className="mt-2 whitespace-pre-line text-sm text-slate-800">{s.kesimpulan}</p>}
              {(s.katalis_positif || s.katalis_negatif) && (
                <div className="mt-3 grid gap-3 md:grid-cols-2">
                  <Poin judul="Pendorong" isi={s.katalis_positif} warna="text-emerald-700" />
                  <Poin judul="Penghambat" isi={s.katalis_negatif} warna="text-rose-700" />
                </div>
              )}
              {s.top_picks_kode.length > 0 && (
                <div className="mt-3 flex flex-wrap gap-2 text-sm">
                  <span className="text-slate-500">Top picks:</span>
                  {s.top_picks_kode.map((k) => <KodeEmiten key={k} k={k} />)}
                </div>
              )}
            </Card>
          ))}
        </div>
      )}
    </Muat>
    </Kelola>
  )
}

export default function MakroSektorPage() {
  const [tab, setTab] = useTabUrl('tab', 'indikator', ['indikator', 'makro', 'sektor', 'dokumen'] as const)
  return (
    <div>
      <Judul sub="Pantau indikator ekonomi, catat peristiwa makro, dan nilai prospek tiap sektor.">Makro & Sektor</Judul>
      <Tabs tabs={[{ id: 'indikator', label: 'Indikator (yield, kurs, komoditas)' }, { id: 'makro', label: 'Peristiwa makro' }, { id: 'sektor', label: 'Analisis sektor' }, { id: 'dokumen', label: 'Dokumen riset' }]} aktif={tab} onPilih={setTab} />
      <div className="pt-4">{tab === 'indikator' ? <IndikatorMakroPanel /> : tab === 'makro' ? <DaftarMakro /> : tab === 'sektor' ? <DaftarSektor /> : <DokumenRisetPanel />}</div>
    </div>
  )
}
