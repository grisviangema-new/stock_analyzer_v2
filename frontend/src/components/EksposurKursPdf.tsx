import { Badge, Card } from '@/components/ui'
import { angka, uang } from '@/lib/format'
import type { KursPdf } from '@/lib/types'

const KOTAK = 'rounded-lg border border-slate-200 px-3 py-2.5'

function Tingkat({ teks, warna }: { teks: string; warna: 'hijau' | 'kuning' | 'abu' }) {
  return <Badge warna={warna}>{teks}</Badge>
}

/** Satu tanda +/− berwarna untuk dampak ke laba/nilai posisi. */
function Dampak({ v, mu }: { v: number; mu: string }) {
  return <b className={v >= 0 ? 'text-emerald-700' : 'text-rose-600'}>{v >= 0 ? '+' : '−'}{uang(Math.abs(v), 1, mu)}</b>
}

/**
 * Eksposur kurs menurut catatan PDF, disusun dari yang paling bisa diandalkan:
 * 1) sensitivitas yang dihitung perusahaan sendiri, 2) posisi moneter neto per mata uang, 3) komposisi pendapatan & pernyataan manajemen.
 */
export default function EksposurKursPdf({ k, periode, galat }: { k: KursPdf | null | undefined; periode?: string; galat?: string | null }) {
  if (!k) {
    return galat ? (
      <p className="rounded border border-amber-200 bg-amber-50 px-3 py-2 text-xs text-amber-900">
        Ringkasan kurs dari PDF gagal dibuat: {galat}
      </p>
    ) : null
  }
  const mu = k.mata_uang_pelapor ?? 'IDR'
  const m = k.manajemen
  const p = k.posisi
  const pd = k.pendapatan
  const pn = k.pernyataan
  return (
    <Card judul={<>Eksposur kurs menurut catatan PDF{periode ? ` · ${periode}` : ''}</>} aksi={<Badge warna="hijau">angka dari laporan</Badge>}>
      <div className="space-y-3">
        {k.kesimpulan && <p className="text-sm text-slate-700">{k.kesimpulan}</p>}

        {m && (
          <div className={KOTAK}>
            <div className="mb-1 flex flex-wrap items-center gap-2 text-xs font-medium text-slate-600">
              1. Sensitivitas yang dihitung perusahaan{' '}
              {m.bentuk === 'tabel'
                ? <Tingkat teks="andal (dari tabel; arah kenaikan diartikan sebagai rupiah melemah)" warna="hijau" />
                : <Tingkat teks="paling andal" warna="hijau" />}
            </div>
            <div className="flex flex-wrap gap-x-6 gap-y-1 text-sm tabular-nums">
              <span>Rupiah melemah {angka(m.persen, 0)}%: <Dampak v={m.melemah} mu={mu} />
                {m.melemah_laba_bersih_persen !== null && <span className="ml-1 text-xs text-slate-500">({angka(m.melemah_laba_bersih_persen, 1)}% laba bersih)</span>}
              </span>
              <span>Rupiah menguat {angka(m.persen, 0)}%: <Dampak v={m.menguat} mu={mu} />
                {m.menguat_laba_bersih_persen !== null && <span className="ml-1 text-xs text-slate-500">({angka(m.menguat_laba_bersih_persen, 1)}% laba bersih)</span>}
              </span>
            </div>
            <p className="mt-1 text-xs text-slate-500">
              Sasaran: {m.sasaran ?? 'laba'}. Satuan angka mengikuti laporan.
              {m.pembanding && m.pembanding.rendah !== null && m.pembanding.tinggi !== null && (
                <> Periode pembanding: −{uang(m.pembanding.rendah, 1, mu)} / +{uang(m.pembanding.tinggi, 1, mu)}.</>
              )}
              {' '}Angka resmi dari catatan manajemen risiko, sudah memperhitungkan semua eksposur dan pajak menurut perusahaan.
            </p>
          </div>
        )}

        {p && (
          <div className={KOTAK}>
            <div className="mb-1 flex flex-wrap items-center gap-2 text-xs font-medium text-slate-600">
              2. Posisi moneter neto {p.nama} <Tingkat teks="andal sebagai arah" warna="kuning" />
            </div>
            <p className="text-sm">
              {p.arah === 'ASET' ? 'Aset' : 'Liabilitas'} {p.hanya_aset ? 'moneter valas (liabilitas tidak diungkap)' : 'bersih'} <b>{uang(Math.abs(p.neto), 1, mu)}</b>
              {p.periode ? <span className="text-xs text-slate-500"> (posisi {p.periode})</span> : null}. Bila rupiah melemah:
            </p>
            <div className="mt-1 flex flex-wrap gap-x-6 gap-y-1 text-sm tabular-nums">
              {p.dampak.map((d, i) => (
                <span key={d.rupiah_melemah_persen}>{d.rupiah_melemah_persen}%: <Dampak v={d.dampak} mu={mu} />
                  {p.dampak_laba_bersih_persen && <span className="ml-1 text-xs text-slate-500">({angka(p.dampak_laba_bersih_persen[i], 1)}% laba bersih)</span>}
                </span>
              ))}
            </div>
            {p.per_mata_uang.length > 0 && (
              <div className="mt-2 flex flex-wrap gap-x-4 gap-y-0.5 text-xs text-slate-600">
                {p.per_mata_uang.map((x) => (
                  <span key={x.kode} className="tabular-nums">{x.kode}: <b className={(x.neto_eq ?? 0) < 0 ? 'text-rose-600' : ''}>{x.neto_eq === null ? '—' : uang(x.neto_eq, 1, mu)}</b></span>
                ))}
              </div>
            )}
            <p className="mt-1 text-xs text-slate-500">
              Hanya mengukur selisih aset dan liabilitas moneter pada tanggal laporan (kas, piutang, utang, pinjaman). Pendapatan dan biaya operasional di luar posisi ini
              tidak ikut dihitung, jadi dampak ke laba bisa berbeda dari angka perusahaan di atas.
            </p>
          </div>
        )}

        {(pd || pn) && (
          <div className={KOTAK}>
            <div className="mb-1 flex flex-wrap items-center gap-2 text-xs font-medium text-slate-600">
              3. Komposisi pendapatan & pernyataan manajemen <Tingkat teks="indikasi" warna="abu" />
            </div>
            {pd && pd.ekspor_persen !== null && (
              <p className="text-sm">
                Ekspor <b>{angka(pd.ekspor_persen, 1)}%</b> · domestik <b>{angka(pd.domestik_persen ?? 0, 1)}%</b>
                {pd.tidak_dirinci_persen ? <> · tidak dirinci {angka(pd.tidak_dirinci_persen, 1)}%</> : null}
                <span className="text-xs text-slate-500"> (mata uang penagihan tidak diungkap per baris; ekspor umumnya dalam dolar)</span>
              </p>
            )}
            {pn && pn.lindung_alami && (
              <p className="mt-1 text-sm">
                Manajemen menyatakan lindung nilai alami{pn.dominan ? <> (pendapatan dan biaya operasi terutama dalam {pn.dominan})</> : null}
                {pn.rupiah_diakui && pn.rupiah_diakui.length > 0 ? <>; eksposur rupiah: {pn.rupiah_diakui.join(', ')}</> : null}.
                {pn.ada_derivatif ? ' Perusahaan juga memakai derivatif.' : ''}
              </p>
            )}
            {pn?.kutipan && (
              <details className="mt-1 text-xs text-slate-500">
                <summary className="cursor-pointer">Kutipan catatan</summary>
                <p className="mt-1 whitespace-pre-wrap">{pn.kutipan}</p>
              </details>
            )}
          </div>
        )}

        {k.peringatan.length > 0 && (
          <div className="flex flex-wrap gap-2">{k.peringatan.map((x) => <Badge key={x} warna="kuning">{x}</Badge>)}</div>
        )}
        <p className="text-xs text-slate-400">
          Dibaca dari teks PDF{k.satuan_pdf && k.satuan_pdf !== 1 ? ` (angka tercetak dalam ${k.satuan_pdf === 1000 ? 'ribuan' : k.satuan_pdf === 1e6 ? 'jutaan' : `satuan ×${k.satuan_pdf}`}, sudah dikonversi)` : ''}.
          Bandingkan dengan teks asli catatan di bagian bawah bila ada angka yang janggal.
        </p>
      </div>
    </Card>
  )
}
