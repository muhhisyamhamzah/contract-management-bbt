import { defineConfig } from 'vitest/config'
import react from '@vitejs/plugin-react'
import tailwindcss from '@tailwindcss/vite'

export default defineConfig({
  plugins: [react(), tailwindcss()],
  // Port tetap 5173: backend hanya mengizinkan alamat ini (ASAL_FRONTEND, CORS).
  // strictPort membuat Vite berhenti dengan pesan jelas, bukan diam-diam pindah ke 5174.
  server: { port: 5173, strictPort: true },
  // Uji fungsi murni (npm test). Lingkungan node: tanpa DOM, jadi yang diuji hanya src/lib.
  test: { environment: 'node', include: ['src/**/*.test.ts'] },
})
