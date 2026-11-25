# Fase 2: Halaman Masuk, sesi, dan Profil lewat API — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Masuk, memulihkan sesi saat halaman dimuat ulang, ubah profil, dan ganti kata sandi di website memakai backend fase 1 (`/api/auth/*`), bukan akun contoh di memori.

**Architecture:** Satu klien API kecil (`src/lib/api.ts`, pola `sismon_bank_tanah/src/lib/api.ts`) menyimpan token di `sessionStorage`, membaca bentuk galat `{detail, kode, kolom?, sisaPercobaan?, sisaDetik?}`, dan memberi tahu `PenyediaData` saat sesi habis (401). `PenyediaData` menjadi pemilik `pengguna` dari API; kontrak, daftar akun, dan riwayat tetap data contoh di memori sampai fase 3 dan 5. Fungsi murni (klien API, pemetaan galat) diuji dengan Vitest; halaman diperiksa di browser dengan backend menyala.

**Tech Stack:** React 19, TypeScript 6, Vite 8, react-router-dom 7, Vitest 5 (baru, devDependency saja). Backend: FastAPI fase 1 di `backend/`.

**Spec:** `docs/RANCANGAN-BACKEND.md` (bagian 2 aturan umum API, bagian 4 "Masuk dan akun sendiri", bagian 8 langkah 2). Bentuk jawaban backend nyata: `backend/app/schemas.py`, `backend/app/galat.py`, `backend/app/routers/auth.py`.

## Global Constraints

- Keputusan Hisyam (25 Nov 2026): **mode contoh untuk masuk dihapus; website wajib backend.** Tidak ada jalur cadangan tanpa API untuk masuk, sesi, profil, dan sandi.
- Pustaka baru yang diizinkan HANYA `vitest` (devDependency). "Jangan menambah library baru tanpa bertanya dulu." Jangan pasang jsdom, testing-library, atau axios. Jangan pakai `--force` atau `--legacy-peer-deps`. Jangan menjalankan `npm audit fix --force`.
- "JANGAN commit atau push tanpa izin Hisyam." Commit lokal per task sesuai langkah rencana ini; push tidak termasuk.
- Jangan commit `.env`, `.env.local`, atau `node_modules`. Jangan menampilkan isi `backend/.env` di chat.
- Data contoh selalu fiktif dan memakai kata "Contoh". Jangan memakai isi PKS asli.
- UI berbahasa Indonesia. Teks minimal kontras 4.5:1, garis isian dan ikon 3:1. Pakai token warna di `src/index.css`, jangan kode hex di komponen.
- Semua alamat API diawali `/api`. Field camelCase. `id` string. Header `Authorization: Bearer <token>` kecuali `POST /api/auth/masuk`.
- Token hanya di `sessionStorage` dengan kunci `cm-bbt-token` (hilang saat tab ditutup, tidak ada "ingat saya"). Jangan pernah menyimpan kata sandi di browser.
- Alamat backend dari `import.meta.env.VITE_API_URL`, bawaan `http://localhost:8000`, garis miring akhir dibuang.
- Dev server tetap di port 5173 (`strictPort: true`), karena `ASAL_FRONTEND` backend (CORS) hanya mengizinkan `http://localhost:5173`.
- Kerja langsung di `main` (CLAUDE.md, 23 Nov 2026).
- Pengingat: jangan menjalankan panel dan terminal Claude bersamaan di project yang sama.

## Review Focus

