import { Badge } from '@/components/ui'
import { tanggal } from '@/lib/format'
import type { RingkasanEmiten } from '@/lib/types'

type Profil = RingkasanEmiten['profil']
const teks = (v: unknown): string => (typeof v === 'string' ? v.trim() : '')

/** Hanya http/https yang dijadikan tautan; selain itu tampil sebagai teks biasa (data profil berasal dari IDX/isian manual). */
function Situs({ url }: { url: string }) {
  const lengkap = /^https?:\/\//i.test(url) ? url : /^[\w.-]+\.[a-z]{2,}(\/|$)/i.test(url) ? `https://${url}` : ''
  if (!lengkap) return <>{url}</>
  return <a className="text-sky-700 hover:underline" href={lengkap} target="_blank" rel="noopener noreferrer">{url}</a>
}

function Baris({ label, children, lebar }: { label: string; children: React.ReactNode; lebar?: boolean }) {
  return (
    <div className={`min-w-0 ${lebar ? 'sm:col-span-2 lg:col-span-3' : ''}`}>
      <dt className="text-xs text-slate-500">{label}</dt>
      <dd className="whitespace-pre-line break-words text-sm font-medium">{children}</dd>
    </div>
  )
}

/** Kartu profil emiten: label berbahasa Indonesia, tanpa kolom teknis ganda (mis. "papan pencatatan display" + "papan pencatatan"). */
export default function ProfilKartu({ profil }: { profil: Profil }) {
  const kl = profil.klasifikasi_detail
  const klasifikasi = teks((kl as { label?: string } | null)?.label)
    || [kl?.sektor, kl?.subsektor, kl?.industri].filter((x, i, a) => x && a.indexOf(x) === i).join(' › ')
  const kosong = <span className="font-normal text-slate-400">—</span>
  const situs = teks(profil.situs)
  const bidang = teks(profil.bidang_usaha_utama)
  const alamat = teks(profil.alamat_kantor)
  const belumKelompok = profil.kelompok_usaha === 'UMUM'
  return (
    <dl className="grid gap-x-6 gap-y-2 sm:grid-cols-2 lg:grid-cols-3">
      <Baris label="Nama">{teks(profil.nama) || kosong}</Baris>
      <Baris label="Kode">{profil.emiten}</Baris>
      <Baris label="Status">
        <span className="flex flex-wrap gap-1.5">
          <Badge warna={profil.is_aktif ? 'hijau' : 'merah'}>{profil.is_aktif ? 'Tercatat' : 'Tidak tercatat'}</Badge>
          {profil.is_syariah && <Badge warna="biru">Syariah</Badge>}
        </span>
      </Baris>
      <Baris label="Sektor › industri" lebar>{klasifikasi || kosong}</Baris>
      <Baris label="Papan pencatatan">{teks(profil.papan_pencatatan_display) || kosong}</Baris>
      <Baris label="Tanggal pencatatan">{profil.tanggal_pencatatan ? tanggal(String(profil.tanggal_pencatatan)) : kosong}</Baris>
      <Baris label="Jenis laporan">{profil.adalah_keuangan ? 'Keuangan' : 'Industri umum'} ({teks(profil.tipe_laporan).toLowerCase() || '—'})</Baris>
      <Baris label="Kelompok usaha (untuk KPI)">
        {teks(profil.kelompok_usaha_display) || kosong}
        {belumKelompok && <span className="block text-xs font-normal text-amber-700">Belum dikelompokkan; jalankan &quot;Atur kelompok usaha&quot; di Impor Data agar KPI sektoral muncul.</span>}
      </Baris>
      <Baris label="Situs">{situs ? <Situs url={situs} /> : kosong}</Baris>
      <Baris label="Alamat kantor" lebar>{alamat || kosong}</Baris>
      <Baris label="Bidang usaha utama" lebar>{bidang || kosong}</Baris>
      <Baris label="Profil terakhir diperbarui">{profil.last_update ? tanggal(String(profil.last_update)) : kosong}</Baris>
    </dl>
  )
}
