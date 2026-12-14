import { useState } from 'react'
import { Pencil, Plus, Trash2 } from 'lucide-react'
import { useDaftar, useSimpan } from '@/hooks/useApi'
import ResourceForm from '@/components/ResourceForm'
import { Badge, Button, Card, ErrorBox, Muat } from '@/components/ui'
import { angka } from '@/lib/format'

interface Laporan { id: number; tahun: number; periode: string; mata_uang: string }
interface Rincian {
  id: number; item_yg_dibreakdown: string; item_yg_dibreakdown_display: string; kategori: string; kategori_display: string
  nama_item: string; nominal: string | null; kode_mata_uang: string | null; negara: string | null
  kuantitas: string | null; kuantitas_satuan: string | null
}

const URUT: Record<string, number> = { Q1: 1, Q2: 2, Q3: 3, Q4: 4 }
export const ID_EDITOR_RINCIAN = 'editor-rincian'

/** Gulir ke editor rincian di halaman yang sama (pengganti tautan ke Data Manual). */
export function keEditorRincian() {
  document.getElementById(ID_EDITOR_RINCIAN)?.scrollIntoView({ behavior: 'smooth', block: 'start' })
}

/** Isi/ubah rincian (segmen, wilayah, mata uang) satu laporan langsung dari tab Segmen & kurs. */
export default function RincianEditor({ kode, laporanId }: { kode: string; laporanId?: number | null }) {
  const lap = useDaftar<Laporan>('laporan-keuangan', { emiten_kode: kode })
  const daftarLap = [...(lap.data ?? [])].sort((a, b) => b.tahun - a.tahun || (URUT[b.periode] ?? 0) - (URUT[a.periode] ?? 0))
  const [pilih, setPilih] = useState<number | null>(null)
  const idLap = pilih ?? laporanId ?? daftarLap[0]?.id ?? null
  const lapAktif = daftarLap.find((l) => l.id === idLap)
  const q = useDaftar<Rincian>('breakdown', { laporan_keuangan: idLap }, idLap !== null)
  const { hapus } = useSimpan('breakdown')
  const [edit, setEdit] = useState<null | 'baru' | number>(null)
  const tutup = () => setEdit(null)

  return (
    <div id={ID_EDITOR_RINCIAN} className="scroll-mt-4">
      <Card judul="Isi / ubah rincian laporan" aksi={idLap !== null && edit === null && (
        <Button className="!px-2 !py-1 !text-xs" onClick={() => setEdit('baru')}><Plus className="h-3.5 w-3.5" /> Tambah baris</Button>
      )}>
        {lap.isPending ? null : daftarLap.length === 0 ? (
          <p className="text-sm text-slate-500">Belum ada laporan keuangan untuk {kode}. Impor laporan lebih dulu (menu Impor Data).</p>
        ) : (
          <div className="space-y-3">
            <div className="flex flex-wrap items-center gap-2 text-sm text-slate-600">
              Laporan
              <select className="rounded border border-slate-300 px-2 py-1 text-sm" value={idLap ?? ''}
                onChange={(e) => { setPilih(Number(e.target.value)); setEdit(null) }}>
                {daftarLap.map((l) => <option key={l.id} value={l.id}>{l.periode} {l.tahun} ({l.mata_uang})</option>)}
              </select>
              <span className="text-xs text-slate-400">Nominal dalam mata uang & satuan laporan itu. Untuk eksposur kurs: kategori “Berdasarkan Mata Uang”, nama USD/IDR.</span>
            </div>
            {edit !== null && (
              <div className="rounded-md border border-sky-200 bg-sky-50/40 p-3">
                <ResourceForm key={String(edit)} kunci="breakdown" idData={edit === 'baru' ? null : edit} emitenKode={kode}
                  awal={idLap !== null ? { laporan_keuangan: String(idLap) } : undefined} onSelesai={tutup} onBatal={tutup} />
              </div>
            )}
            <Muat q={q} kosong={`Belum ada rincian untuk ${lapAktif ? `${lapAktif.periode} ${lapAktif.tahun}` : 'laporan ini'}. Klik Tambah baris.`}>
              {(rows) => (
                <div className="overflow-x-auto">
                  <table className="w-full text-sm">
                    <thead>
                      <tr className="text-left text-xs uppercase text-slate-500">
                        <th className="px-2 py-1">Pos</th><th className="px-2 py-1">Dirinci menurut</th><th className="px-2 py-1">Nama</th>
                        <th className="px-2 py-1 text-right">Nominal</th><th className="px-2 py-1">Mata uang</th><th className="px-2 py-1">Negara</th><th />
                      </tr>
                    </thead>
                    <tbody>
                      {[...rows].sort((a, b) => a.item_yg_dibreakdown.localeCompare(b.item_yg_dibreakdown) || a.kategori.localeCompare(b.kategori)).map((r) => (
                        <tr key={r.id} className="border-t border-slate-100">
                          <td className="px-2 py-1.5"><Badge>{r.item_yg_dibreakdown_display.replace(/\s*\(.*\)$/, '')}</Badge></td>
                          <td className="px-2 py-1.5 text-slate-600">{r.kategori_display.replace(/^Berdasarkan /, '')}</td>
                          <td className="px-2 py-1.5 font-medium">{r.nama_item}</td>
                          <td className="px-2 py-1.5 text-right tabular-nums">{angka(r.nominal, 2)}</td>
                          <td className="px-2 py-1.5">{r.kode_mata_uang || '—'}</td>
                          <td className="px-2 py-1.5">{r.negara || '—'}</td>
                          <td className="whitespace-nowrap px-2 py-1.5 text-right">
                            <button type="button" onClick={() => setEdit(r.id)} className="mr-2 text-slate-500 hover:text-sky-700" title="Ubah"><Pencil className="h-4 w-4" /></button>
                            <button type="button" disabled={hapus.isPending} title="Hapus" className="text-slate-500 hover:text-rose-600"
                              onClick={() => { if (window.confirm(`Hapus baris "${r.nama_item}"?`)) hapus.mutate(r.id) }}><Trash2 className="h-4 w-4" /></button>
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}
            </Muat>
            {hapus.error != null && <ErrorBox error={hapus.error} />}
          </div>
        )}
      </Card>
    </div>
  )
}
