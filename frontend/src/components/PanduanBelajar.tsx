import { useState } from 'react'
import { Badge, Card, SubTabs } from '@/components/ui'
import { href } from '@/lib/router'
import { JALUR, RUTINITAS, type TingkatBelajar } from '@/lib/panduanBelajar'

const KUNCI = 'panduan-belajar-selesai'
const WARNA_TINGKAT: Record<TingkatBelajar, 'hijau' | 'kuning' | 'merah'> = { Dasar: 'hijau', Menengah: 'kuning', Lanjut: 'merah' }

function bacaSelesai(): Record<string, boolean> {
  try {
    const t = localStorage.getItem(KUNCI)
    return t ? (JSON.parse(t) as Record<string, boolean>) : {}
  } catch { return {} }
}

function Daftar({ item }: { item: string[] }) {
  return (
    <ul className="list-disc space-y-1 pl-5 text-sm leading-relaxed text-slate-700">
      {item.map((x) => <li key={x}>{x}</li>)}
    </ul>
  )
}

export default function PanduanBelajar() {
  const [pilih, setPilih] = useState(JALUR[0].id)
  const [selesai, setSelesai] = useState<Record<string, boolean>>(bacaSelesai)
  const j = JALUR.find((x) => x.id === pilih) ?? JALUR[0]

  const ubah = (k: string) => {
    const baru = { ...selesai, [k]: !selesai[k] }
    setSelesai(baru)
    try { localStorage.setItem(KUNCI, JSON.stringify(baru)) } catch { /* abaikan */ }
  }
  const jumlah = (id: string) => {
    const jj = JALUR.find((x) => x.id === id)!
    return jj.topik.filter((t) => selesai[`${id}:${t.judul}`]).length
  }

  return (
    <div className="space-y-4">
      <Card judul="Cara memakai panduan ini">
        <p className="text-sm leading-relaxed text-slate-700">
          Kerjakan per jalur dari tingkat Dasar ke Lanjut. Setiap topik punya latihan yang langsung memakai data di app ini; centang topik
          setelah latihannya selesai dan Anda bisa menjelaskannya dengan kata-kata sendiri. Urutan yang disarankan: Mikro → Laporan keuangan →
          Valuasi → Makro → Portofolio, sambil membaca jalur Psikologi sejak awal.
        </p>
      </Card>

      <SubTabs
        tabs={JALUR.map((x) => ({ id: x.id, label: `${x.nama} (${jumlah(x.id)}/${x.topik.length})` }))}
        aktif={j.id}
        onPilih={setPilih}
      />

      <Card judul={j.nama}>
        <p className="text-sm text-slate-700">{j.tujuan}</p>
      </Card>

      {j.topik.map((t) => {
        const k = `${j.id}:${t.judul}`
        return (
          <Card key={k}
            judul={
              <label className="flex cursor-pointer items-center gap-2">
                <input type="checkbox" checked={!!selesai[k]} onChange={() => ubah(k)} />
                <span className={selesai[k] ? 'text-slate-400 line-through' : ''}>{t.judul}</span>
              </label>
            }
            aksi={<Badge warna={WARNA_TINGKAT[t.tingkat]}>{t.tingkat}</Badge>}>
            <div className="text-xs font-semibold uppercase tracking-wide text-slate-500">Yang perlu dipahami</div>
            <div className="mt-1"><Daftar item={t.pahami} /></div>
            <div className="mt-3 rounded-md border border-slate-200 bg-slate-50 px-3 py-2 text-sm text-slate-700">
              <span className="font-medium">Latihan: </span>{t.latihan}
              {t.tautan && <> <a className="text-sky-700 hover:underline" href={href(t.tautan)}>Buka di app →</a></>}
            </div>
          </Card>
        )
      })}

      <div className="grid gap-4 md:grid-cols-2">
        <Card judul="Bacaan yang disarankan"><Daftar item={j.bacaan} /></Card>
        <Card judul="Sumber data & informasi"><Daftar item={j.sumber} /></Card>
      </div>

      <Card judul="Rutinitas belajar">
        <div className="grid gap-4 md:grid-cols-3">
          {RUTINITAS.map((r) => (
            <div key={r.kapan}>
              <div className="mb-1 text-sm font-medium text-slate-800">{r.kapan}</div>
              <Daftar item={r.isi} />
            </div>
          ))}
        </div>
      </Card>
      <p className="text-xs text-slate-400">Centang hanya tersimpan di browser ini sebagai pengingat pribadi.</p>
    </div>
  )
}