1. **Backend mati atau jaringan putus saat menekan Masuk.** Pengguna melihat "Tidak bisa terhubung ke server. Pastikan backend sudah berjalan, lalu coba lagi.", tombol bisa ditekan lagi, dan tidak ada galat merah di konsol yang membuat halaman macet. Diuji di Task 1 (`gagal jaringan`) dan Task 4 (browser).
2. **Memuat ulang halaman dengan token yang sudah tidak berlaku** (kedaluwarsa, sandi diganti di perangkat lain, akun dinonaktifkan). Pengguna diarahkan sekali ke /masuk dengan pesan "Sesi Anda sudah berakhir. Masuk lagi untuk melanjutkan.", tanpa putaran pengalihan tanpa akhir dan tanpa sekilas halaman Beranda. Diuji di Task 1 (`401 dengan token`) dan Task 4.
3. **Tombol Masuk ditekan dua kali cepat** (atau Enter berulang). Hanya satu permintaan terkirim, sehingga satu salah ketik tidak memakan dua jatah percobaan. Diuji di Task 4.
4. **Jawaban galat yang bukan JSON** (502 HTML dari proxy atau server). Pesan umum yang bisa dibaca, bukan "Unexpected token <". Diuji di Task 1.
5. **`sessionStorage` tidak bisa dipakai** (mode privat sebagian browser melempar galat). Website tidak putih kosong; masuk tetap berjalan untuk tab itu (token disimpan di memori). Diuji di Task 1.

---

## File Structure

- Create `src/lib/api.ts`: alamat backend, penyimpanan token, `GalatApi`, `api()`, langganan sesi habis, `pesanGalat`, `pesanKolom`.
- Create `src/lib/api.test.ts`
- Create `src/lib/sesi.ts`: `hasilMasukDariGalat()` (galat API → `HasilMasuk`).
- Create `src/lib/sesi.test.ts`
- Create `src/env.d.ts`: tipe `VITE_API_URL`.
- Create `.env.example`: contoh `VITE_API_URL`.
- Modify `package.json` (vitest, skrip `test`), `vite.config.ts` (port, blok `test`).
- Modify `src/lib/data.ts`: tipe `masuk`, `ubahProfil`, `gantiSandi` menjadi async; tambah `sesiDimuat`, `pesanSesi`; hapus `LAMA_KUNCI_DETIK`.
- Modify `src/types/kontrak.ts`: `Akun.sandi` menjadi opsional.
- Modify `src/components/PenyediaData.tsx`: sesi lewat API.
- Modify `src/pages/Masuk.tsx`: async, status memproses, pesan sesi, kotak akun contoh dibuang.
- Modify `src/components/TataLetakWebsite.tsx`: penanda "Memeriksa sesi…".
- Modify `src/pages/Profil.tsx`: simpan profil dan sandi async dengan galat dari API.
- Modify `src/pages/Admin.tsx`: penanda "diri sendiri" membandingkan email.
- Modify `README.md`, `docs/RANCANGAN-BACKEND.md` (status langkah 2).

---

### Task 1: Vitest dan klien API

**Files:**
- Modify: `package.json`, `vite.config.ts`
- Create: `src/env.d.ts`, `.env.example`, `src/lib/api.ts`
- Test: `src/lib/api.test.ts`

**Interfaces:**
- Consumes: bentuk galat backend `{detail: string, kode: string, kolom?: Record<string,string>, sisaPercobaan?: number, sisaDetik?: number}`.
- Produces (dipakai Task 2 dan 3):
  - `export const API_URL: string`
  - `export const KUNCI_TOKEN = 'cm-bbt-token'`
  - `export function ambilToken(): string | null`
  - `export function simpanToken(token: string): void`
  - `export function hapusToken(): void`
  - `export class GalatApi extends Error { status: number; kode: string; kolom: Record<string, string>; sisaPercobaan?: number; sisaDetik?: number }`, dibuat dengan `new GalatApi(status: number, badan: unknown)`. Konstruktor membaca `badan` dengan hati-hati: `message` = `badan.detail` kalau string, selain itu pesan cadangan; `kode` = `badan.kode` kalau string, selain itu `'TANPA_SERVER'` (status 0) atau `'GALAT_SERVER'`; `kolom` = objek string-ke-string atau `{}`; `sisaPercobaan`/`sisaDetik` hanya kalau angka.
  - `export async function api<T>(path: string, metode?: 'GET' | 'POST' | 'PATCH' | 'DELETE', isi?: unknown): Promise<T>`
  - `export function saatSesiHabis(dengar: () => void): () => void` (mengembalikan fungsi berhenti mendengar)
  - `export function pesanGalat(e: unknown): string`
  - `export function pesanKolom(e: unknown, kolom: string): string` (`''` kalau tidak ada)
  - `export const PESAN_TANPA_SERVER = 'Tidak bisa terhubung ke server. Pastikan backend sudah berjalan, lalu coba lagi.'`

