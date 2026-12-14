import { fileURLToPath, URL } from 'node:url'
import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

// Semua permintaan /api dan /media diteruskan ke Django, jadi tidak perlu CORS saat pengembangan.
const DJANGO = 'http://127.0.0.1:8000'

export default defineConfig({
  plugins: [react()],
  resolve: {
    alias: { '@': fileURLToPath(new URL('./src', import.meta.url)) },
  },
  server: {
    port: 5173,
    // Penting: tanpa ini middleware CORS bawaan Vite menjawab permintaan OPTIONS sendiri (kosong) sehingga
    // skema formulir dari Django tidak pernah sampai. Proxy sudah satu-asal, jadi CORS tidak diperlukan.
    cors: false,
    proxy: {
      '/api': { target: DJANGO, changeOrigin: true },
      '/media': { target: DJANGO, changeOrigin: true },
    },
  },
})