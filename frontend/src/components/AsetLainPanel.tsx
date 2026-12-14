import { useState } from 'react'
import { Pencil, Plus, Trash2, X } from 'lucide-react'
import { useDaftar, useSimpan } from '@/hooks/useApi'
import { ApiError } from '@/lib/api'
import { Badge, Button, Card, ErrorBox, Judul, Muat, Stat } from '@/components/ui'
import { BadgePeringatan, INPUT, Kolom } from '@/components/FormBantu'
import { angka, persen, rupiah, tanggal, warnaTanda } from '@/lib/format'
import { angkaInput, teksInput } from '@/lib/rencanaHitung'
import type { AsetLain, JenisAsetLain, PosisiPortofolio } from '@/lib/types'

/** Isian yang relevan per jenis aset; yang tidak relevan disembunyikan agar form tetap ringkas. */
const JENIS: Record<JenisAsetLain, {
  label: string; jumlah: string; harga?: string; bunga?: boolean; modal?: boolean; mataUang: string; pajak?: string; contoh: string
}> = {
  KAS: { label: 'Kas / tabungan', jumlah: 'Saldo', mataUang: 'IDR', contoh: 'Tabungan BCA, RDN, dompet digital' },
  VALAS: { label: 'Valuta asing (USD, dll.)', jumlah: 'Jumlah uang', mataUang: 'USD', modal: true, contoh: 'USD tunai, rekening USD' },
  DEPOSITO: { label: 'Deposito', jumlah: 'Pokok', bunga: true, mataUang: 'IDR', pajak: '20', contoh: 'Deposito Mandiri 3 bulan' },
  OBLIGASI: { label: 'Obligasi / SBN / sukuk', jumlah: 'Nominal', bunga: true, modal: true, mataUang: 'IDR', pajak: '10', contoh: 'ORI025, SR020, obligasi korporasi' },
  REKSADANA: { label: 'Reksa dana', jumlah: 'Jumlah unit', harga: 'NAB per unit', modal: true, mataUang: 'IDR', contoh: 'RD pasar uang, RD pendapatan tetap' },
  EMAS: { label: 'Emas', jumlah: 'Berat (gram)', harga: 'Harga per gram', modal: true, mataUang: 'IDR', contoh: 'Antam 10 gr, tabungan emas' },
  KRIPTO: { label: 'Kripto', jumlah: 'Jumlah koin', harga: 'Harga per koin', modal: true, mataUang: 'IDR', contoh: 'BTC, ETH' },
  LAINNYA: { label: 'Lainnya', jumlah: 'Jumlah', harga: 'Harga per unit (opsional)', bunga: true, modal: true, mataUang: 'IDR', contoh: 'Properti, piutang, P2P' },
}
const URUTAN = Object.keys(JENIS) as JenisAsetLain[]

const WARNA_KELAS: Record<string, string> = {
  Saham: 'bg-sky-500', KAS: 'bg-emerald-500', VALAS: 'bg-teal-500', DEPOSITO: 'bg-indigo-500', OBLIGASI: 'bg-violet-500',
  REKSADANA: 'bg-fuchsia-500', EMAS: 'bg-amber-500', KRIPTO: 'bg-orange-500', LAINNYA: 'bg-slate-400',
}

