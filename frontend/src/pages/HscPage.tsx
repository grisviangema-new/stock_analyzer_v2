import { useMemo, useRef, useState } from 'react'
import { useMutation, useQueryClient } from '@tanstack/react-query'
import { UploadCloud } from 'lucide-react'
import { useHsc } from '@/hooks/useApi'
import { Badge, Button, Card, ErrorBox, Judul, Muat, Petunjuk } from '@/components/ui'
import { kirim } from '@/lib/api'
import { angka, tanggal } from '@/lib/format'
import { href } from '@/lib/router'
import type { HscImporRespons, HscItem } from '@/lib/types'

const BATAS_AWAL = 100

function Unggah() {
  const qc = useQueryClient()
  const input = useRef<HTMLInputElement>(null)
  const [nama, setNama] = useState('')
  const [kering, setKering] = useState(false)
  const m = useMutation({
    mutationFn: (f: File) => {
      const fd = new FormData()
      fd.append('file', f)
      if (kering) fd.append('kering', '1')
      return kirim<HscImporRespons>('post', '/hsc/impor/', fd)
    },
    onSuccess: (r) => { if (!r.kering) void qc.invalidateQueries({ queryKey: ['hsc'] }) },
  })
  const r = m.data
  return (
    <Card judul="Impor pengumuman HSC (pdf)">
      <p className="mb-3 text-sm text-slate-600">
        Pilih pdf pengumuman BEI/KSEI tentang <i>High Shareholding Concentration</i>. Bisa juga meletakkan pdf di folder
        <code className="mx-1 rounded bg-slate-100 px-1">../file import/file hsc</code> lalu menjalankan
        <code className="mx-1 rounded bg-slate-100 px-1">python manage.py import_hsc</code> (otomatis ikut saat <code className="rounded bg-slate-100 px-1">mulai.bat</code>).
      </p>
      <div className="flex flex-wrap items-center gap-3">
        <input ref={input} type="file" accept="application/pdf,.pdf" className="hidden"
          onChange={(e) => setNama(e.target.files?.[0]?.name ?? '')} />
        <Button varian="abu" onClick={() => input.current?.click()}><UploadCloud className="h-4 w-4" /> Pilih file…</Button>
        <span className="text-sm text-slate-600">{nama || 'Belum ada file dipilih'}</span>
        <label className="flex items-center gap-1.5 text-sm text-slate-600">
          <input type="checkbox" checked={kering} onChange={(e) => setKering(e.target.checked)} /> Simulasi (jangan simpan)
        </label>
        <Button disabled={!nama || m.isPending}
          onClick={() => { const f = input.current?.files?.[0]; if (f) m.mutate(f) }}>
          {m.isPending ? 'Memproses…' : 'Impor'}
        </Button>
      </div>
      {m.error && <div className="mt-3"><ErrorBox error={m.error} /></div>}
      {r && (
        <div className="mt-4 space-y-2 text-sm">
          <div>
            <b>{r.kering ? 'Hasil simulasi' : 'Selesai'}:</b> {r.nomor ?? 'nomor tidak terbaca'}, data per {tanggal(r.tanggal_data)}, diumumkan {tanggal(r.tanggal_pengumuman)}.
          </div>
          <div className="flex flex-wrap gap-4">
            <span>{r.jumlah_baris} baris terbaca</span>
            <span className="text-emerald-700">{r.tersimpan} {r.kering ? 'akan disimpan' : 'baru'}</span>
            {!r.kering && <span>{r.diperbarui} diperbarui</span>}
            <span className={r.tidak_dikenal.length ? 'text-amber-700' : ''}>{r.tidak_dikenal.length} emiten belum ada di database</span>
          </div>
          {r.tidak_dikenal.length > 0 && (
            <p className="text-xs text-slate-500">Jalankan <code>python manage.py sync_profiles</code> agar emiten ini terdaftar, lalu impor ulang: {r.tidak_dikenal.slice(0, 40).join(', ')}{r.tidak_dikenal.length > 40 ? ' …' : ''}</p>
          )}
          {r.peringatan.map((w) => <p key={w} className="text-xs text-amber-700">⚠ {w}</p>)}
        </div>
      )}
    </Card>
  )
}

