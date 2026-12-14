import { useState } from 'react'
import { Pencil, Plus, Trash2 } from 'lucide-react'
import { useDaftar, useKeuangan, useSimpan } from '@/hooks/useApi'
import { Badge, Button, Card, Muat } from '@/components/ui'
import FormProyeksi from '@/components/FormProyeksi'
import FormValuasi from '@/components/FormValuasi'
import Kv from '@/components/Kv'
import { angka, keAngka, persen, tanggal, uang } from '@/lib/format'
import { hrefData } from '@/lib/router'

type Rec = Record<string, unknown>
export type BagianAnalisis = 'valuasi' | 'proyeksi' | 'kualitatif' | 'teknikal' | 'bandar'

const s = (r: Rec, k: string): string => (r[k] === null || r[k] === undefined ? '' : String(r[k]))
const n = (r: Rec, k: string): number | null => keAngka(r[k] as string | number | null | undefined)

function Paragraf({ label, teks }: { label: string; teks: string }) {
  if (!teks.trim()) return null
  return (
    <div className="mt-3">
      <div className="text-xs font-semibold uppercase tracking-wide text-slate-500">{label}</div>
      <p className="mt-0.5 whitespace-pre-wrap text-sm text-slate-700">{teks}</p>
    </div>
  )
}

function LinkData({ resource, label }: { resource: string; label: string }) {
  return (
    <a href={hrefData(resource)} className="text-xs text-sky-700 hover:underline">{label}</a>
  )
}

/** Muat daftar rekaman satu emiten dari endpoint generik lalu render tiap baris. */
function Daftar({ kode, resource, kosong, tambah, children }: {
  kode: string; resource: string; kosong: string; tambah: string; children: (r: Rec) => React.ReactNode
}) {
  const q = useDaftar<Rec>(resource, { emiten_kode: kode })
  return (
    <div className="space-y-4">
      <div className="flex justify-end"><LinkData resource={resource} label={tambah} /></div>
      <Muat q={q} kosong={kosong}>
        {(rows) => <>{rows.map((r, i) => <div key={String(r.id ?? i)}>{children(r)}</div>)}</>}
      </Muat>
    </div>
  )
}

const LABEL_MOS = (mos: number | null, target: number | null) =>
  mos === null ? 'abu' : mos >= (target ?? 30) ? 'hijau' : mos > 0 ? 'kuning' : 'merah'

/** Tombol hapus dua langkah (tanpa dialog peramban): klik, lalu konfirmasi di tempat. */
function Hapus({ onYa, label = 'Hapus' }: { onYa: () => void; label?: string }) {
  const [tanya, setTanya] = useState(false)
  if (tanya) {
    return (
      <span className="inline-flex items-center gap-1">
        <Button varian="bahaya" className="!px-2 !py-1 !text-xs" onClick={() => { setTanya(false); onYa() }}>Ya, hapus</Button>
        <Button varian="abu" className="!px-2 !py-1 !text-xs" onClick={() => setTanya(false)}>Batal</Button>
      </span>
    )
  }
  return <Button varian="abu" className="!px-2 !py-1 !text-xs" onClick={() => setTanya(true)}><Trash2 className="h-3.5 w-3.5" /> {label}</Button>
}

