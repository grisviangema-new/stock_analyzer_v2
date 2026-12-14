import { useState } from 'react'
import { Check, Pencil, Plus, Trash2 } from 'lucide-react'
import { useDaftar, useSimpan } from '@/hooks/useApi'
import { Badge, Button, Card, ErrorBox, Muat, Petunjuk, Spinner } from '@/components/ui'
import ResourceForm from '@/components/ResourceForm'

interface Induk {
  id: number
  tahun: number
  periode: string
  periode_display: string
  mata_uang: string
  skala: number
  skala_display: string
  is_konsolidasi: boolean
  sudah_diaudit: boolean
  tanggal_rilis: string | null
}
interface Bagian { kunci: string; label: string }

/** Tabel isi laporan per tipe emiten (sama dengan Data Manual, tetapi langsung dari halaman emiten). */
const BAGIAN: Record<string, Bagian[]> = {
  STANDAR: [
    { kunci: 'laba-rugi', label: 'Laba rugi' },
    { kunci: 'neraca', label: 'Neraca' },
    { kunci: 'arus-kas', label: 'Arus kas' },
  ],
  PERBANKAN: [{ kunci: 'laporan-perbankan', label: 'Laporan perbankan' }],
  ASURANSI: [{ kunci: 'laporan-asuransi', label: 'Laporan asuransi' }],
  PEMBIAYAAN: [{ kunci: 'laporan-pembiayaan', label: 'Laporan pembiayaan' }],
  RINGKASAN: [{ kunci: 'ringkasan-keuangan', label: 'Ringkasan keuangan' }],
}
const URUT = ['Q1', 'Q2', 'Q3', 'Q4']

type Mode = 'daftar' | { induk: number | null; awal?: Record<string, string> } | { laporan: Induk; bagian: Bagian }

/** Chip satu bagian laporan: sudah terisi (✓) atau belum; klik untuk mengisi / mengubah. */
function Chip({ bagian, laporanId, emiten, onKlik }: { bagian: Bagian; laporanId: number; emiten: string; onKlik: () => void }) {
  const q = useDaftar<{ laporan_keuangan: number }>(bagian.kunci, { emiten_kode: emiten })
  const ada = (q.data ?? []).some((r) => r.laporan_keuangan === laporanId)
  return (
    <Button varian="abu" onClick={onKlik} disabled={q.isPending}>
      {ada ? <Check className="h-4 w-4 text-emerald-600" /> : <Plus className="h-4 w-4" />} {bagian.label}{ada ? '' : ' (belum)'}
    </Button>
  )
}

/** Formulir satu bagian: ubah bila sudah ada, tambah (tertaut ke laporan induk) bila belum. */
function FormBagian({ laporan, bagian, emiten, onSelesai }: { laporan: Induk; bagian: Bagian; emiten: string; onSelesai: () => void }) {
  const q = useDaftar<{ id: number }>(bagian.kunci, { emiten_kode: emiten, tahun: laporan.tahun, periode: laporan.periode })
  if (q.isPending) return <Spinner />
  if (q.error) return <ErrorBox error={q.error} />
  const ada = q.data?.[0]
  return (
    <ResourceForm kunci={bagian.kunci} idData={ada ? ada.id : null} awal={{ laporan_keuangan: String(laporan.id) }} emitenKode={emiten}
      onSelesai={onSelesai} onBatal={onSelesai} />
  )
}

function awalBerikut(rows: Induk[], emitenId: number): Record<string, string> {
  const urut = [...rows].sort((a, b) => b.tahun - a.tahun || URUT.indexOf(b.periode) - URUT.indexOf(a.periode))
  const t = urut[0]
  const dasar: Record<string, string> = { emiten: String(emitenId) }
  if (!t) return dasar
  const i = URUT.indexOf(t.periode)
  const tahun = i === 3 ? t.tahun + 1 : t.tahun
  const periode = URUT[(i + 1) % 4]
  const bulan = (URUT.indexOf(periode) + 1) * 3
  return {
    ...dasar, tahun: String(tahun), periode, mata_uang: t.mata_uang, skala: String(t.skala),
    periode_laporan: new Date(Date.UTC(tahun, bulan, 0)).toISOString().slice(0, 10),
  }
}