function Tabel({ rows }: { rows: HscItem[] }) {
  const [cari, setCari] = useState('')
  const [hanyaBaru, setHanyaBaru] = useState(false)
  const [semua, setSemua] = useState(false)
  const t = rows[0]
  const tampil = useMemo(() => {
    const k = cari.trim().toLowerCase()
    return rows.filter((r) => (!hanyaBaru || r.baru) && (!k || r.emiten_kode.toLowerCase().includes(k) || r.nama_emiten.toLowerCase().includes(k)))
  }, [rows, cari, hanyaBaru])
  const dilihat = semua ? tampil : tampil.slice(0, BATAS_AWAL)
  return (
    <Card judul={`Daftar HSC terbaru — ${rows.length} emiten (data per ${tanggal(t.tanggal_data)}, ${t.nomor_pengumuman})`}>
      <div className="mb-3 flex flex-wrap items-center gap-3">
        <input value={cari} onChange={(e) => setCari(e.target.value)} placeholder="Cari kode / nama…"
          className="rounded-md border border-slate-300 px-2 py-1.5 text-sm" />
        <label className="flex items-center gap-1.5 text-sm text-slate-600">
          <input type="checkbox" checked={hanyaBaru} onChange={(e) => setHanyaBaru(e.target.checked)} /> Hanya yang baru masuk
        </label>
        <span className="text-xs text-slate-500">{tampil.length} cocok · {rows.filter((r) => r.baru).length} baru masuk</span>
      </div>
      <div className="overflow-x-auto">
        <table className="w-full text-sm">
          <thead><tr className="border-b border-slate-200 text-left text-xs text-slate-500">
            <th className="py-1.5 pr-3">Kode</th><th className="pr-3">Nama</th><th className="pr-3 text-right">Top 10 (%)</th><th className="pr-3">Status</th><th>Tanda</th></tr></thead>
          <tbody>
            {dilihat.map((r) => (
              <tr key={r.id} className="border-b border-slate-100">
                <td className="py-1.5 pr-3 font-semibold"><a className="text-sky-700 hover:underline" href={href(`/emiten/${r.emiten_kode}`)}>{r.emiten_kode}</a></td>
                <td className="pr-3">{r.nama_emiten}</td>
                <td className="pr-3 text-right tabular-nums">{angka(r.konsentrasi_top10, 3)}</td>
                <td className="pr-3">{r.baru ? <Badge warna="merah">Baru masuk</Badge> : <Badge>Berlanjut</Badge>}</td>
                <td title={r.arti_tanda}>{r.tanda || '—'}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      {!semua && tampil.length > BATAS_AWAL && (
        <div className="mt-3"><Button varian="abu" onClick={() => setSemua(true)}>Tampilkan semua {tampil.length}</Button></div>
      )}
      <p className="mt-3 text-xs text-slate-500">Tanda: * belum menyampaikan informasi penurunan konsentrasi ke Bursa; ** penurunan lewat transaksi repo; *** dalam proses voluntary delisting.</p>
    </Card>
  )
}

/** Bagian HSC (unggah pdf + daftar terbaru); dipakai di halaman Impor Data. */
export function HscBagian() {
  const q = useHsc({ terbaru: true, ordering: '-konsentrasi_top10' })
  return (
    <div className="space-y-4">
      <Petunjuk>
        HSC (High Shareholding Concentration) adalah daftar emiten yang 10 pemegang saham terbesarnya (tanpa warkat) ditambah kepemilikan
        dengan warkat mencapai minimal 92,5%. Saham di daftar ini berisiko likuiditas rendah dan keluar dari perhitungan IHSG.
        Status HSC emiten juga tampil di tab Ringkasan halaman detailnya.
      </Petunjuk>
      <Unggah />
      <Muat q={q} kosong="Belum ada data HSC. Impor pdf pengumuman di atas.">{(rows) => <Tabel rows={rows} />}</Muat>
    </div>
  )
}

export default function HscPage() {
  return (
    <div className="space-y-4">
      <Judul>Impor HSC</Judul>
      <HscBagian />
    </div>
  )
}
