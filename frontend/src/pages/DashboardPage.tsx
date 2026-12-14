import { useDashboard } from '@/hooks/useApi'
import { Badge, Card, Judul, Muat } from '@/components/ui'
import { angka, persen, tanggal, warnaTanda } from '@/lib/format'
import { href } from '@/lib/router'
import RadarPasar from '@/components/RadarPasar'

const Kode = ({ k }: { k: string }) => (
  <a href={href(`/emiten/${k}`)} className="font-semibold text-sky-700 hover:underline">{k}</a>
)

export default function DashboardPage() {
  const q = useDashboard()
  return (
    <div>
      <Judul>Dashboard</Judul>
      <RadarPasar />
      <Muat q={q}>
        {(d) => (
          <div className="grid gap-4 lg:grid-cols-2">
            <Card judul="Watchlist per status">
              <div className="flex flex-wrap gap-2">
                {Object.entries(d.watchlist_per_status).map(([s, n]) => (
                  <Badge key={s} warna="biru">{s}: {n}</Badge>
                ))}
                {Object.keys(d.watchlist_per_status).length === 0 && <span className="text-sm text-slate-400">Watchlist kosong.</span>}
              </div>
            </Card>

            <Card judul="Siap beli (harga ≤ target)">
              {d.watchlist_siap_beli.length === 0 ? <p className="text-sm text-slate-400">Tidak ada.</p> : (
                <ul className="space-y-1 text-sm">
                  {d.watchlist_siap_beli.map((w) => (
                    <li key={w.id} className="flex justify-between gap-2">
                      <span><Kode k={w.emiten_kode} /> <span className="text-slate-500">{w.emiten_nama}</span></span>
                      <span className="tabular-nums">{angka(w.harga_terakhir, 0)} / target {angka(w.harga_target_beli, 0)}</span>
                    </li>
                  ))}
                </ul>
              )}
            </Card>

            <Card judul="Peristiwa makro aktif">
              {d.makro_aktif.length === 0 ? <p className="text-sm text-slate-400">Tidak ada.</p> : (
                <ul className="space-y-2 text-sm">
                  {d.makro_aktif.map((m) => (
                    <li key={m.id}>
                      <div className="font-medium">{m.judul_peristiwa}</div>
                      <div className="text-xs text-slate-500">
                        {tanggal(m.tanggal_peristiwa)} · {m.kategori_display} · dampak {m.tingkat_dampak_display}
                      </div>
                    </li>
                  ))}
                </ul>
              )}
            </Card>

            <Card judul="Sektor terbaru">
              {d.sektor_terbaru.length === 0 ? <p className="text-sm text-slate-400">Tidak ada.</p> : (
                <ul className="space-y-2 text-sm">
                  {d.sektor_terbaru.map((s) => (
                    <li key={s.id}>
                      <div className="font-medium">{s.nama_sektor} <Badge>{s.fase_siklus_display}</Badge> <Badge warna="hijau">{s.outlook_display}</Badge></div>
                      <div className="text-xs text-slate-500">
                        {tanggal(s.tanggal_analisis)}{s.top_picks_kode.length > 0 && <> · top picks: {s.top_picks_kode.join(', ')}</>}
                      </div>
                    </li>
                  ))}
                </ul>
              )}
            </Card>

            <Card judul="Peluang valuasi (margin of safety)">
              {d.valuasi_peluang.length === 0 ? <p className="text-sm text-slate-400">Tidak ada.</p> : (
                <ul className="space-y-1 text-sm">
                  {d.valuasi_peluang.map((v) => (
                    <li key={v.id} className="flex justify-between gap-2">
                      <span><Kode k={v.emiten_kode} /> <span className="text-slate-500">{v.nama_skenario}</span></span>
                      <span className={`tabular-nums ${warnaTanda(v.margin_of_safety)}`}>MoS {persen(v.margin_of_safety, 1)}</span>
                    </li>
                  ))}
                </ul>
              )}
            </Card>

            <Card judul="Kejadian yang estimasinya meleset">
              {d.kejadian_estimasi_meleset.length === 0 ? <p className="text-sm text-slate-400">Tidak ada.</p> : (
                <ul className="space-y-2 text-sm">
                  {d.kejadian_estimasi_meleset.map((k) => (
                    <li key={k.id}>
                      <Kode k={k.emiten_kode} /> — {k.judul}
                      <div className="text-xs text-rose-600">Estimasi selesai {tanggal(k.tanggal_selesai_estimasi)} sudah lewat</div>
                    </li>
                  ))}
                </ul>
              )}
            </Card>

            <Card judul="Setup teknikal aktif" className="lg:col-span-2">
              {d.teknikal_aktif.length === 0 ? <p className="text-sm text-slate-400">Tidak ada.</p> : (
                <ul className="grid gap-2 text-sm md:grid-cols-2">
                  {d.teknikal_aktif.map((t) => (
                    <li key={t.id}>
                      <Kode k={t.emiten_kode} /> <Badge>{t.status_display}</Badge>
                      <div className="text-xs text-slate-500">
                        Entry {t.area_entry || '—'} · SL {angka(t.stop_loss, 0)} · RR {angka(t.risk_reward_ratio, 2)}
                      </div>
                    </li>
                  ))}
                </ul>
              )}
            </Card>
          </div>
        )}
      </Muat>
    </div>
  )
}