function Valuasi({ kode, emitenId }: { kode: string; emitenId: number | null }) {
  const q = useDaftar<Rec>('valuasi', { emiten_kode: kode })
  const { hapus } = useSimpan('valuasi')
  const [form, setForm] = useState<{ rekaman: Rec | null } | null>(null)
  return (
    <div className="space-y-4">
      {form && emitenId !== null ? (
        <Card judul={form.rekaman ? `Ubah valuasi — ${kode}` : `Tambah valuasi — ${kode}`}>
          <FormValuasi key={String(form.rekaman?.id ?? 'baru')} kode={kode} emitenId={emitenId} rekaman={form.rekaman}
            onSelesai={() => setForm(null)} onBatal={() => setForm(null)} />
        </Card>
      ) : (
        <div className="flex flex-wrap items-center justify-between gap-2">
          <Button disabled={emitenId === null} onClick={() => setForm({ rekaman: null })}><Plus className="h-4 w-4" /> Tambah valuasi</Button>
          <LinkData resource="valuasi" label="Data Manual (semua kolom)" />
        </div>
      )}
      <Muat q={q} kosong="Belum ada skenario valuasi untuk emiten ini. Klik “Tambah valuasi”: pilih metode, isi beberapa angka, nilai intrinsik dan margin of safety dihitung otomatis. (Nilai wajar otomatis ada di sub-tab “Nilai wajar”.)">
        {(rows) => (
          <>
            {rows.map((r) => {
              const mos = n(r, 'margin_of_safety')
              const target = n(r, 'margin_of_safety_target')
              const asumsi = (r.asumsi_kunci && typeof r.asumsi_kunci === 'object') ? Object.entries(r.asumsi_kunci as Rec) : []
              return (
                <Card key={String(r.id)}
                  judul={`${s(r, 'nama_skenario') || s(r, 'metode_display') || s(r, 'metode')} · ${tanggal(s(r, 'tanggal_valuasi'))}`}
                  aksi={(
                    <div className="flex flex-wrap items-center gap-2">
                      {r.is_aktif ? <Badge warna="biru">aktif</Badge> : <Badge>arsip</Badge>}<Badge>{s(r, 'metode_display') || s(r, 'metode')}</Badge>
                      <Button varian="abu" className="!px-2 !py-1 !text-xs" disabled={emitenId === null} onClick={() => setForm({ rekaman: r })}><Pencil className="h-3.5 w-3.5" /> Ubah</Button>
                      <Hapus onYa={() => hapus.mutate(Number(r.id))} />
                    </div>
                  )}
                >
                  <div className="mb-3 flex flex-wrap gap-x-8 gap-y-2">
                    <div><div className="text-xs text-slate-500">Nilai intrinsik</div><div className="text-xl font-bold tabular-nums">Rp {angka(r.nilai_intrinsik as string, 0)}</div></div>
                    <div><div className="text-xs text-slate-500">Harga saat valuasi</div><div className="text-xl font-bold tabular-nums">Rp {angka(r.harga_pasar_saat_ini as string, 0)}</div></div>
                    <div>
                      <div className="text-xs text-slate-500">Margin of safety</div>
                      <div className="text-xl font-bold tabular-nums">{mos === null ? '—' : persen(mos, 1)} <Badge warna={LABEL_MOS(mos, target)}>{target ? `target ${persen(target, 0)}` : 'MOS'}</Badge></div>
                    </div>
                    <div><div className="text-xs text-slate-500">Harga beli ideal</div><div className="text-xl font-bold tabular-nums">Rp {angka(r.harga_beli_ideal as string, 0)}</div></div>
                  </div>
                  {asumsi.length > 0 && (
                    <div className="text-sm">
                      <div className="text-xs font-semibold uppercase tracking-wide text-slate-500">Asumsi kunci</div>
                      <ul className="mt-1 grid gap-x-6 sm:grid-cols-2 lg:grid-cols-3">
                        {asumsi.map(([k, v]) => <li key={k}><span className="text-slate-500">{k.replace(/_/g, ' ')}:</span> <b>{typeof v === 'object' ? JSON.stringify(v) : String(v)}</b></li>)}
                      </ul>
                    </div>
                  )}
                  <Paragraf label="Catatan" teks={s(r, 'catatan')} />
                </Card>
              )
            })}
          </>
        )}
      </Muat>
    </div>
  )
}

