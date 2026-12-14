import { useEffect, useState } from 'react'
import { Search } from 'lucide-react'
import { useEmitenList, useSkema } from '@/hooks/useApi'
import DataTable from '@/components/DataTable'
import { Badge, Card, Judul, Muat } from '@/components/ui'
import { navigate } from '@/lib/router'

// Peter Lynch: pertumbuhan cepat = hijau, mapan = biru, siklikal = kuning, pemulihan = merah, sisanya abu.
const WARNA_JENIS: Record<string, 'hijau' | 'biru' | 'kuning' | 'merah' | 'abu'> = {
  FAST_GROWER: 'hijau', STALWART: 'biru', CYCLICAL: 'kuning', TURNAROUND: 'merah', SLOW_GROWER: 'abu', ASSET_PLAY: 'abu',
}

export default function EmitenListPage() {
  const [cari, setCari] = useState('')
  const [debounced, setDebounced] = useState('')
  const [kelompok, setKelompok] = useState('')
  const [jenis, setJenis] = useState('')
  const skema = useSkema('emiten')
  useEffect(() => {
    const t = setTimeout(() => setDebounced(cari.trim()), 300)
    return () => clearTimeout(t)
  }, [cari])
  const q = useEmitenList({ search: debounced, kelompok_usaha: kelompok, jenis_saham: jenis })
  const pilihan = skema.data?.kelompok_usaha?.choices ?? []
  const pilihanJenis = skema.data?.jenis_saham?.choices ?? []

  return (
    <div>
      <Judul>Emiten</Judul>
      <Card>
        <div className="mb-4 flex flex-wrap gap-2">
          <div className="relative">
            <Search className="absolute left-2 top-2.5 h-4 w-4 text-slate-400" />
            <input
              value={cari} onChange={(e) => setCari(e.target.value)} placeholder="Cari kode / nama…"
              className="rounded-md border border-slate-300 py-1.5 pl-8 pr-2 text-sm"
            />
          </div>
          <select value={kelompok} onChange={(e) => setKelompok(e.target.value)} className="rounded-md border border-slate-300 px-2 py-1.5 text-sm">
            <option value="">Semua kelompok usaha</option>
            {pilihan.map((c) => <option key={String(c.value)} value={String(c.value)}>{c.display_name}</option>)}
          </select>
          <select value={jenis} onChange={(e) => setJenis(e.target.value)} className="rounded-md border border-slate-300 px-2 py-1.5 text-sm">
            <option value="">Semua jenis saham (Peter Lynch)</option>
            {pilihanJenis.map((c) => <option key={String(c.value)} value={String(c.value)}>{c.display_name}</option>)}
          </select>
        </div>
        <Muat q={q} kosong="Tidak ada emiten. Tambahkan lewat menu Data Manual.">
          {(rows) => (
            <DataTable
              baris={rows}
              kunciBaris={(r) => r.id}
              onKlik={(r) => navigate(`/emiten/${r.emiten}`)}
              kolom={[
                { kunci: 'emiten', judul: 'Kode', render: (r) => <b>{r.emiten}</b> },
                { kunci: 'nama', judul: 'Nama' },
                { kunci: 'sektor', judul: 'Sektor' },
                { kunci: 'kelompok_usaha', judul: 'Kelompok usaha' },
                {
                  kunci: 'jenis_saham', judul: 'Jenis saham',
                  render: (r) => (r.jenis_saham ? <Badge warna={WARNA_JENIS[r.jenis_saham] ?? 'abu'}>{r.jenis_saham_display.replace(/\s*\(.*\)$/, '')}</Badge> : <span className="text-slate-400">—</span>),
                },
                { kunci: 'is_syariah', judul: 'Syariah', render: (r) => (r.is_syariah ? <Badge warna="hijau">Syariah</Badge> : '—') },
                { kunci: 'is_aktif', judul: 'Status', render: (r) => (r.is_aktif ? 'Aktif' : <Badge warna="merah">Nonaktif</Badge>) },
              ]}
            />
          )}
        </Muat>
      </Card>
    </div>
  )
}
