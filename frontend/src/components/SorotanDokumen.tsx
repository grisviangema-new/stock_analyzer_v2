import { useMemo } from 'react'
import { useDaftar } from '@/hooks/useApi'
import { Badge, Card } from '@/components/ui'
import type { DokumenPdf, TemuanAI } from '@/lib/types'

const TOPIK_SOROTAN = ['perubahan_angka', 'pelanggan_utama', 'kebijakan'] as const
const JUDUL: Record<string, string> = {
  perubahan_angka: 'Perubahan angka signifikan', pelanggan_utama: 'Pelanggan utama (≥10% pendapatan)', kebijakan: 'Perubahan kebijakan & metode pencatatan',
}

/** Ringkasan sorotan dari laporan keuangan PDF terbaru: perubahan besar, pelanggan utama, perubahan metode pencatatan. Kosong = tidak tampil. */
export default function SorotanDokumen({ kode }: { kode: string }) {
  const dokQ = useDaftar<DokumenPdf>('dokumen-pdf', { emiten_kode: kode, jenis: 'laporan_keuangan' })
  const terbaru = useMemo(
    () => [...(dokQ.data ?? [])].sort((a, b) => String(b.tanggal_periode ?? '').localeCompare(String(a.tanggal_periode ?? '')) || (b.tahun ?? 0) - (a.tahun ?? 0))[0],
    [dokQ.data],
  )
  const temQ = useDaftar<TemuanAI>('temuan-ai', { dokumen: terbaru?.id }, Boolean(terbaru && terbaru.jumlah_temuan > 0))
  const kelompok = useMemo(
    () => TOPIK_SOROTAN.map((t) => [t, (temQ.data ?? []).filter((x) => x.topik === t).slice(0, 4)] as const).filter(([, items]) => items.length > 0),
    [temQ.data],
  )
  if (!terbaru || kelompok.length === 0) return null
  return (
    <Card judul={<span>Sorotan laporan keuangan {terbaru.periode} {terbaru.tahun} <span className="ml-1 text-xs font-normal text-slate-400">dari PDF · tab Keuangan › Catatan & dokumen PDF untuk lengkapnya</span></span>}>
      <div className="grid gap-4 lg:grid-cols-3">
        {kelompok.map(([t, items]) => (
          <div key={t}>
            <div className="mb-1.5 flex items-center gap-1.5 text-sm font-semibold text-slate-700"><span className="text-amber-500">★</span>{JUDUL[t]}</div>
            <ul className="space-y-1.5">
              {items.map((x) => (
                <li key={x.id} className="rounded border border-slate-200 p-2 text-xs text-slate-700">
                  {x.pernyataan}
                  <div className="mt-1 flex items-center gap-1.5 text-slate-400">
                    <Badge warna={x.model === 'kode' ? 'biru' : 'hijau'}>{x.model === 'kode' ? 'Dihitung program' : 'Terverifikasi'}</Badge>
                    <span>hlm {x.halaman}</span>
                  </div>
                </li>
              ))}
            </ul>
          </div>
        ))}
      </div>
    </Card>
  )
}