- [ ] **Step 1: Pasang Vitest**

Run: `npm install -D vitest@^5.1.1`
Expected: terpasang tanpa galat peer (peer vitest 5.1.1: `vite ^6.4.0 || ^7.0.0 || ^8.0.0`). Kalau npm melaporkan konflik peer, BERHENTI dan tanyakan; jangan `--force`.

Tambah skrip `"test": "vitest run"` di `package.json`. Di `vite.config.ts`, ganti impor ke `defineConfig` dari `'vitest/config'`, tambah `server: { port: 5173, strictPort: true }` dan `test: { environment: 'node', include: ['src/**/*.test.ts'] }`.

Buat `src/env.d.ts`:
```ts
interface ImportMetaEnv {
  readonly VITE_API_URL?: string
}
```
Buat `.env.example` berisi komentar singkat dan `VITE_API_URL=http://localhost:8000` (ditulis ke `.env.local` kalau alamat backend berbeda).

- [ ] **Step 2: Tulis uji yang gagal di `src/lib/api.test.ts`**

Siapkan di `beforeEach`: `vi.stubGlobal('sessionStorage', penyimpananPalsu())` (Map sederhana dengan `getItem/setItem/removeItem`), dan `vi.stubGlobal('fetch', vi.fn())`. `afterEach`: `vi.unstubAllGlobals()`, `hapusToken()`.
Pembantu: `jawabJson(status, badan)` membuat `new Response(JSON.stringify(badan), {status, headers: {'Content-Type': 'application/json'}})`.