function FormAset({ awal, onTutup }: { awal: AsetLain | null; onTutup: () => void }) {
  const { simpan } = useSimpan('aset-lain')
  const [jenis, setJenis] = useState<JenisAsetLain>(awal?.jenis ?? 'KAS')
  const k = JENIS[jenis]
  const [nama, setNama] = useState(awal?.nama ?? '')
  const [institusi, setInstitusi] = useState(awal?.institusi ?? '')
  const [mu, setMu] = useState(awal?.mata_uang ?? k.mataUang)
  const [jumlah, setJumlah] = useState(awal ? teksInput(awal.jumlah) : '')
  const [harga, setHarga] = useState(awal ? teksInput(awal.harga_per_unit) : '')
  const [kurs, setKurs] = useState(awal ? teksInput(awal.kurs_idr) : '')
  const [modal, setModal] = useState(awal ? teksInput(awal.nilai_modal_idr) : '')
  const [bunga, setBunga] = useState(awal ? teksInput(awal.bunga_persen) : '')
  const [pajak, setPajak] = useState(awal ? teksInput(awal.pajak_bunga_persen) : (k.pajak ?? ''))
  const [mulai, setMulai] = useState(awal?.tanggal_mulai ?? '')
  const [tempo, setTempo] = useState(awal?.tanggal_jatuh_tempo ?? '')
  const [catatan, setCatatan] = useState(awal?.catatan ?? '')
  const galat = simpan.error instanceof ApiError ? simpan.error : null

  function gantiJenis(j: JenisAsetLain) {
    setJenis(j)
    if (!awal) {
      setMu(JENIS[j].mataUang)
      setPajak(JENIS[j].pajak ?? '')
    }
  }

  const muBesar = mu.trim().toUpperCase() || 'IDR'
  const valas = muBesar !== 'IDR'
  const nJumlah = angkaInput(jumlah)
  const nHarga = k.harga ? angkaInput(harga) : null
  const nKurs = valas ? angkaInput(kurs) : null
  const nilaiAsal = nJumlah !== null ? nJumlah * (nHarga ?? 1) : null
  const pratinjau = nilaiAsal === null ? null : valas ? (nKurs !== null ? nilaiAsal * nKurs : null) : nilaiAsal
  const lokal = {
    jumlah: nJumlah !== null && nJumlah < 0 ? 'Tidak boleh negatif.' : null,
    kurs: valas && nKurs === null ? 'Isi kurs ke Rupiah.' : null,
    mu: !/^[A-Za-z]{3}$/.test(mu.trim()) ? 'Kode 3 huruf, mis. IDR, USD.' : null,
    tempo: mulai && tempo && tempo <= mulai ? 'Harus setelah tanggal mulai.' : null,
  }
  const lengkap = nama.trim() !== '' && nJumlah !== null && !lokal.jumlah && !lokal.kurs && !lokal.mu && !lokal.tempo

  function kirim(e: React.FormEvent) {
    e.preventDefault()
    if (!lengkap) return
    const data = {
      jenis, nama: nama.trim(), institusi, mata_uang: muBesar, jumlah: nJumlah,
      harga_per_unit: nHarga,
      kurs_idr: nKurs,
      nilai_modal_idr: k.modal ? angkaInput(modal) : null,
      bunga_persen: k.bunga ? angkaInput(bunga) : null,
      pajak_bunga_persen: k.bunga ? angkaInput(pajak) : null,
      tanggal_mulai: mulai || null,
      tanggal_jatuh_tempo: k.bunga ? (tempo || null) : null,
      catatan,
    }
    simpan.mutate(awal ? { id: awal.id, data } : { data }, { onSuccess: onTutup })
  }

  return (
    <Card judul={awal ? `Ubah ${awal.nama}` : 'Tambah aset non-saham'}
      aksi={<button type="button" onClick={onTutup} aria-label="Tutup" className="text-slate-400 hover:text-slate-600"><X className="h-4 w-4" /></button>}>
      <form onSubmit={kirim} className="grid gap-3 md:grid-cols-4">
        <Kolom label="Jenis aset" galat={galat?.fields.jenis}>
          <select className={INPUT} value={jenis} onChange={(e) => gantiJenis(e.target.value as JenisAsetLain)}>
            {URUTAN.map((j) => <option key={j} value={j}>{JENIS[j].label}</option>)}
          </select>
        </Kolom>
        <Kolom label="Nama" galat={galat?.fields.nama} className="md:col-span-2">
          <input className={INPUT} value={nama} onChange={(e) => setNama(e.target.value)} placeholder={k.contoh} />
        </Kolom>
        <Kolom label="Bank / penerbit / tempat simpan" galat={galat?.fields.institusi}>
          <input className={INPUT} value={institusi} onChange={(e) => setInstitusi(e.target.value)} placeholder="opsional" />
        </Kolom>
        <Kolom label="Mata uang" galat={lokal.mu ?? galat?.fields.mata_uang}>
          <input className={INPUT} value={mu} maxLength={3} onChange={(e) => setMu(e.target.value.toUpperCase())} list="daftar-mata-uang" />
          <datalist id="daftar-mata-uang">{['IDR', 'USD', 'SGD', 'EUR', 'JPY', 'AUD', 'CNY', 'SAR'].map((m) => <option key={m} value={m} />)}</datalist>
        </Kolom>
        <Kolom label={`${k.jumlah}${k.harga ? '' : ` (${muBesar})`}`} galat={lokal.jumlah ?? galat?.fields.jumlah}>
          <input className={INPUT} inputMode="decimal" value={jumlah} onChange={(e) => setJumlah(e.target.value)} />
        </Kolom>
        {k.harga && (
          <Kolom label={`${k.harga} (${muBesar})`} galat={galat?.fields.harga_per_unit}>
            <input className={INPUT} inputMode="decimal" value={harga} onChange={(e) => setHarga(e.target.value)} placeholder="kosong = jumlah sudah berupa uang" />
          </Kolom>
        )}
        {valas && (
          <Kolom label={`Kurs: 1 ${muBesar} = Rp …`} galat={lokal.kurs ?? galat?.fields.kurs_idr}>
            <input className={INPUT} inputMode="decimal" value={kurs} onChange={(e) => setKurs(e.target.value)} placeholder="mis. 16300" />
          </Kolom>
        )}
        {k.modal && (
          <Kolom label="Modal awal (Rp)" galat={galat?.fields.nilai_modal_idr}>
            <input className={INPUT} inputMode="decimal" value={modal} onChange={(e) => setModal(e.target.value)} placeholder="opsional, untuk untung/rugi" />
          </Kolom>
        )}
        {k.bunga && (
          <>
            <Kolom label="Bunga / kupon per tahun (%)" galat={galat?.fields.bunga_persen}>
              <input className={INPUT} inputMode="decimal" value={bunga} onChange={(e) => setBunga(e.target.value)} placeholder="mis. 4,5" />
            </Kolom>
            <Kolom label="Pajak bunga (%)" galat={galat?.fields.pajak_bunga_persen}>
              <input className={INPUT} inputMode="decimal" value={pajak} onChange={(e) => setPajak(e.target.value)} />
            </Kolom>
            <Kolom label="Tanggal mulai / penempatan" galat={galat?.fields.tanggal_mulai}>
              <input type="date" className={INPUT} value={mulai} onChange={(e) => setMulai(e.target.value)} />
            </Kolom>
            <Kolom label="Tanggal jatuh tempo" galat={lokal.tempo ?? galat?.fields.tanggal_jatuh_tempo}>
              <input type="date" className={INPUT} value={tempo} onChange={(e) => setTempo(e.target.value)} />
            </Kolom>
          </>
        )}
        {!k.bunga && (
          <Kolom label="Tanggal beli / mulai" galat={galat?.fields.tanggal_mulai}>
            <input type="date" className={INPUT} value={mulai} onChange={(e) => setMulai(e.target.value)} />
          </Kolom>
        )}
        <Kolom label="Catatan" className="md:col-span-2">
          <input className={INPUT} value={catatan} onChange={(e) => setCatatan(e.target.value)} placeholder="opsional, mis. ARO, dana darurat" />
        </Kolom>
        <div className="flex flex-wrap items-center gap-2 md:col-span-4">
          <Button type="submit" disabled={!lengkap || simpan.isPending}>{simpan.isPending ? 'Menyimpan…' : 'Simpan'}</Button>
          <Button type="button" varian="abu" onClick={onTutup}>Batal</Button>
          <span className="text-xs text-slate-500">Nilai dalam Rupiah: <b>{pratinjau === null ? '—' : `Rp ${angka(pratinjau, 0)}`}</b></span>
        </div>
        {simpan.error && Object.keys(galat?.fields ?? {}).length === 0 && <div className="md:col-span-4"><ErrorBox error={simpan.error} /></div>}
      </form>
    </Card>
  )
}

