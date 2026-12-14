import { useState } from 'react'
import { Pencil, Plus, Trash2 } from 'lucide-react'
import { useDaftar, useSimpan } from '@/hooks/useApi'
import { Badge, Button, Card, ErrorBox, Judul, Muat, Tabs } from '@/components/ui'
import ResourceForm from '@/components/ResourceForm'
import IndikatorMakroPanel from '@/pages/IndikatorMakroPanel'
import { tanggal } from '@/lib/format'
import { href } from '@/lib/router'
import type { Makro, Sektor } from '@/lib/types'

const Teks = ({ judul, isi }: { judul: string; isi: string }) =>
  isi ? (
    <div className="mt-2">
      <div className="text-xs font-semibold uppercase text-slate-500">{judul}</div>
      <p className="whitespace-pre-line text-sm text-slate-700">{isi}</p>
    </div>
  ) : null

type Mode = 'daftar' | 'baru' | number

/** Tombol tambah + formulir tambah/ubah untuk satu daftar; anak = isi daftar bila mode 'daftar'. */
function Kelola({ kunci, namaBaru, judulForm, mode, setMode, children }: {
  kunci: string; namaBaru: string; judulForm: string; mode: Mode; setMode: (m: Mode) => void; children: React.ReactNode
}) {
  if (mode !== 'daftar') {
    return (
      <Card judul={mode === 'baru' ? `Tambah ${judulForm}` : `Ubah ${judulForm}`}>
        <ResourceForm kunci={kunci} idData={mode === 'baru' ? null : mode}
          onSelesai={() => setMode('daftar')} onBatal={() => setMode('daftar')} />
      </Card>
    )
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

function DaftarMakro() {
  const [mode, setMode] = useState<Mode>('daftar')
  const q = useDaftar<Makro>('makro', { ordering: '-tanggal_peristiwa' })
  return (
    <Kelola kunci="makro" namaBaru="Tambah peristiwa makro" judulForm="peristiwa makro" mode={mode} setMode={setMode}>
    <Muat q={q} kosong="Belum ada peristiwa makro. Klik Tambah peristiwa makro.">
      {(rows) => (
        <div className="space-y-3">
          {rows.map((m) => (
            <Card key={m.id} aksi={<Aksi kunci="makro" id={m.id} nama={m.judul_peristiwa} onUbah={() => setMode(m.id)} />}>
              <div className="flex flex-wrap items-center gap-2">
                <h3 className="font-semibold">{m.judul_peristiwa}</h3>
                <Badge>{m.kategori_display}</Badge>
                <Badge warna="kuning">{m.status_display}</Badge>
                <Badge warna="merah">Dampak {m.tingkat_dampak_display}</Badge>
              </div>
              <div className="text-xs text-slate-500">{tanggal(m.tanggal_peristiwa)}</div>
              <Teks judul="Narasi" isi={m.narasi_utama} />
              <Teks judul="Dampak level 1" isi={m.dampak_level_1} />
              <Teks judul="Dampak level 2" isi={m.dampak_level_2} />
              <Teks judul="Dampak level 3" isi={m.dampak_level_3} />
              {m.emiten_terkait_kode.length > 0 && (
                <div className="mt-2 flex flex-wrap gap-2 text-sm">
                  {m.emiten_terkait_kode.map((k) => (
                    <a key={k} href={href(`/emiten/${k}`)} className="text-sky-700 hover:underline">{k}</a>
                  ))}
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

function DaftarSektor() {
  const [mode, setMode] = useState<Mode>('daftar')
  const q = useDaftar<Sektor>('sektor', { ordering: '-tanggal_analisis' })
  return (
    <Kelola kunci="sektor" namaBaru="Tambah analisis sektor" judulForm="analisis sektor" mode={mode} setMode={setMode}>
    <Muat q={q} kosong="Belum ada analisis sektor. Klik Tambah analisis sektor.">
      {(rows) => (
        <div className="space-y-3">
          {rows.map((s) => (
            <Card key={s.id} aksi={<Aksi kunci="sektor" id={s.id} nama={s.nama_sektor} onUbah={() => setMode(s.id)} />}>
              <div className="flex flex-wrap items-center gap-2">
                <h3 className="font-semibold">{s.nama_sektor}</h3>
                <Badge>{s.fase_siklus_display}</Badge>
                <Badge warna="hijau">Outlook {s.outlook_display}</Badge>
              </div>
              <div className="text-xs text-slate-500">
                {tanggal(s.tanggal_analisis)}{s.peristiwa_makro_judul && <> · terkait: {s.peristiwa_makro_judul}</>}
              </div>
              <Teks judul="Katalis positif" isi={s.katalis_positif} />
              <Teks judul="Katalis negatif" isi={s.katalis_negatif} />
              <Teks judul="Kesimpulan" isi={s.kesimpulan} />
              {s.top_picks_kode.length > 0 && (
                <div className="mt-2 flex flex-wrap gap-2 text-sm">
                  <span className="text-slate-500">Top picks:</span>
                  {s.top_picks_kode.map((k) => (
                    <a key={k} href={href(`/emiten/${k}`)} className="font-semibold text-sky-700 hover:underline">{k}</a>
                  ))}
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
  const [tab, setTab] = useState<'indikator' | 'makro' | 'sektor'>('indikator')
  return (
    <div>
      <Judul>Makro & Sektor</Judul>
      <Tabs tabs={[{ id: 'indikator', label: 'Indikator (yield, kurs, komoditas)' }, { id: 'makro', label: 'Peristiwa makro' }, { id: 'sektor', label: 'Analisis sektor' }]} aktif={tab} onPilih={setTab} />
      <div className="pt-4">{tab === 'indikator' ? <IndikatorMakroPanel /> : tab === 'makro' ? <DaftarMakro /> : <DaftarSektor />}</div>
    </div>
  )
}
