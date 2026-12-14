import colors from 'tailwindcss/colors'
import plugin from 'tailwindcss/plugin'

/**
 * Tema gelap: setiap warna (slate, putih, dan warna aksen) dipetakan ke variabel CSS.
 * Mode terang memakai palet Tailwind biasa; di bawah kelas `.dark` skalanya dibalik (50 <-> 950, 100 <-> 900, ...),
 * sehingga kelas yang sudah ada (bg-white, text-slate-500, bg-emerald-100, ...) otomatis menyesuaikan tanpa `dark:`.
 */
const KELUARGA = ['slate', 'red', 'orange', 'amber', 'yellow', 'lime', 'green', 'emerald', 'teal', 'cyan', 'sky', 'blue',
  'indigo', 'violet', 'purple', 'fuchsia', 'pink', 'rose']
const TINGKAT = ['50', '100', '200', '300', '400', '500', '600', '700', '800', '900', '950']

const rgb = (hex) => {
  const h = hex.replace('#', '')
  return [0, 2, 4].map((i) => parseInt(h.slice(i, i + 2), 16)).join(' ')
}
const v = (nama) => `rgb(var(--c-${nama}) / <alpha-value>)`

const terang = { '--c-white': rgb('#ffffff') }
const gelap = { '--c-white': rgb(colors.slate[900]) }          // permukaan kartu
const palet = { white: v('white'), black: colors.black, transparent: 'transparent', current: 'currentColor' }

for (const k of KELUARGA) {
  palet[k] = {}
  TINGKAT.forEach((t, i) => {
    palet[k][t] = v(`${k}-${t}`)
    terang[`--c-${k}-${t}`] = rgb(colors[k][t])
    gelap[`--c-${k}-${t}`] = rgb(colors[k][TINGKAT[TINGKAT.length - 1 - i]])
  })
}
// Latar halaman (slate-50) lebih gelap dari kartu (white); garis tipis tetap terlihat.
gelap['--c-slate-50'] = rgb('#0b1220')
gelap['--c-slate-100'] = rgb('#1a2436')

/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{ts,tsx}'],
  darkMode: 'class',
  safelist: ['dark'],
  theme: { colors: palet, extend: {} },
  plugins: [
    plugin(({ addBase }) => {
      addBase({
        ':root': { ...terang, colorScheme: 'light' },
        ':root.dark': { ...gelap, colorScheme: 'dark' },
      })
    }),
  ],
}