/** Alokasi seluruh kekayaan: saham (nilai pasar portofolio) + tiap kelas aset non-saham. */
function Alokasi({ aset, saham }: { aset: AsetLain[]; saham: PosisiPortofolio[] }) {
  const nilaiSaham = saham.reduce((a, p) => a + (p.nilai_pasar ?? p.nilai_modal ?? 0), 0)
  const sahamTanpaHarga = saham.filter((p) => p.nilai_pasar === null).length
  const kelas = new Map<string, { label: string; nilai: number }>()
  if (nilaiSaham > 0) kelas.set('Saham', { label: 'Saham', nilai: nilaiSaham })
  let valas = 0
  for (const a of aset) {
    if (a.nilai_idr === null) continue
    const k = kelas.get(a.jenis) ?? { label: a.jenis_display, nilai: 0 }
    k.nilai += a.nilai_idr
    kelas.set(a.jenis, k)
    if (a.mata_uang !== 'IDR') valas += a.nilai_idr
  }
  const total = [...kelas.values()].reduce((a, k) => a + k.nilai, 0)
  const bunga = aset.reduce((a, x) => a + (x.bunga_bersih_per_tahun ?? 0), 0)
  if (total <= 0) return null
  const urut = [...kelas.entries()].sort((a, b) => b[1].nilai - a[1].nilai)
  return (
    <Card judul="Alokasi total kekayaan">
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <Stat label="Total kekayaan" nilai={rupiah(total)} />
        <Stat label="Saham" nilai={persen((nilaiSaham / total) * 100, 1)} sub={rupiah(nilaiSaham)} />
        <Stat label="Non-saham" nilai={persen(((total - nilaiSaham) / total) * 100, 1)} sub={rupiah(total - nilaiSaham)} />
        <Stat label="Eksposur mata uang asing" nilai={persen((valas / total) * 100, 1)} sub={bunga > 0 ? `bunga bersih ±${rupiah(bunga)}/tahun` : undefined} />
      </div>
      <div className="mt-4 flex h-3 overflow-hidden rounded bg-slate-100">
        {urut.map(([kode, k]) => <span key={kode} className={WARNA_KELAS[kode] ?? 'bg-slate-400'} style={{ width: `${(k.nilai / total) * 100}%` }} title={`${k.label}: ${persen((k.nilai / total) * 100, 1)}`} />)}
      </div>
      <ul className="mt-3 grid gap-1 sm:grid-cols-2">
        {urut.map(([kode, k]) => (
          <li key={kode} className="flex items-center gap-2 text-xs">
            <span className={`h-2.5 w-2.5 shrink-0 rounded-sm ${WARNA_KELAS[kode] ?? 'bg-slate-400'}`} />
            <span className="flex-1 truncate">{k.label}</span>
            <span className="tabular-nums text-slate-500">{rupiah(k.nilai)}</span>
            <span className="w-12 text-right tabular-nums font-medium">{persen((k.nilai / total) * 100, 1)}</span>
          </li>
        ))}
      </ul>
      {sahamTanpaHarga > 0 && <p className="mt-2 text-xs text-slate-500">{sahamTanpaHarga} posisi saham belum ada harga pasar, dihitung memakai modal.</p>}
    </Card>
  )
}