export default function KelolaLaporan({ kode, emitenId, tipe }: { kode: string; emitenId: number; tipe: string }) {
  const q = useDaftar<Induk>('laporan-keuangan', { emiten_kode: kode })
  const { hapus } = useSimpan('laporan-keuangan')
  const [mode, setMode] = useState<Mode>('daftar')
  const bagian = BAGIAN[tipe] ?? BAGIAN.STANDAR
  const kembali = () => setMode('daftar')

  if (mode !== 'daftar') {
    if ('bagian' in mode) {
      const l = mode.laporan
      return (
        <Card judul={`${mode.bagian.label} — ${kode} ${l.tahun} ${l.periode}`}>
          <FormBagian laporan={l} bagian={mode.bagian} emiten={kode} onSelesai={kembali} />
        </Card>
      )
    }
    return (
      <Card judul={mode.induk === null ? `Tambah laporan baru — ${kode}` : `Ubah laporan — ${kode}`}>
        <ResourceForm kunci="laporan-keuangan" idData={mode.induk} awal={mode.awal} emitenKode={kode} onSelesai={kembali} onBatal={kembali} />
      </Card>
    )
  }

  return (
    <div className="space-y-4">
      <Petunjuk>
        Tambahkan laporan terbaru dalam dua langkah: (1) buat laporan induk (tahun, periode, mata uang, skala), lalu (2) isi
        bagian angkanya lewat tombol di tiap baris. Tombol bertanda centang sudah terisi dan bisa diubah. Laporan sektoral
        dan segmen diisi di sub-tab masing-masing, atau diimpor dari file IDX.
      </Petunjuk>
      <Muat q={q} kosong="Belum ada laporan untuk emiten ini. Klik Tambah laporan, atau impor file IDX / Cheat Sheet.">
        {(rows) => (
          <Card judul={`Laporan ${kode} (${rows.length})`}
            aksi={<Button onClick={() => setMode({ induk: null, awal: awalBerikut(rows, emitenId) })}><Plus className="h-4 w-4" /> Tambah laporan terbaru</Button>}>
            <ul className="divide-y divide-slate-100">
              {[...rows].sort((a, b) => b.tahun - a.tahun || URUT.indexOf(b.periode) - URUT.indexOf(a.periode)).map((l) => (
                <li key={l.id} className="py-3">
                  <div className="flex flex-wrap items-center gap-2">
                    <span className="font-semibold text-slate-800">{l.tahun} {l.periode}</span>
                    <span className="text-xs text-slate-500">{l.periode_display}</span>
                    <Badge>{l.mata_uang} · {l.skala_display}</Badge>
                    <Badge warna={l.is_konsolidasi ? 'biru' : 'kuning'}>{l.is_konsolidasi ? 'Konsolidasi' : 'Entitas induk'}</Badge>
                    {l.sudah_diaudit && <Badge warna="hijau">Diaudit</Badge>}
                  </div>
                  <div className="mt-2 flex flex-wrap gap-2">
                    {bagian.map((b) => (
                      <Chip key={b.kunci} bagian={b} laporanId={l.id} emiten={kode} onKlik={() => setMode({ laporan: l, bagian: b })} />
                    ))}
                    <Button varian="abu" onClick={() => setMode({ induk: l.id })}><Pencil className="h-4 w-4" /> Ubah data induk</Button>
                    <Button varian="bahaya" disabled={hapus.isPending}
                      onClick={() => { if (window.confirm(`Hapus laporan ${kode} ${l.tahun} ${l.periode} beserta SEMUA angka di dalamnya? Tidak bisa dibatalkan.`)) hapus.mutate(l.id) }}>
                      <Trash2 className="h-4 w-4" /> Hapus
                    </Button>
                  </div>
                </li>
              ))}
            </ul>
            {hapus.error && <div className="mt-2"><ErrorBox error={hapus.error} /></div>}
          </Card>
        )}
      </Muat>
    </div>
  )
}
