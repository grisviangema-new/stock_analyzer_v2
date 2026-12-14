import { useState, type ReactNode } from 'react'
import { Plus } from 'lucide-react'
import { Button, Card } from '@/components/ui'
import ResourceForm from '@/components/ResourceForm'

const PILIHAN: { kunci: string; label: string; judul: string; denganEmiten: boolean }[] = [
  { kunci: 'aset', label: 'Aset', judul: 'aset operasional', denganEmiten: true },
  { kunci: 'metrik-aset', label: 'Metrik aset', judul: 'metrik aset', denganEmiten: false },
  { kunci: 'kpi-nilai', label: 'Nilai KPI', judul: 'nilai KPI', denganEmiten: true },
  { kunci: 'kejadian', label: 'Kejadian', judul: 'kejadian perusahaan', denganEmiten: true },
  { kunci: 'pembaruan-kejadian', label: 'Pembaruan kejadian', judul: 'pembaruan kejadian', denganEmiten: false },
]

/** Baris tombol tambah cepat di atas isi tab Bisnis & aset; formulir menggantikan isi sampai disimpan/dibatalkan. */
export default function TambahBisnis({ emitenId, kode, hanya, children }: { emitenId: number; kode: string; hanya: string[]; children: ReactNode }) {
  const [pilih, setPilih] = useState<string | null>(null)
  const p = PILIHAN.find((x) => x.kunci === pilih)
  const tombol = PILIHAN.filter((x) => hanya.includes(x.kunci))
  if (p) {
    return (
      <Card judul={`Tambah ${p.judul} — ${kode}`}>
        <ResourceForm kunci={p.kunci} idData={null} awal={p.denganEmiten ? { emiten: String(emitenId) } : undefined} emitenKode={kode}
          onSelesai={() => setPilih(null)} onBatal={() => setPilih(null)} />
      </Card>
    )
  }
  return (
    <>
      <div className="flex flex-wrap items-center gap-2">
        <span className="text-xs text-slate-500">Tambah data:</span>
        {tombol.map((x) => (
          <Button key={x.kunci} varian="abu" className="!px-2 !py-1 !text-xs" onClick={() => setPilih(x.kunci)}>
            <Plus className="h-3.5 w-3.5" /> {x.label}
          </Button>
        ))}
      </div>
      {children}
    </>
  )
}