/** Aset non-saham (kas, valas, deposito, obligasi, reksa dana, emas, ...) + alokasi total bersama portofolio saham. */
export default function AsetLainPanel() {
  const q = useDaftar<AsetLain>('aset-lain')
  const saham = useDaftar<PosisiPortofolio>('posisi-portofolio')
  const { hapus } = useSimpan('aset-lain')
  const [form, setForm] = useState<'baru' | AsetLain | null>(null)
  const [konfirmasi, setKonfirmasi] = useState<number | null>(null)

  return (
    <section>
      <Judul aksi={form === null && <Button onClick={() => setForm('baru')}><Plus className="h-4 w-4" /> Tambah aset</Button>}>Kas, valas, deposito &amp; aset lain</Judul>
      {hapus.error && <ErrorBox error={hapus.error} />}
      {form !== null && (
        <div className="mb-4">
          <FormAset key={form === 'baru' ? 'baru' : form.id} awal={form === 'baru' ? null : form} onTutup={() => setForm(null)} />
        </div>
      )}
      <div className="space-y-4">
        <Alokasi aset={q.data ?? []} saham={saham.data ?? []} />
        <Muat q={q} kosong="Belum ada aset non-saham. Klik “Tambah aset” untuk mencatat kas, USD, deposito, obligasi, reksa dana, atau emas.">
          {(rows) => {
            const totalAset = rows.reduce((a, r) => a + (r.nilai_idr ?? 0), 0)
              + (saham.data ?? []).reduce((a, p) => a + (p.nilai_pasar ?? p.nilai_modal ?? 0), 0)
            return (
              <Card judul={`Aset non-saham (${rows.length})`}>
                <div className="overflow-x-auto">
                  <table className="w-full min-w-[60rem] text-left text-sm">
                    <thead>
                      <tr className="text-xs uppercase text-slate-500">
                        <th className="px-2 py-1">Aset</th>
                        <th className="px-2 py-1 text-right">Jumlah</th>
                        <th className="px-2 py-1 text-right">Nilai (Rp)</th>
                        <th className="px-2 py-1 text-right">Bobot</th>
                        <th className="px-2 py-1 text-right">Untung / rugi</th>
                        <th className="px-2 py-1 text-right">Bunga</th>
                        <th className="px-2 py-1 text-right">Jatuh tempo</th>
                        <th className="px-2 py-1 text-right">Aksi</th>
                      </tr>
                    </thead>
                    <tbody>
                      {[...rows].sort((a, b) => URUTAN.indexOf(a.jenis) - URUTAN.indexOf(b.jenis) || (b.nilai_idr ?? 0) - (a.nilai_idr ?? 0)).map((a) => (
                        <tr key={a.id} className="border-t border-slate-100 align-top">
                          <td className="px-2 py-2">
                            <Badge warna={a.jenis === 'KAS' ? 'hijau' : a.jenis === 'VALAS' ? 'biru' : a.jenis === 'EMAS' ? 'kuning' : 'abu'}>{a.jenis_display}</Badge>{' '}
                            <span className="font-medium">{a.nama}</span>
                            {a.institusi && <span className="text-slate-500"> · {a.institusi}</span>}
                            {a.catatan && <div className="text-xs text-slate-400">{a.catatan}</div>}
                            {a.peringatan && <div className="mt-1"><BadgePeringatan tingkat={a.peringatan_tingkat} teks={a.peringatan} /></div>}
                          </td>
                          <td className="px-2 py-2 text-right tabular-nums">
                            {angka(a.jumlah, a.harga_per_unit ? 4 : 2)} <span className="text-xs text-slate-500">{a.harga_per_unit ? 'unit' : a.mata_uang}</span>
                            {a.harga_per_unit && <div className="text-xs text-slate-400">@ {angka(a.harga_per_unit, 2)} {a.mata_uang}</div>}
                            {a.mata_uang !== 'IDR' && a.kurs_idr && <div className="text-xs text-slate-400">kurs {angka(a.kurs_idr, 0)}</div>}
                          </td>
                          <td className="px-2 py-2 text-right tabular-nums">{angka(a.nilai_idr, 0)}</td>
                          <td className="px-2 py-2 text-right tabular-nums">{a.nilai_idr !== null && totalAset > 0 ? persen((a.nilai_idr / totalAset) * 100, 1) : '—'}</td>
                          <td className={`px-2 py-2 text-right tabular-nums ${warnaTanda(a.untung_rugi)}`}>
                            {a.untung_rugi === null ? '—' : angka(a.untung_rugi, 0)}
                            {a.untung_rugi_persen !== null && <div className="text-xs">{persen(a.untung_rugi_persen, 1)}</div>}
                          </td>
                          <td className="px-2 py-2 text-right tabular-nums">
                            {a.bunga_persen ? `${angka(a.bunga_persen, 2)}%` : '—'}
                            {a.bunga_bersih_per_tahun !== null && <div className="text-xs text-slate-500" title="Bunga setelah pajak per tahun">{rupiah(a.bunga_bersih_per_tahun)}/thn</div>}
                            {a.bunga_berjalan !== null && <div className="text-xs text-emerald-700" title="Perkiraan bunga bersih yang sudah berjalan">+{rupiah(a.bunga_berjalan)} berjalan</div>}
                          </td>
                          <td className="px-2 py-2 text-right tabular-nums">
                            {a.tanggal_jatuh_tempo ? tanggal(a.tanggal_jatuh_tempo) : '—'}
                            {a.hari_ke_jatuh_tempo !== null && a.hari_ke_jatuh_tempo >= 0 && <div className="text-xs text-slate-500">{a.hari_ke_jatuh_tempo} hari lagi</div>}
                          </td>
                          <td className="px-2 py-2 text-right">
                            {konfirmasi === a.id ? (
                              <span className="inline-flex items-center gap-2 text-xs">
                                <span className="text-slate-600">Hapus {a.nama}?</span>
                                <Button varian="bahaya" className="!px-2 !py-0.5 text-xs" disabled={hapus.isPending}
                                  onClick={() => hapus.mutate(a.id, { onSettled: () => setKonfirmasi(null) })}>Ya, hapus</Button>
                                <Button varian="abu" className="!px-2 !py-0.5 text-xs" onClick={() => setKonfirmasi(null)}>Batal</Button>
                              </span>
                            ) : (
                              <span className="inline-flex items-center gap-1">
                                <button type="button" title={`Ubah ${a.nama}`} aria-label={`Ubah ${a.nama}`}
                                  className="rounded p-1 text-slate-400 hover:bg-sky-50 hover:text-sky-700" onClick={() => setForm(a)}><Pencil className="h-4 w-4" /></button>
                                <button type="button" title={`Hapus ${a.nama}`} aria-label={`Hapus ${a.nama}`}
                                  className="rounded p-1 text-slate-400 hover:bg-rose-50 hover:text-rose-600" onClick={() => setKonfirmasi(a.id)}><Trash2 className="h-4 w-4" /></button>
                              </span>
                            )}
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
                <p className="mt-3 text-xs text-slate-500">
                  Bobot = nilai aset ÷ total kekayaan (saham + non-saham). Valas dihitung memakai kurs yang Anda isi; perbarui kurs/NAB/harga emas sesekali.
                  Bunga berjalan adalah perkiraan setelah pajak, belum termasuk dalam nilai.
                </p>
              </Card>
            )
          }}
        </Muat>
      </div>
    </section>
  )
}