```ts
it('mengirim token sebagai Bearer kalau sudah masuk', async () => {
  simpanToken('tkn-contoh')
  fetchPalsu.mockResolvedValue(jawabJson(200, { status: 'ok' }))
  await api('/api/cek')
  const [alamat, opsi] = fetchPalsu.mock.calls[0]
  expect(alamat).toBe(`${API_URL}/api/cek`)
  expect(opsi.headers.Authorization).toBe('Bearer tkn-contoh')
})

it('tidak mengirim Authorization kalau belum masuk', async () => { /* opsi.headers.Authorization undefined */ })

it('mengirim isi sebagai JSON dengan Content-Type', async () => {
  // api('/api/auth/masuk', 'POST', { email: 'a@b.id', sandi: 'x' })
  // opsi.method === 'POST', opsi.headers['Content-Type'] === 'application/json', JSON.parse(opsi.body) sama dengan isi
})

it('membaca galat backend menjadi GalatApi', async () => {
  fetchPalsu.mockResolvedValue(jawabJson(401, { detail: 'Kata sandi salah.', kode: 'SANDI_SALAH', sisaPercobaan: 3 }))
  const e = await api('/api/auth/masuk', 'POST', {}).catch((x) => x)
  expect(e).toBeInstanceOf(GalatApi)
  expect(e).toMatchObject({ status: 401, kode: 'SANDI_SALAH', message: 'Kata sandi salah.', sisaPercobaan: 3, kolom: {} })
})

it('membaca kolom dari galat isian 422', async () => {
  // badan { detail: 'Periksa lagi isian yang ditandai.', kode: 'ISIAN_TIDAK_SAH', kolom: { sandiLama: 'Kata sandi saat ini salah.' } }
  // pesanKolom(e, 'sandiLama') === 'Kata sandi saat ini salah.'; pesanKolom(e, 'nama') === ''
})

it('membaca sisaDetik dari galat 423', async () => { /* kode TERKUNCI, sisaDetik 120 */ })

it('gagal jaringan menjadi GalatApi status 0 dengan pesan tanpa server', async () => {
  fetchPalsu.mockRejectedValue(new TypeError('Failed to fetch'))
  const e = await api('/api/cek').catch((x) => x)
  expect(e).toMatchObject({ status: 0, kode: 'TANPA_SERVER', message: PESAN_TANPA_SERVER })
})

it('jawaban galat bukan JSON memberi pesan umum', async () => {
  fetchPalsu.mockResolvedValue(new Response('<html>Bad Gateway</html>', { status: 502 }))
  const e = await api('/api/cek').catch((x) => x)
  expect(e).toMatchObject({ status: 502, kode: 'GALAT_SERVER', message: 'Terjadi galat di server (502). Coba lagi sebentar lagi.' })
})

it('401 saat membawa token: token dihapus dan pendengar sesi habis dipanggil sekali', async () => {
  simpanToken('tkn-lama')
  const dengar = vi.fn()
  const berhenti = saatSesiHabis(dengar)
  fetchPalsu.mockResolvedValue(jawabJson(401, { detail: 'Sesi berakhir.', kode: 'PERLU_MASUK' }))
  await api('/api/auth/saya').catch(() => {})
  expect(ambilToken()).toBeNull()
  expect(dengar).toHaveBeenCalledTimes(1)
  berhenti()
})

it('401 tanpa token (salah sandi saat masuk) tidak memanggil pendengar sesi habis', async () => { /* dengar tidak dipanggil */ })

it('pendengar yang sudah berhenti tidak dipanggil lagi', async () => { /* panggil berhenti() dulu, lalu 401 bertoken: dengar 0 kali */ })

it('sessionStorage yang melempar galat tidak membuat aplikasi gagal; token tetap tersimpan di memori', () => {
  vi.stubGlobal('sessionStorage', { getItem() { throw new Error('x') }, setItem() { throw new Error('x') }, removeItem() { throw new Error('x') } })
  simpanToken('tkn-memori')
  expect(ambilToken()).toBe('tkn-memori')
  hapusToken()
  expect(ambilToken()).toBeNull()
})

it('pesanGalat memberi pesan GalatApi, Error biasa, dan cadangan untuk nilai lain', () => {
  // GalatApi('Akun ini nonaktif.') -> 'Akun ini nonaktif.'; new Error('x') -> 'x'; 'aneh' -> 'Terjadi galat. Coba lagi.'
})
```

- [ ] **Step 3: Jalankan uji, pastikan gagal**

Run: `npm test -- src/lib/api.test.ts`
Expected: FAIL, modul `./api` tidak ditemukan.

- [ ] **Step 4: Tulis `src/lib/api.ts`**

Ikuti pola Sismon. Pilihan yang ditetapkan:
- Token disimpan di variabel modul **dan** `sessionStorage`; setiap akses `sessionStorage` dibungkus `try/catch`. `ambilToken()` membaca `sessionStorage` dulu, lalu variabel modul kalau `sessionStorage` gagal.
- Pendengar sesi habis disimpan di `Set` modul (bukan `window` event, supaya bisa diuji di lingkungan node).
- 401 memanggil `hapusToken()` dan pendengar **hanya** kalau permintaan itu membawa token.
- `kode` cadangan: `'TANPA_SERVER'` (status 0) dan `'GALAT_SERVER'` (badan bukan JSON atau tanpa `kode`).
- Status 204 mengembalikan `undefined`.

- [ ] **Step 5: Jalankan uji, pastikan lulus, lalu periksa tipe dan lint**

Run: `npm test && npx tsc -b && npm run lint`
Expected: semua uji `api.test.ts` PASS; tsc dan eslint tanpa galat.

- [ ] **Step 6: Commit**

