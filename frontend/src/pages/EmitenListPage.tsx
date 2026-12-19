import { useEffect, useMemo, useState } from 'react'
import { Search } from 'lucide-react'
import { useEmitenList, useSkema } from '@/hooks/useApi'
import DataTable from '@/components/DataTable'
import { Badge, Button, Card, Judul, Muat } from '@/components/ui'
import { navigate } from '@/lib/router'

// Peter Lynch: pertumbuhan cepat = hijau, mapan = biru, siklikal = kuning, pemulihan = merah, sisanya abu.
const WARNA_JENIS: Record<string, 'hijau' | 'biru' | 'kuning' | 'merah' | 'abu'> = {
  FAST_GROWER: 'hijau', STALWART: 'biru', CYCLICAL: 'kuning', TURNAROUND: 'merah', SLOW_GROWER: 'abu', ASSET_PLAY: 'abu',
}

const PER_HALAMAN = 100

export default function EmitenListPage() {
  const [cari, setCari] = useState('')
  const [debounced, setDebounced] = useState('')
  const [kelompok, setKelompok] = useState('')
  const [jenis, setJenis] = useState('')
  const [batas, setBatas] = useState(PER_HALAMAN)
  const skema = useSkema('emiten')
  useEffect(() => {
    const t = setTimeout(() => setDebounced(cari.trim()), 300)
    return () => clearTimeout(t)
  }, [cari])
  const q = useEmitenList({ search: debounced, kelompok_usaha: kelompok, jenis_saham: jenis })
  const pilihan = skema.data?.kelompok_usaha?.choices ?? []
  const pilihanJenis = skema.data?.jenis_saham?.choices ?? []
  const namaKelompok = useMemo(() => new Map(pilihan.map((c) => [String(c.value), c.display_name])), [pilihan])
  // Render 1000+ baris sekaligus membuat halaman berat; tampilkan bertahap dan mulai ulang saat filter berubah.
  useEffect(() => setBatas(PER_HALAMAN), [debounced, kelompok, jenis])

  return (
    <div>
      <Judul sub="Klik satu emiten untuk membuka ringkasan, laporan keuangan, bisnis, dan valuasinya.">Daftar Emiten</Judul>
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
            <>
            <p className="mb-2 text-xs text-slate-500">
              {rows.length.toLocaleString('id-ID')} emiten{rows.length > batas && ` · menampilkan ${batas.toLocaleString('id-ID')} pertama`}
            </p>
            <DataTable
              baris={rows.slice(0, batas)}
              kunciBaris={(r) => r.id}
              onKlik={(r) => navigate(`/emiten/${r.emiten}`)}
              kolom={[
                { kunci: 'emiten', judul: 'Kode', render: (r) => <b>{r.emiten}</b> },
                { kunci: 'nama', judul: 'Nama' },
                { kunci: 'sektor', judul: 'Sektor' },
                { kunci: 'kelompok_usaha', judul: 'Kelompok usaha', render: (r) => <span className={r.kelompok_usaha === 'UMUM' ? 'text-slate-400' : ''}>{(namaKelompok.get(r.kelompok_usaha) ?? r.kelompok_usaha).replace(/\s*\(.*\)$/, '').split(' / ')[0]}</span> },
                {
                  kunci: 'jenis_saham', judul: 'Jenis saham',
                  render: (r) => (r.jenis_saham ? <Badge warna={WARNA_JENIS[r.jenis_saham] ?? 'abu'}>{r.jenis_saham_display.replace(/\s*\(.*\)$/, '')}</Badge> : <span className="text-slate-400">—</span>),
                },
                { kunci: 'is_syariah', judul: 'Syariah', render: (r) => (r.is_syariah ? <Badge warna="hijau">Syariah</Badge> : '—') },
                { kunci: 'is_aktif', judul: 'Status', render: (r) => (r.is_aktif ? 'Aktif' : <Badge warna="merah">Nonaktif</Badge>) },
              ]}
            />
            {rows.length > batas && (
              <div className="mt-3 text-center">
                <Button varian="abu" onClick={() => setBatas((b) => b + PER_HALAMAN * 2)}>Tampilkan lebih banyak</Button>
              </div>
            )}
            </>
          )}
        </Muat>
      </Card>
    </div>
  )
}
