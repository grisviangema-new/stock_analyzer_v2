import type { ReactNode } from 'react'
import { useDashboard } from '@/hooks/useApi'
import { Badge, Card, Judul, KodeEmiten as Kode, Muat } from '@/components/ui'
import { angka, persen, tanggal, warnaTanda } from '@/lib/format'
import { href } from '@/lib/router'
import RadarPasar from '@/components/RadarPasar'
import type { Dashboard } from '@/lib/types'

interface Bagian { judul: string; kosong: boolean; tautan: string; teksTautan: string; isi: () => ReactNode; lebar?: boolean }

const Tautan = ({ ke, teks }: { ke: string; teks: string }) => <a href={href(ke)} className="text-xs text-sky-700 hover:underline">{teks} →</a>

function bagian(d: Dashboard): Bagian[] {
  return [
    {
      judul: 'Watchlist per status', kosong: Object.keys(d.watchlist_per_status).length === 0, tautan: '/watchlist', teksTautan: 'Buka watchlist',
      isi: () => (
        <div className="flex flex-wrap gap-2">
          {Object.entries(d.watchlist_per_status).map(([s, n]) => <Badge key={s} warna="biru">{s}: {n}</Badge>)}
        </div>
      ),
    },
    {
      judul: 'Siap beli (harga ≤ target)', kosong: d.watchlist_siap_beli.length === 0, tautan: '/watchlist', teksTautan: 'Atur zona beli',
      isi: () => (
        <ul className="space-y-1 text-sm">
          {d.watchlist_siap_beli.map((w) => (
            <li key={w.id} className="flex justify-between gap-2">
              <span><Kode k={w.emiten_kode} /> <span className="text-slate-500">{w.emiten_nama}</span></span>
              <span className="tabular-nums">{angka(w.harga_terakhir, 0)} / zona beli {angka(w.zona_beli_atas ?? w.zona_beli_bawah, 0)}</span>
            </li>
          ))}
        </ul>
      ),
    },
    {
      judul: 'Peristiwa makro aktif', kosong: d.makro_aktif.length === 0, tautan: '/makro?tab=makro', teksTautan: 'Peristiwa makro',
      isi: () => (
        <ul className="space-y-2 text-sm">
          {d.makro_aktif.map((m) => (
            <li key={m.id}>
              <div className="font-medium">{m.judul_peristiwa}</div>
              <div className="text-xs text-slate-500">{tanggal(m.tanggal_peristiwa)} · {m.kategori_display} · dampak {m.tingkat_dampak_display}</div>
            </li>
          ))}
        </ul>
      ),
    },
    {
      judul: 'Analisis sektor terbaru', kosong: d.sektor_terbaru.length === 0, tautan: '/makro?tab=sektor', teksTautan: 'Analisis sektor',
      isi: () => (
        <ul className="space-y-2 text-sm">
          {d.sektor_terbaru.map((s) => (
            <li key={s.id}>
              <div className="font-medium">{s.nama_sektor} <Badge>{s.fase_siklus_display.replace(/\s*\(.*\)$/, '')}</Badge> <Badge warna="hijau">{s.outlook_display}</Badge></div>
              <div className="text-xs text-slate-500">
                {tanggal(s.tanggal_analisis)}{s.top_picks_kode.length > 0 && <> · top picks: {s.top_picks_kode.join(', ')}</>}
              </div>
            </li>
          ))}
        </ul>
      ),
    },
    {
      judul: 'Peluang valuasi (margin of safety)', kosong: d.valuasi_peluang.length === 0, tautan: '/screener', teksTautan: 'Cari di Screener',
      isi: () => (
        <ul className="space-y-1 text-sm">
          {d.valuasi_peluang.map((v) => (
            <li key={v.id} className="flex justify-between gap-2">
              <span><Kode k={v.emiten_kode} /> <span className="text-slate-500">{v.nama_skenario}</span></span>
              <span className={`tabular-nums ${warnaTanda(v.margin_of_safety)}`}>MoS {persen(v.margin_of_safety, 1)}</span>
            </li>
          ))}
        </ul>
      ),
    },
    {
      judul: 'Kejadian yang estimasinya meleset', kosong: d.kejadian_estimasi_meleset.length === 0, tautan: '/emiten', teksTautan: 'Timeline emiten',
      isi: () => (
        <ul className="space-y-2 text-sm">
          {d.kejadian_estimasi_meleset.map((k) => (
            <li key={k.id}>
              <Kode k={k.emiten_kode} /> — {k.judul}
              <div className="text-xs text-rose-600">Estimasi selesai {tanggal(k.tanggal_selesai_estimasi)} sudah lewat</div>
            </li>
          ))}
        </ul>
      ),
    },
    {
      judul: 'Setup teknikal aktif', kosong: d.teknikal_aktif.length === 0, tautan: '/emiten', teksTautan: 'Analisis emiten', lebar: true,
      isi: () => (
        <ul className="grid gap-2 text-sm md:grid-cols-2">
          {d.teknikal_aktif.map((t) => (
            <li key={t.id}>
              <Kode k={t.emiten_kode} /> <Badge>{t.status_display}</Badge>
              <div className="text-xs text-slate-500">Entry {t.area_entry || '—'} · SL {angka(t.stop_loss, 0)} · RR {angka(t.risk_reward_ratio, 2)}</div>
            </li>
          ))}
        </ul>
      ),
    },
  ]
}

export default function DashboardPage() {
  const q = useDashboard()
  return (
    <div>
      <Judul sub="Gambaran cepat: pergerakan pasar, watchlist yang siap beli, dan hal yang perlu ditindaklanjuti.">Beranda</Judul>
      <RadarPasar />
      <Muat q={q}>
        {(d) => {
          const semua = bagian(d)
          const ada = semua.filter((b) => !b.kosong)
          const kosong = semua.filter((b) => b.kosong)
          return (
            <div className="grid gap-4 lg:grid-cols-2">
              {ada.map((b) => (
                <Card key={b.judul} judul={b.judul} className={b.lebar ? 'lg:col-span-2' : ''} aksi={<Tautan ke={b.tautan} teks={b.teksTautan} />}>
                  {b.isi()}
                </Card>
              ))}
              {/* Kartu yang belum berisi dikumpulkan jadi satu baris ringkas, bukan deretan kartu "Tidak ada." */}
              {kosong.length > 0 && (
                <Card judul="Belum ada isinya" className="lg:col-span-2">
                  <ul className="flex flex-wrap gap-x-6 gap-y-1.5 text-sm text-slate-500">
                    {kosong.map((b) => (
                      <li key={b.judul}>{b.judul} · <Tautan ke={b.tautan} teks={b.teksTautan} /></li>
                    ))}
                  </ul>
                </Card>
              )}
            </div>
          )
        }}
      </Muat>
    </div>
  )
}