```bash
git add package.json package-lock.json vite.config.ts src/env.d.ts .env.example src/lib/api.ts src/lib/api.test.ts
git commit -m "frontend: Vitest dan klien API (token sesi, bentuk galat, sesi habis)"
```

---

### Task 2: Masuk dan pemulihan sesi lewat API

**Files:**
- Create: `src/lib/sesi.ts`
- Test: `src/lib/sesi.test.ts`
- Modify: `src/lib/data.ts`, `src/types/kontrak.ts:109-110`, `src/components/PenyediaData.tsx`, `src/pages/Masuk.tsx`, `src/components/TataLetakWebsite.tsx`, `src/pages/Admin.tsx:149,177`

**Interfaces:**
- Consumes: semua yang diproduksi Task 1.
- Produces:
  - `HasilMasuk` di `src/lib/data.ts` mendapat varian baru `{ berhasil: false; alasan: 'galat'; pesan: string }`.
  - `export function hasilMasukDariGalat(e: unknown): Exclude<HasilMasuk, { berhasil: true }>` di `src/lib/sesi.ts`.
  - `NilaiData` berubah: `masuk: (email: string, sandi: string) => Promise<HasilMasuk>`; `ubahProfil: (isi: IsianProfil) => Promise<void>`; `gantiSandi: (sandiLama: string, sandiBaru: string) => Promise<void>` (keduanya melempar `GalatApi`); tambah `sesiDimuat: boolean` (false selama `/api/auth/saya` berjalan) dan `pesanSesi: string` (`''` kalau tidak ada).
  - `Akun.sandi` menjadi `sandi?: string`.

- [ ] **Step 1: Tulis uji yang gagal di `src/lib/sesi.test.ts`**

```ts
const galat = (status: number, badan: object) => new GalatApi(/* bentuk sesuai konstruktor Task 1 */)

it('AKUN_TIDAK_DITEMUKAN menjadi tidak-ada', () => {
  expect(hasilMasukDariGalat(galat(401, { detail: '…', kode: 'AKUN_TIDAK_DITEMUKAN' }))).toEqual({ berhasil: false, alasan: 'tidak-ada' })
})
it('AKUN_NONAKTIF menjadi nonaktif', () => { /* { berhasil: false, alasan: 'nonaktif' } */ })
it('SANDI_SALAH membawa sisaPercobaan', () => {
  // { kode: 'SANDI_SALAH', sisaPercobaan: 4 } -> { berhasil: false, alasan: 'sandi', sisaPercobaan: 4 }
})
it('TERKUNCI membawa sisaDetik', () => {
  // status 423, { kode: 'TERKUNCI', sisaDetik: 300 } -> { berhasil: false, alasan: 'terkunci', sisaDetik: 300 }
})
it('SANDI_SALAH tanpa sisaPercobaan angka menjadi galat dengan detail backend', () => {
  // -> { berhasil: false, alasan: 'galat', pesan: detail }
})
it('galat jaringan menjadi galat dengan pesan tanpa server', () => {
  // GalatApi status 0 TANPA_SERVER -> { alasan: 'galat', pesan: PESAN_TANPA_SERVER }
})
it('nilai yang bukan GalatApi menjadi galat dengan pesan cadangan', () => {
  // hasilMasukDariGalat(new Error('x')) -> { alasan: 'galat', pesan: 'x' }
})
```

- [ ] **Step 2: Jalankan uji, pastikan gagal**

Run: `npm test -- src/lib/sesi.test.ts`
Expected: FAIL, modul `./sesi` tidak ditemukan.

- [ ] **Step 3: Tulis `hasilMasukDariGalat` di `src/lib/sesi.ts` dan ubah tipe di `src/lib/data.ts`**

