# Contract Management BBT

Website pencatatan dan pemantauan kontrak (PKS) Badan Bank Tanah. Aturan proyek: `CLAUDE.md`.
Rancangan backend: `docs/RANCANGAN-BACKEND.md`.

## Menjalankan website

Website wajib memakai backend: masuk, sesi, profil, ganti kata sandi (fase 2), serta kontrak, dokumen, adendum,
dan riwayat (fase 3B, 26 Nov 2026), serta kelola akun di menu Admin dan email pengingat (fase 5) semuanya lewat API.
Akun dan kontrak contoh fiktif berasal dari `seed.py --contoh`. Yang masih di browser saja: notifikasi yang sudah
dibaca (fase 6). Email pengingat baru disimpan alamatnya; pengirimannya dibuat di fase 6.

Butuh dua terminal:

1. **Backend** (port 8000). Persiapan sekali saja ada di `backend/README.md` (`.env`, migrasi, `seed.py`).
   ```bash
   cd backend
   .venv/bin/uvicorn app.main:app --port 8000
   ```
2. **Frontend** (port 5173, tidak boleh pindah port karena backend hanya mengizinkan alamat ini).
   ```bash
   npm install
   npm run dev
   ```
   Buka `http://localhost:5173`.

- Alamat backend bawaan `http://localhost:8000`. Kalau berbeda, salin `.env.example` menjadi `.env.local` dan ubah
  `VITE_API_URL`. Saat build untuk server kantor, `VITE_API_URL` WAJIB diisi alamat backend yang sebenarnya.
- Akun contoh fiktif (sandi `contoh123`) hanya ada kalau `seed.py` sudah dijalankan dengan `--contoh` di database
  pengembangan (lihat `backend/README.md`). Jangan menjalankannya di database produksi.
- Uji frontend: `npm test` (Vitest, fungsi di `src/lib`). Uji backend: `cd backend && .venv/bin/pytest`.

---

## Catatan templat Vite


This template provides a minimal setup to get React working in Vite with HMR and some ESLint rules.

Currently, two official plugins are available:

- [@vitejs/plugin-react](https://github.com/vitejs/vite-plugin-react/blob/main/packages/plugin-react) uses [Oxc](https://oxc.rs)
- [@vitejs/plugin-react-swc](https://github.com/vitejs/vite-plugin-react/blob/main/packages/plugin-react-swc) uses [SWC](https://swc.rs/)

## React Compiler

The React Compiler is not enabled on this template because of its impact on dev & build performances. To add it, see [this documentation](https://react.dev/learn/react-compiler/installation).

## Expanding the ESLint configuration

If you are developing a production application, we recommend updating the configuration to enable type-aware lint rules:

```js
export default defineConfig([
  globalIgnores(['dist']),
  {
    files: ['**/*.{ts,tsx}'],
    extends: [
      // Other configs...

      // Remove tseslint.configs.recommended and replace with this
      tseslint.configs.recommendedTypeChecked,
      // Alternatively, use this for stricter rules
      tseslint.configs.strictTypeChecked,
      // Optionally, add this for stylistic rules
      tseslint.configs.stylisticTypeChecked,

      // Other configs...
    ],
    languageOptions: {
      parserOptions: {
        project: ['./tsconfig.node.json', './tsconfig.app.json'],
        tsconfigRootDir: import.meta.dirname,
      },
      // other options...
    },
  },
])

```

You can also install [eslint-plugin-react-x](https://npmx.dev/package/eslint-plugin-react-x) and [eslint-plugin-react-dom](https://npmx.dev/package/eslint-plugin-react-dom) for React-specific lint rules:

```js
// eslint.config.js
import reactX from 'eslint-plugin-react-x'
import reactDom from 'eslint-plugin-react-dom'

export default defineConfig([
  globalIgnores(['dist']),
  {
    files: ['**/*.{ts,tsx}'],
    extends: [
      // Other configs...
      // Enable lint rules for React
      reactX.configs['recommended-typescript'],
      // Enable lint rules for React DOM
      reactDom.configs.recommended,
    ],
    languageOptions: {
      parserOptions: {
        project: ['./tsconfig.node.json', './tsconfig.app.json'],
        tsconfigRootDir: import.meta.dirname,
      },
      // other options...
    },
  },
])

```