function Proyeksi({ kode }: { kode: string }) {
  const q = useDaftar<Rec>('proyeksi', { emiten_kode: kode })
  const ke = useKeuangan(kode)
  const { hapus } = useSimpan('proyeksi')
  const [form, setForm] = useState<{ lap: number | null; tahun: number | null } | null>(null)
  const satuan = (lap: unknown) => {
    const p = ke.data?.periode?.find((x) => x.laporan_id === Number(lap))
    return { skala: keAngka(p?.skala) ?? 1, mu: p?.mata_uang ?? 'IDR' }
  }
  return (
    <div className="space-y-4">
      {form ? (
        <Card judul={`${form.tahun ? 'Ubah' : 'Tambah'} proyeksi laba rugi — ${kode}`}>
          <FormProyeksi key={`${form.lap ?? 'baru'}-${form.tahun ?? ''}`} kode={kode} awalLaporan={form.lap} awalTahun={form.tahun}
            onSelesai={() => setForm(null)} onBatal={() => setForm(null)} />
        </Card>
      ) : (
        <div className="flex flex-wrap items-center justify-between gap-2">
          <Button onClick={() => setForm({ lap: null, tahun: null })}><Plus className="h-4 w-4" /> Tambah proyeksi</Button>
          <LinkData resource="proyeksi" label="Data Manual (semua kolom)" />
        </div>
      )}
      <Muat q={q} kosong="Belum ada proyeksi laba rugi untuk emiten ini. Klik “Tambah proyeksi”: isi pertumbuhan pendapatan dan margin untuk skenario Bear / Base / Bull; angka rupiah dan EPS dihitung otomatis.">
        {(rows) => {
          const tahun = [...new Set(rows.map((r) => n(r, 'tahun_proyeksi')))].filter((t): t is number => t !== null).sort((a, b) => b - a)
          return (
            <>
              {tahun.map((t) => {
                const per = rows.filter((r) => n(r, 'tahun_proyeksi') === t)
                const ord = ['BEAR', 'BASE', 'BULL']
                per.sort((a, b) => ord.indexOf(s(a, 'skenario')) - ord.indexOf(s(b, 'skenario')))
                const baris: { nama: string; kunci: string; uang?: boolean; persen?: boolean }[] = [
                  { nama: 'Pendapatan', kunci: 'asumsi_penjualan', uang: true },
                  { nama: 'Pertumbuhan pendapatan', kunci: 'pertumbuhan_penjualan', persen: true },
                  { nama: 'COGS', kunci: 'asumsi_cogs', uang: true },
                  { nama: 'Laba kotor', kunci: 'proyeksi_laba_kotor', uang: true },
                  { nama: 'Laba bersih', kunci: 'asumsi_laba_bersih', uang: true },
                  { nama: 'EPS (Rp)', kunci: 'proyeksi_eps' },
                ]
                return (
                  <Card key={t} judul={`Proyeksi tahun ${t}`}
                    aksi={(
                      <div className="flex items-center gap-2">
                        <Button varian="abu" className="!px-2 !py-1 !text-xs" onClick={() => setForm({ lap: Number(per[0].laporan_historis), tahun: t })}><Pencil className="h-3.5 w-3.5" /> Ubah</Button>
                        <Hapus label="Hapus tahun ini" onYa={() => per.forEach((r) => hapus.mutate(Number(r.id)))} />
                      </div>
                    )}>
                    <div className="overflow-x-auto">
                      <table className="min-w-full text-sm">
                        <thead>
                          <tr className="border-b border-slate-200 text-left text-xs text-slate-500">
                            <th className="px-2 py-1.5 font-medium">Pos</th>
                            {per.map((r) => <th key={String(r.id)} className="px-2 py-1.5 text-right font-medium">{s(r, 'skenario_display') || s(r, 'skenario')}</th>)}
                          </tr>
                        </thead>
                        <tbody>
                          {baris.map((b) => (
                            <tr key={b.kunci} className="border-b border-slate-50">
                              <td className="px-2 py-1.5">{b.nama}</td>
                              {per.map((r) => {
                                const u = satuan(r.laporan_historis)
                                const v = n(r, b.kunci)
                                return (
                                  <td key={String(r.id)} className="px-2 py-1.5 text-right tabular-nums">
                                    {b.uang ? uang(v, u.skala, u.mu) : b.persen ? persen(v, 1) : angka(v, 1)}
                                  </td>
                                )
                              })}
                            </tr>
                          ))}
                        </tbody>
                      </table>
                    </div>
                    <p className="mt-1 text-xs text-slate-400">Angka dalam mata uang laporan historis yang dipakai sebagai dasar; EPS dalam rupiah per lembar. Pertumbuhan dihitung terhadap laporan dasar apa adanya.</p>
                    {per.map((r) => (
                      <details key={String(r.id)} className="mt-2 rounded border border-slate-100 px-3 py-1.5">
                        <summary className="cursor-pointer text-sm font-medium text-slate-700">Asumsi & alasan — {s(r, 'skenario_display') || s(r, 'skenario')}</summary>
                        <Paragraf label="Pendapatan" teks={s(r, 'alasan_penjualan')} />
                        <Paragraf label="COGS" teks={s(r, 'alasan_cogs')} />
                        <Paragraf label="Laba bersih" teks={s(r, 'alasan_laba_bersih')} />
                      </details>
                    ))}
                  </Card>
                )
              })}
            </>
          )
        }}
      </Muat>
    </div>
  )
}