Di `data.ts`: tambah varian `galat`, ubah tanda tangan `masuk`, `ubahProfil`, `gantiSandi`, tambah `sesiDimuat` dan `pesanSesi` dengan komentar singkat. Hapus `LAMA_KUNCI_DETIK` (lama kunci sekarang ditentukan server). `MAKS_PERCOBAAN_MASUK` tetap ada dengan komentar "sama dengan backend `batas_masuk.MAKS_PERCOBAAN_MASUK`". Perbarui komentar kepala `data.ts`: masuk, sesi, profil, dan sandi lewat API; data lain masih contoh di memori.
Di `types/kontrak.ts`: `sandi?: string` dengan komentar "Hanya untuk akun contoh di menu Admin sampai fase 5. Akun dari API tidak membawa kata sandi."

- [ ] **Step 4: Jalankan uji sesi, pastikan lulus**

Run: `npm test -- src/lib/sesi.test.ts`
Expected: PASS.

- [ ] **Step 5: Ubah `PenyediaData.tsx`**

- `pengguna` menjadi state `Akun | null` sendiri (bukan dicari dari `akun` contoh). Hapus `KUNCI_SESI`, `percobaan`, dan `LAMA_KUNCI_DETIK`.
- `sesiDimuat` awal = `ambilToken() === null`. Satu `useEffect` saat dipasang: kalau ada token, `api<Akun>('/api/auth/saya')` → `setPengguna`; kalau galat dan bukan 401, `setPesanSesi(pesanGalat(e))`; akhirnya `setSesiDimuat(true)`. Pakai penanda `batal` di fungsi bersih supaya hasil dari pemasangan pertama StrictMode diabaikan.
- `useEffect` lain: `saatSesiHabis(() => { setPengguna(null); setPesanSesi('Sesi Anda sudah berakhir. Masuk lagi untuk melanjutkan.') })`, kembalikan fungsi berhentinya.
- `masuk`: `hapusToken()` dulu (token basi tidak boleh memicu "sesi habis" saat salah sandi), lalu `api<{ token: string; akun: Akun }>('/api/auth/masuk', 'POST', { email: email.trim(), sandi })` → `simpanToken`, `setPengguna`, `setPesanSesi('')`, kembalikan `{ berhasil: true }`; `catch` → `hasilMasukDariGalat(e)`.
- `keluar`: `hapusToken()`, `setPengguna(null)`, `setPesanSesi('')`.
- `ubahProfil`: `api<Akun>('/api/auth/saya', 'PATCH', { nama: isi.nama.trim(), jabatan: isi.jabatan.trim() })` → `setPengguna`. Tidak lagi menulis riwayat lokal (backend yang mencatat riwayat).
- `gantiSandi`: `api<{ token: string }>('/api/auth/ganti-sandi', 'POST', { sandiLama, sandiBaru })` → `simpanToken`. Tidak lagi menulis riwayat lokal.
- Perbarui komentar kepala berkas.

- [ ] **Step 6: Ubah `Masuk.tsx`, `TataLetakWebsite.tsx`, `Admin.tsx`**

`Masuk.tsx`:
- `kirim` menjadi async. State `memproses`. Kalau `memproses`, `kirim` langsung kembali (cegah kirim ganda). Tombol: `disabled={memproses}`, `aria-busy`, teks "Memproses…" selama menunggu.
- `pesanGagal` menangani `'galat'` dengan `hasil.pesan`.
- Kalau `!sesiDimuat`: tampilkan `<p role="status">Memeriksa sesi…</p>` di tempat kartu, bukan form.
- Kalau `pesanSesi` ada dan `galatMasuk` kosong: kotak info `role="status"` di atas form (latar `bg-lembut`, teks `text-aksi-tua`, ikon `peringatan`).
- Buang kotak "Akun contoh untuk purwarupa" beserta impor `akunContoh`, `SANDI_CONTOH`, `MAKS_PERCOBAAN_MASUK`. Perbarui komentar kepala berkas.

`TataLetakWebsite.tsx`: kalau `!sesiDimuat`, kembalikan penanda `role="status"` "Memeriksa sesi…" (gaya sama dengan penanda Suspense), sebelum pemeriksaan `!pengguna`. Teks kaki halaman menjadi "Versi 0.3. Masuk lewat server; data kontrak masih contoh."

