# Frontend Monitor Saham

React 18 + TypeScript + Vite 5 + Tailwind 3.4 + TanStack Query 5 + axios + lucide-react.

## Menjalankan (butuh Node.js 18+)

Terminal 1 — backend Django:

    python manage.py runserver

Terminal 2 — frontend (di folder ini):

    npm install
    npm run dev

Buka http://localhost:5173. Permintaan ke `/api` dan `/media` otomatis diteruskan ke Django di
127.0.0.1:8000 (lihat `vite.config.ts`), jadi tidak perlu mengatur CORS.

## Struktur

    src/
      main.tsx, App.tsx      pintu masuk + pemilih halaman (router hash: #/emiten/BBCA)
      lib/                   api.ts (axios), format.ts (angka/tanggal id-ID), router.ts,
                             types.ts (bentuk data), resources.ts (daftar 32 endpoint + peta relasi form)
      hooks/useApi.ts        semua pengambilan data (React Query)
      components/            Layout, ui (Card/Badge/Tabs...), LineChart (SVG), DataTable, Kv, ResourceForm
      pages/                 Dashboard, EmitenList, EmitenDetail, Watchlist, MakroSektor, Banding, Data

## Menambah data
Menu **Data Manual** membuat formulir otomatis dari skema backend (HTTP OPTIONS), jadi model baru yang
ditambahkan di backend dan didaftarkan di router cukup ditambah satu baris di `lib/resources.ts` (SUMBER).
Jika model baru punya field relasi (FK/M2M), tambahkan juga di `RELASI` (dan `MULTI` untuk M2M).