function KualitatifDaftar({ kode }: { kode: string }) {
  return (
    <Daftar kode={kode} resource="analisis-kualitatif" tambah="Tambah / ubah investment thesis & lampiran (Data Manual)"
      kosong="Belum ada investment thesis untuk emiten ini. Isi lewat Data Manual → Investment thesis; lampiran gambar/tautan lewat Lampiran investment thesis.">
      {(r) => {
        const lampiran = Array.isArray(r.lampiran) ? (r.lampiran as Rec[]) : []
        return (
          <Card
            judul={`Investment thesis · ${tanggal(s(r, 'tanggal_analisis'))}`}
            aksi={<div className="flex gap-2">{r.is_terbaru ? <Badge warna="biru">terbaru</Badge> : <Badge>arsip</Badge>}{s(r, 'tipe_moat_display') && <Badge warna="hijau">Moat: {s(r, 'tipe_moat_display')}</Badge>}</div>}
          >
            <Paragraf label="Tesis investasi" teks={s(r, 'tesis_investasi')} />
            <Paragraf label="Sumber moat" teks={s(r, 'sumber_moat')} />
            <Paragraf label="Kualitas manajemen" teks={s(r, 'kualitas_manajemen')} />
            <Paragraf label="Katalis" teks={s(r, 'katalis')} />
            <Paragraf label="Faktor risiko" teks={s(r, 'faktor_risiko')} />
            <Paragraf label="Kondisi tesis gugur" teks={s(r, 'kondisi_tesis_gugur')} />
            {lampiran.length > 0 && (
              <div className="mt-4">
                <div className="text-xs font-semibold uppercase tracking-wide text-slate-500">Lampiran ({lampiran.length})</div>
                <ul className="mt-2 grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
                  {lampiran.map((l, i) => (
                    <li key={String(l.id ?? i)} className="rounded-md border border-slate-100 p-2 text-sm">
                      <div className="font-medium">{s(l, 'judul')}</div>
                      {s(l, 'file_gambar') && (
                        <a href={s(l, 'file_gambar')} target="_blank" rel="noreferrer">
                          <img src={s(l, 'file_gambar')} alt={s(l, 'judul')} className="mt-1 max-h-48 rounded border border-slate-200 object-contain" />
                        </a>
                      )}
                      {s(l, 'url_tautan') && <a href={s(l, 'url_tautan')} target="_blank" rel="noreferrer" className="mt-1 block break-all text-xs text-sky-700 hover:underline">{s(l, 'url_tautan')}</a>}
                    </li>
                  ))}
                </ul>
              </div>
            )}
          </Card>
        )
      }}
    </Daftar>
  )
}

function Teknikal({ kode }: { kode: string }) {
  return (
    <Daftar kode={kode} resource="teknikal" tambah="Tambah / ubah analisis teknikal (Data Manual)"
      kosong="Belum ada analisis teknikal untuk emiten ini. Isi lewat Data Manual → Analisis teknikal.">
      {(r) => (
        <Card judul={`Teknikal · ${tanggal(s(r, 'tanggal_analisis'))} · ${s(r, 'timeframe_display') || s(r, 'timeframe')}`}
          aksi={<Badge warna={s(r, 'status') === 'AKTIF' ? 'biru' : 'abu'}>{s(r, 'status_display') || s(r, 'status')}</Badge>}>
          <Kv data={r} sembunyi={['emiten', 'emiten_kode', 'indikator_catatan', 'gambar_grafik', 'tanggal_analisis', 'timeframe', 'timeframe_display', 'status', 'status_display']} />
          <Paragraf label="Catatan indikator" teks={s(r, 'indikator_catatan')} />
          {s(r, 'gambar_grafik') && (
            <a href={s(r, 'gambar_grafik')} target="_blank" rel="noreferrer">
              <img src={s(r, 'gambar_grafik')} alt="Grafik" className="mt-3 max-h-80 rounded border border-slate-200 object-contain" />
            </a>
          )}
        </Card>
      )}
    </Daftar>
  )
}

function Bandar({ kode }: { kode: string }) {
  return (
    <Daftar kode={kode} resource="bandarmologi" tambah="Tambah / ubah bandarmologi (Data Manual)"
      kosong="Belum ada analisis bandarmologi untuk emiten ini. Isi lewat Data Manual → Bandarmologi.">
      {(r) => (
        <Card judul={`Bandarmologi · ${tanggal(s(r, 'tanggal_analisis'))}`}
          aksi={<Badge warna="biru">{s(r, 'fase_bandar_display') || s(r, 'fase_bandar')}</Badge>}>
          <Kv data={r} sembunyi={['emiten', 'emiten_kode', 'kesimpulan', 'tanggal_analisis', 'fase_bandar', 'fase_bandar_display']} />
          <Paragraf label="Kesimpulan" teks={s(r, 'kesimpulan')} />
        </Card>
      )}
    </Daftar>
  )
}

/** Satu bagian analisis tersimpan (Data Manual). Pilihan bagian ada di sub-tab Valuasi & analisis pada halaman emiten. */
export default function AnalisisPanel({ kode, bagian, emitenId = null }: { kode: string; bagian: BagianAnalisis; emitenId?: number | null }) {
  return (
    <div className="space-y-4">
      {bagian === 'valuasi' && <Valuasi kode={kode} emitenId={emitenId} />}
      {bagian === 'proyeksi' && <Proyeksi kode={kode} />}
      {bagian === 'kualitatif' && <KualitatifDaftar kode={kode} />}
      {bagian === 'teknikal' && <Teknikal kode={kode} />}
      {bagian === 'bandar' && <Bandar kode={kode} />}
    </div>
  )
}