`Admin.tsx`: `diriSendiri` membandingkan `a.email === pengguna.email` (id akun API tidak sama dengan id akun contoh). Komentar satu baris: kembali ke id setelah fase 5.

- [ ] **Step 7: Periksa uji, tipe, lint, dan build**

Run: `npm test && npx tsc -b && npm run lint && npm run build`
Expected: semua PASS; tidak ada galat.
Supaya Task 2 lulus tsc sendiri, `Profil.tsx` ikut diubah minimal di task ini: `simpan` di `DataDiri` dan `KeamananAkun` menjadi `async` dan memanggil `await ubahProfil(...)` / `await gantiSandi(...)` di dalam `try`, dengan `catch` sementara yang menampilkan toast `pesanGalat(e)`. Penanganan galat per kolom dan status menyimpan dirapikan di Task 3.

- [ ] **Step 8: Commit**

```bash
git add src/lib/sesi.ts src/lib/sesi.test.ts src/lib/data.ts src/types/kontrak.ts src/components/PenyediaData.tsx src/pages/Masuk.tsx src/components/TataLetakWebsite.tsx src/pages/Admin.tsx src/pages/Profil.tsx
git commit -m "frontend: masuk dan pemulihan sesi lewat API"
```

---

### Task 3: Profil (ubah profil dan ganti sandi) lewat API

**Files:**
- Modify: `src/pages/Profil.tsx` (fungsi `DataDiri` dan `KeamananAkun`)

**Interfaces:**
- Consumes: `ubahProfil`, `gantiSandi` (Task 2, melempar `GalatApi`); `pesanGalat`, `pesanKolom` (Task 1).
- Produces: tidak ada untuk task lain.

- [ ] **Step 1: Ubah `DataDiri.simpan` menjadi async**

State `menyimpan`; tombol "Simpan profil" `disabled` dan berteks "Menyimpan…" selama menunggu. Berhasil: tutup form, toast "Profil tersimpan". Gagal: `pesanKolom(e, 'nama')` atau `pesanKolom(e, 'jabatan')` → galat di kotak itu dan fokus ke sana; selain itu toast `pesanGalat(e)` dan form tetap terbuka dengan isian utuh. Galat dari server disimpan di state terpisah dari galat "kosong" yang sekarang dihitung, lalu digabung saat tampil.

- [ ] **Step 2: Ubah `KeamananAkun.simpan` menjadi async**

State `menyimpan`; tombol "Simpan kata sandi" `disabled` dan berteks "Menyimpan…". Pemeriksaan lokal tetap seperti sekarang. Gagal: `pesanKolom(e, 'sandiLama')` → `galat.lama` + fokus `sandi-lama`; `pesanKolom(e, 'sandiBaru')` → `galat.baru` + fokus `sandi-baru`; selain itu toast `pesanGalat(e)`. Berhasil: kosongkan isian, toast "Kata sandi tersimpan. Perangkat lain yang masih masuk akan diminta masuk lagi."

- [ ] **Step 3: Periksa uji, tipe, lint, dan build**

Run: `npm test && npx tsc -b && npm run lint && npm run build`
Expected: semua PASS.

- [ ] **Step 4: Commit**

```bash
git add src/pages/Profil.tsx
git commit -m "frontend: ubah profil dan ganti sandi lewat API"
```

---

### Task 4: Uji di browser dengan backend menyala, lalu dokumentasi

**Files:**
- Modify: `README.md`, `docs/RANCANGAN-BACKEND.md` (bagian 8, langkah 2)

**Interfaces:**
- Consumes: seluruh Task 1–3; backend fase 1 dengan akun contoh dari `seed.py --contoh` (sandi `contoh123`) di database pengembangan.
- Produces: tidak ada.

- [ ] **Step 1: Jalankan backend dan frontend**

Backend (di latar belakang): `cd backend && .venv/bin/uvicorn app.main:app --port 8000`. Frontend (di latar belakang): `npm run dev`.
Expected: `curl -s localhost:8000/api/cek` → `{"status":"ok"}`; Vite di `http://localhost:5173`.

- [ ] **Step 2: Periksa alur di browser (Playwright), satu per satu, catat hasilnya**

Pakai akun contoh fiktif saja. Setiap baris: lakukan, lalu bandingkan dengan yang diharapkan.
1. Buka `/kontrak` tanpa masuk → diarahkan ke `/masuk`, tanpa kotak "Akun contoh".
2. `wahyu.contoh@banktanah.id` + sandi salah → "Kata sandi salah. Sisa 4 kali percobaan…", isian sandi kosong dan terfokus.
3. Klik dua kali cepat pada Masuk dengan sandi salah → di tab Network hanya satu `POST /api/auth/masuk`; pesan "Sisa 3".
4. Sandi `contoh123` → kembali ke `/kontrak`; nama Wahyu Contoh tampil di navigasi.
5. Muat ulang halaman → tetap masuk, tanpa sekilas halaman Masuk (boleh sekilas "Memeriksa sesi…").
6. Akun nonaktif contoh (Sari) → "Akun ini sedang dinonaktifkan…".
7. Profil → ubah jabatan → "Profil tersimpan", jabatan baru tampil; muat ulang → jabatan baru tetap. Kembalikan jabatan semula.
8. Ganti sandi dengan "sandi saat ini" salah → galat di kotak "Kata sandi saat ini". Ganti sandi benar ke `contoh-baru-1` → toast; lalu ganti kembali ke `contoh123`.
9. Simpan token tab ini, ganti sandi lewat `curl` dengan token itu, lalu klik menu lain atau muat ulang → diarahkan ke `/masuk` dengan "Sesi Anda sudah berakhir…". Kembalikan sandi ke `contoh123`.
10. Hentikan backend, tekan Masuk → "Tidak bisa terhubung ke server…", tombol bisa ditekan lagi. Nyalakan backend lagi.
11. Keluar dari Profil → kembali ke `/masuk`; tombol Kembali browser tidak membuka halaman dalam.
12. Konsol browser: tidak ada galat merah selain permintaan jaringan yang memang gagal di langkah 10.
Expected: 12 dari 12 sesuai. Yang tidak sesuai diperbaiki dengan systematic-debugging; kalau ada fungsi murni yang salah, tambahkan uji yang gagal dulu di `api.test.ts` atau `sesi.test.ts`.
Akhir langkah: semua akun contoh kembali ke sandi `contoh123` dan jabatan semula.

- [ ] **Step 3: Perbarui dokumentasi**

`README.md`: bagian "Menjalankan website" menyebut dua terminal (backend `uvicorn` di port 8000, lalu `npm run dev` di 5173), `.env.example` untuk alamat backend lain, `npm test` untuk uji frontend, dan bahwa akun contoh hanya ada kalau `seed.py --contoh` sudah dijalankan.
`docs/RANCANGAN-BACKEND.md` bagian 8 langkah 2: tandai "sudah (25 Nov 2026)", dan catat bahwa kontrak, daftar akun, dan riwayat di website masih data contoh sampai langkah 3 dan 5. Tambah ke bagian 9 satu baris [TERBUKA] untuk tim IT: `VITE_API_URL` wajib diisi saat build produksi (bawaan `localhost:8000` hanya untuk pengembangan).

- [ ] **Step 4: Periksa akhir dan commit**

Run: `npm test && npx tsc -b && npm run lint && npm run build && (cd backend && .venv/bin/pytest -q)`
Expected: semua PASS (backend tetap 76 passed).

```bash
git add README.md docs/RANCANGAN-BACKEND.md
git commit -m "docs: cara menjalankan website dengan backend (fase 2)"
```
