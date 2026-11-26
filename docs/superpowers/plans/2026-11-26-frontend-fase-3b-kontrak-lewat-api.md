# Fase 3B: Halaman kontrak, dokumen, dan riwayat lewat API — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Beranda, Kontrak, Detail, form tambah/ubah, dan Catat adendum membaca dan mengubah kontrak, dokumen, dan riwayat lewat backend 3A, bukan data contoh di memori.

**Architecture:** `PenyediaData` memuat daftar kontrak dari `GET /api/kontrak` setelah masuk. Setiap perubahan memanggil API lalu mengganti kontrak itu di daftar dengan jawaban server (yang membawa `revisi` baru). Fungsi murni di `src/lib/kontrakApi.ts` (isian API, selisih perubahan, kunci Idempotency) dan perluasan `src/lib/api.ts` (FormData, Idempotency-Key, batas tunggu per permintaan, ulang saat `MASIH_DIPROSES`) diuji dengan Vitest. Riwayat dimuat per kebutuhan lewat hook `useRiwayat`. Halaman diperiksa di browser dengan backend menyala.

**Tech Stack:** React 19, TypeScript 6, Vite 8, Vitest 5 (sudah ada). Tanpa pustaka baru. Backend: FastAPI 3A (`backend/app/routers/kontrak.py`, `dokumen.py`, `riwayat.py`).

**Spec:** `docs/RANCANGAN-BACKEND.md` bagian 2, 4 ("Kontrak", "Dokumen", "Riwayat"), 5, 8 langkah 3. Kontrak API yang nyata: `backend/app/schemas.py`, `backend/app/routers/kontrak.py`, `backend/app/routers/dokumen.py`, `backend/app/routers/riwayat.py`. Keputusan 3A yang berlaku: tanggal dokumen PKS awal = tanggal PKS; tanggal adendum tidak boleh sebelum PKS/adendum terakhir atau setelah hari ini; unggahan di atas `MAKS_UKURAN_BERKAS_MB` (25) ditolak 413.

## Global Constraints

- Tanpa pustaka baru. "Jangan menambah library baru tanpa bertanya dulu." Uji hanya fungsi murni (Vitest lingkungan node); jangan pasang jsdom/testing-library.
- "JANGAN commit atau push tanpa izin Hisyam." Commit lokal per task; push tidak termasuk. Jangan commit `.env*`, `backend/berkas/`.
- Data contoh fiktif dan berkata "Contoh". Uji browser memakai akun dan kontrak contoh dari `seed.py --contoh`; data yang diubah selama uji dikembalikan atau kontrak uji dihapus di akhir.
- UI Bahasa Indonesia; kontras teks 4,5:1, garis isian dan ikon 3:1; warna hanya dari token `src/index.css`; ukuran huruf dalam piksel (`text-[13px]`); efek gerak dengan `motion-reduce:transition-none`.
- "Pesan berhasil sama dengan nama tombolnya" (CLAUDE.md): tetap "Kontrak tersimpan.", "Perubahan kontrak tersimpan.", dan seterusnya seperti sekarang.
- Pesan galat dari server (`detail`, `kolom`) ditampilkan apa adanya; pemeriksaan di browser tetap ada supaya pesan muncul tanpa menunggu server.
- `Kontrak.revisi` dikirim kembali di setiap perubahan (PATCH, PKS pengganti, adendum). 409 `DATA_SUDAH_BERUBAH` tidak boleh menimpa data orang lain diam-diam.
- `Idempotency-Key` dibuat sekali per pengiriman form (bukan per percobaan), dipakai ulang saat mengulang, dan dibuang setelah berhasil atau saat isian berubah. Dipakai di tambah kontrak, unggah dokumen, dan adendum.
- Tautan file berlaku 10 menit: jangan disimpan lama; minta tautan baru setiap kali membuka atau mengunduh.
- Daftar akun di Admin, notifikasi dibaca, dan email pengingat tetap data contoh/lokal sampai fase 5–6.
- Kerja langsung di `main`. Pengingat: jangan menjalankan panel dan terminal Claude bersamaan di project yang sama.

## Review Focus

1. **Unggah file besar (mendekati 25 MB) di koneksi lambat.** Tidak boleh gagal dengan "Server tidak menjawab" karena batas tunggu 15 detik yang dipakai untuk permintaan biasa. Diuji di Task 1 (`batas tunggu unggahan`) dan Task 6.
2. **Klik ganda "Simpan kontrak" / "Simpan adendum", atau mengulang setelah sinyal putus.** Hanya satu kontrak/adendum tercipta (kunci sama, tombol mati selama menyimpan). Diuji di Task 1 (kunci dan ulangan `MASIH_DIPROSES`) dan Task 6.
3. **Dua orang mengubah kontrak yang sama.** Yang kedua melihat pesan jelas dan data terbaru, isiannya tidak hilang diam-diam dan tidak menimpa perubahan orang pertama. Diuji di Task 2 (`ubahanKontrak` membawa `revisi`) dan Task 6.
4. **Detail dibuka lama (lebih dari 10 menit), lalu "Buka di tab baru" atau "Unduh".** Tetap berhasil karena tautan diminta baru saat diklik; tab baru tidak diblokir browser. Diuji di Task 6.
5. **Backend mati atau lambat saat halaman dibuka langsung lewat alamat (misalnya `/kontrak/5`).** Tampil "Memuat data kontrak…" lalu pesan galat dengan tombol "Coba lagi", bukan "Kontrak tidak ditemukan" atau halaman kosong. Diuji di Task 3 dan Task 6.

---

## File Structure

- Modify `src/lib/api.ts` (+ `api.test.ts`): isi `FormData`, opsi `{ kunci?, batasMs? }`, ulang `MASIH_DIPROSES`.
- Create `src/lib/kontrakApi.ts` (+ `kontrakApi.test.ts`): fungsi murni untuk isian API, selisih perubahan, kunci, ganti di daftar, gabung halaman riwayat.
- Create `src/lib/riwayat.ts`: hook `useRiwayat`.
- Modify `src/types/kontrak.ts` (`Kontrak.revisi`, `Dokumen.url` tetap opsional), `src/lib/data.ts`, `src/components/PenyediaData.tsx`, `src/components/TataLetakWebsite.tsx`.
- Modify `src/lib/formKontrak.ts` (`FileDipilih.berkas`, `keKontrak` dihapus atau tidak dipakai), `src/components/UnggahFile.tsx`, `src/components/DialogKonfirmasi.tsx` (prop `memproses`), `src/pages/FormKontrak.tsx`.
- Modify `src/pages/DetailKontrak.tsx`, `src/components/DaftarDokumen.tsx`, `src/components/PratinjauDokumen.tsx`.
- Modify `src/pages/CatatAdendum.tsx`, `src/pages/Kontrak.tsx`, `src/pages/Beranda.tsx`, `src/pages/Admin.tsx`.
- Delete `src/data/kontrakContoh.ts` dan `riwayatContoh` di `src/data/akunContoh.ts` kalau tidak ada pemakai lain (salinannya ada di `backend/seed.py`).
- Modify `README.md`, `docs/RANCANGAN-BACKEND.md`.

---

### Task 1: Klien API untuk unggahan, Idempotency-Key, dan batas tunggu

**Files:**
- Modify: `src/lib/api.ts`
- Test: `src/lib/api.test.ts`

**Interfaces:**
- Consumes: `api`, `GalatApi`, `BATAS_TUNGGU_MS` dari fase 2.
- Produces:
  - `type OpsiApi = { kunci?: string; batasMs?: number }`
  - `api<T>(path, metode = 'GET', isi?: unknown, opsi?: OpsiApi): Promise<T>`: kalau `isi instanceof FormData`, dikirim apa adanya **tanpa** `Content-Type` (browser yang mengisi batasnya); `opsi.kunci` menjadi header `Idempotency-Key`; `opsi.batasMs` mengganti `BATAS_TUNGGU_MS`.
  - `export const BATAS_TUNGGU_UNGGAH_MS = 300_000` (5 menit, cukup untuk 25 MB di koneksi ~1 Mbps).
  - Kalau `opsi.kunci` ada dan jawaban 409 `MASIH_DIPROSES`: tunggu `JEDA_ULANG_MS = 1500`, kirim ulang dengan isi dan kunci yang sama, paling banyak `MAKS_ULANG = 3` kali, lalu lempar galat terakhir.
  - `export function pesanGalatUnggah(e: unknown): string`: untuk `BERKAS_TERLALU_BESAR` mengembalikan detail server; selain itu `pesanGalat(e)`.

- [ ] **Step 1: Tulis uji yang gagal di `src/lib/api.test.ts`**

```ts
it('FormData dikirim tanpa Content-Type dan apa adanya', async () => {
  const isi = new FormData(); isi.append('data', '{}')
  fetchPalsu.mockResolvedValue(jawabJson(201, {}))
  await api('/api/kontrak', 'POST', isi)
  const opsi = fetchPalsu.mock.calls[0][1]
  expect(opsi.body).toBe(isi)
  expect(opsi.headers['Content-Type']).toBeUndefined()
})
it('opsi.kunci menjadi header Idempotency-Key', async () => { /* headers['Idempotency-Key'] === 'kunci-1' */ })
it('batas tunggu unggahan memakai opsi.batasMs', async () => {
  const timeout = vi.spyOn(AbortSignal, 'timeout')
  fetchPalsu.mockResolvedValue(jawabJson(200, {}))
  await api('/api/x', 'POST', new FormData(), { batasMs: BATAS_TUNGGU_UNGGAH_MS })
  expect(timeout).toHaveBeenCalledWith(300_000)
})
it('MASIH_DIPROSES dengan kunci diulang dengan kunci yang sama sampai berhasil', async () => {
  vi.useFakeTimers()
  fetchPalsu
    .mockResolvedValueOnce(jawabJson(409, { detail: 'diproses', kode: 'MASIH_DIPROSES' }))
    .mockResolvedValueOnce(jawabJson(201, { id: '7' }))
  const janji = api('/api/kontrak', 'POST', new FormData(), { kunci: 'k-1' })
  await vi.advanceTimersByTimeAsync(1500)
  await expect(janji).resolves.toEqual({ id: '7' })
  expect(fetchPalsu.mock.calls.map((c) => c[1].headers['Idempotency-Key'])).toEqual(['k-1', 'k-1'])
  vi.useRealTimers()
})
it('MASIH_DIPROSES diulang paling banyak 3 kali lalu galatnya dilempar', async () => { /* 4 panggilan fetch total, lalu GalatApi MASIH_DIPROSES */ })
it('MASIH_DIPROSES tanpa kunci tidak diulang', async () => { /* 1 panggilan, langsung GalatApi */ })
it('pesanGalatUnggah memakai detail 413 dari server', () => { /* GalatApi(413,{detail:'Ukuran file melebihi 25 MB.',kode:'BERKAS_TERLALU_BESAR'}) -> detail itu */ })
```

- [ ] **Step 2: Jalankan, pastikan gagal**

Run: `npm test -- src/lib/api.test.ts`
Expected: FAIL pada uji baru (FormData mendapat Content-Type JSON; tidak ada header kunci; tidak ada ulangan).

- [ ] **Step 3: Implementasi di `src/lib/api.ts`** sesuai Interfaces. Penjaga `SESI_BERGANTI` dari fase 2 tetap berlaku di setiap percobaan.

- [ ] **Step 4: Periksa**

Run: `npm test && npx tsc -b && npm run lint`
Expected: semua PASS.

- [ ] **Step 5: Commit**

```bash
git add src/lib/api.ts src/lib/api.test.ts
git commit -m "frontend: klien API untuk unggahan, Idempotency-Key, dan batas tunggu unggah"
```

---

### Task 2: Fungsi murni kontrak ↔ API

**Files:**
- Create: `src/lib/kontrakApi.ts`
- Test: `src/lib/kontrakApi.test.ts`
- Modify: `src/types/kontrak.ts` (`Kontrak.revisi: number` dengan komentar "naik setiap kali diubah; dikirim balik saat mengubah"), `src/lib/formKontrak.ts` (`FileDipilih` = `{ nama: string; ukuran: number; berkas?: File; url?: string }`)

**Interfaces:**
- Consumes: `DataFormKontrak`, `Kontrak`, `CatatanRiwayat`.
- Produces (dipakai Task 3–5):
  - `type IsianKontrakApi = { nama; penyedia; nomorPks; tanggalPks; tanggalMulai; tanggalBerakhir: string; nilai: number; ketentuan: KetentuanKontrak }`
  - `isianBaru(data: DataFormKontrak): IsianKontrakApi` (teks di-trim, `nilai: Number(data.nilai)`, tanpa `perpanjangan`).
  - `ubahanKontrak(lama: Kontrak, data: DataFormKontrak): { revisi: number } & Partial<IsianKontrakApi & { perpanjangan: Perpanjangan }>`: hanya field yang berbeda setelah trim; `ketentuan` dikirim utuh kalau salah satu bagiannya berubah; `revisi = lama.revisi`.
  - `adaUbahan(u: ReturnType<typeof ubahanKontrak>): boolean` (ada kunci selain `revisi`).
  - `formDataKontrak(data: object, file?: File, namaFile = 'filePks'): FormData` (bagian `data` = `JSON.stringify(data)`).
  - `formDataAdendum(isi: { revisi: number; tanggalAdendum: string; tanggalBerakhir: string; nilai: number }, file: File): FormData` (bagian `data` + `file`).
  - `formDataDokumen(file: File, jenis: JenisDokumen): FormData` (bagian `file` + `jenis`).
  - `buatKunci(): string` (`crypto.randomUUID()`).
  - `gantiDiDaftar(daftar: Kontrak[], baru: Kontrak): Kontrak[]` (ganti sesuai id, atau tambah di depan kalau belum ada).
  - `gabungRiwayat(lama: CatatanRiwayat[], tambahan: CatatanRiwayat[]): CatatanRiwayat[]` (tanpa id ganda, urut id menurun sebagai angka).

- [ ] **Step 1: Tulis uji yang gagal di `src/lib/kontrakApi.test.ts`**

```ts
const LAMA: Kontrak = { /* kontrak contoh fiktif lengkap, revisi: 4, ketentuan kosong, perpanjangan 'belum' */ }
it('isianBaru men-trim teks, mengubah nilai ke angka, tanpa perpanjangan', () => {
  const i = isianBaru({ ...DATA_AWAL, nama: '  Jasa Contoh  ', nilai: '1500000', perpanjangan: 'proses', ... })
  expect(i.nama).toBe('Jasa Contoh'); expect(i.nilai).toBe(1500000); expect('perpanjangan' in i).toBe(false)
})
it('ubahanKontrak hanya berisi yang berubah dan selalu membawa revisi', () => {
  const u = ubahanKontrak(LAMA, { ...dariKontrak(LAMA), nilai: String(LAMA.nilai + 1), nama: ` ${LAMA.nama} ` })
  expect(u).toEqual({ revisi: 4, nilai: LAMA.nilai + 1 })
})
it('ubahanKontrak mengirim ketentuan utuh kalau satu bagian berubah', () => { /* ketentuan: {...LAMA.ketentuan, denda:'Denda contoh'} */ })
it('ubahanKontrak tanpa perubahan hanya berisi revisi dan adaUbahan false', () => { ... })
it('ubahanKontrak menyertakan perpanjangan yang berubah', () => { ... })
it('formDataKontrak berisi data JSON dan file', () => {
  const f = new File(['isi'], 'PKS Contoh.pdf', { type: 'application/pdf' })
  const fd = formDataKontrak({ a: 1 }, f)
  expect(fd.get('data')).toBe('{"a":1}'); expect((fd.get('filePks') as File).name).toBe('PKS Contoh.pdf')
})
it('formDataAdendum dan formDataDokumen memakai nama bagian yang diminta backend', () => { /* data+file; file+jenis */ })
it('buatKunci unik', () => { expect(buatKunci()).not.toBe(buatKunci()) })
it('gantiDiDaftar mengganti sesuai id atau menambah di depan', () => { ... })
it('gabungRiwayat tanpa ganda dan urut id menurun', () => { /* id '10' sebelum '9' (angka, bukan teks) */ })
```

- [ ] **Step 2: Jalankan, pastikan gagal**

Run: `npm test -- src/lib/kontrakApi.test.ts`
Expected: FAIL (modul tidak ada).

- [ ] **Step 3: Implementasi** sesuai Interfaces. Perbaiki semua galat `tsc` akibat `revisi` wajib di tipe dengan isian sementara HANYA di data contoh yang masih dipakai sampai Task 3 (`revisi: 1`), bukan dengan membuat `revisi` opsional.

- [ ] **Step 4: Periksa**

Run: `npm test && npx tsc -b && npm run lint`
Expected: semua PASS.

- [ ] **Step 5: Commit**

```bash
git add src/lib/kontrakApi.ts src/lib/kontrakApi.test.ts src/types/kontrak.ts src/lib/formKontrak.ts src/data
git commit -m "frontend: fungsi murni kontrak ke API (isian, selisih ubahan, FormData, kunci)"
```

---

### Task 3: Data kontrak dan riwayat dari server

**Files:**
- Modify: `src/lib/data.ts`, `src/components/PenyediaData.tsx`, `src/components/TataLetakWebsite.tsx`, `src/pages/Kontrak.tsx`, `src/pages/Beranda.tsx`, `src/pages/Admin.tsx`, `src/pages/DetailKontrak.tsx` (riwayat dan "memuat" saja), `src/pages/FormKontrak.tsx` dan `src/pages/CatatAdendum.tsx` (penanda "memuat" saja)
- Create: `src/lib/riwayat.ts`
- Delete: `src/data/kontrakContoh.ts`, `riwayatContoh` di `src/data/akunContoh.ts` (kalau tidak ada pemakai lain)

**Interfaces:**
- Consumes: Task 1 (`api`, `OpsiApi`, `BATAS_TUNGGU_UNGGAH_MS`), Task 2 (semua).
- Produces (`NilaiData`, dipakai Task 4–5):
  - `kontrakDimuat: boolean`, `galatKontrak: string`, `muatUlangKontrak: () => Promise<void>`
  - `nomorPerubahan: number` (naik setiap perubahan berhasil; dipakai `useRiwayat` untuk memuat ulang)
  - `tambahKontrak(isi: IsianKontrakApi, filePks: File, kunci: string): Promise<Kontrak>`
  - `ubahKontrak(id: string, ubahan: ReturnType<typeof ubahanKontrak>): Promise<Kontrak>`
  - `gantiPks(id: string, ubahan: ReturnType<typeof ubahanKontrak>, filePks: File): Promise<Kontrak>`
  - `hapusKontrak(id: string): Promise<void>`
  - `tandaiSelesai(id: string, keterangan: string): Promise<Kontrak>`
  - `bukaKembaliKontrak(id: string): Promise<Kontrak>`
  - `tambahDokumen(kontrakId: string, file: File, jenis: JenisDokumen, kunci: string): Promise<Dokumen>` (lalu memuat ulang kontrak itu lewat `GET /api/kontrak/{id}`, karena revisinya naik)
  - `catatAdendum(kontrakId: string, isi: { revisi; tanggalAdendum; tanggalBerakhir; nilai }, file: File, kunci: string): Promise<Kontrak>`
  - `tautanDokumen(dokumenId: string, unduh: boolean): Promise<string>` (url)
  - Semua melempar `GalatApi`. 409 `DATA_SUDAH_BERUBAH` dan 404: daftar kontrak dimuat ulang dulu, lalu galat dilempar. `SESI_BERGANTI` dilempar tanpa mengubah state.
  - Dihapus dari `NilaiData`: `riwayat`, `simpanKontrak`, dan `IsiAdendum` lama.
  - `useRiwayat(saring: { kontrakId?: string; batas?: number }): { daftar: CatatanRiwayat[]; dimuat: boolean; galat: string; adaLagi: boolean; muatLagi: () => Promise<void> }` di `src/lib/riwayat.ts`. Memuat ulang saat `saring` atau `nomorPerubahan` berubah; mengabaikan jawaban basi (penanda `batal`).

- [ ] **Step 1: Ubah `data.ts` dan `PenyediaData.tsx`**

Daftar kontrak dimuat saat `pengguna` berubah dari null ke ada; dikosongkan saat keluar atau sesi habis. Setiap mutasi:
1. Memanggil API (unggahan memakai `batasMs: BATAS_TUNGGU_UNGGAH_MS` dan `kunci`).
2. Mengganti kontrak di daftar lewat `gantiDiDaftar`.
3. Menaikkan `nomorPerubahan`.

Fungsi akun contoh (Admin) tetap seperti sekarang, tetapi tanpa `catat` ke riwayat lokal.

- [ ] **Step 2: Penanda memuat dan galat**

`TataLetakWebsite`: setelah `sesiDimuat` dan ada `pengguna`:
- Kalau `!kontrakDimuat && !galatKontrak`: tampilkan `role="status"` "Memuat data kontrak…".
- Kalau `galatKontrak`: tampilkan kotak `role="alert"` berisi pesannya dan tombol "Coba lagi" yang memanggil `muatUlangKontrak`.

Dengan begitu Detail, form, dan Catat adendum tidak pernah menampilkan "tidak ditemukan" selagi data belum ada.

- [ ] **Step 3: Pemakai riwayat dan hapus di daftar**

- Beranda: `aktivitasTerakhir(useRiwayat({ batas: 20 }).daftar)`.
- Admin, tab riwayat: `useRiwayat({ batas: 50 })` ditambah tombol "Muat lebih banyak" (pakai `KELAS_TOMBOL_KEDUA`) saat `adaLagi`.
- Detail: `useRiwayat({ kontrakId, batas: 100 })` menggantikan `riwayat.filter(...)`.
- Daftar Kontrak: `hapusKontrak` di-`await`. Tombol konfirmasi mati selama menghapus. Toast hanya setelah berhasil; kalau gagal, toast `pesanGalat(e)`.
- Detail juga memakai `await` untuk hapus, selesai, dan buka kembali, dengan pola toast yang sama.
- Selama 3B belum selesai, sisa pemanggilan lama di halaman lain dibuat lulus `tsc` dengan perubahan sekecil mungkin. Perbaikan penuhnya di Task 4–5.

- [ ] **Step 4: Periksa**

Run: `npm test && npx tsc -b && npm run lint && npm run build`
Expected: semua PASS. Lalu nyalakan backend dan `npm run dev`, masuk sebagai Wahyu Contoh: daftar Kontrak dan Beranda menampilkan 9 kontrak contoh dari server; Detail menampilkan riwayat dari server.

- [ ] **Step 5: Commit**

```bash
git add src
git commit -m "frontend: daftar kontrak, hapus, selesai, dan riwayat dari server"
```

---

### Task 4: Form tambah dan ubah kontrak

**Files:**
- Modify: `src/pages/FormKontrak.tsx`, `src/components/UnggahFile.tsx`, `src/components/DialogKonfirmasi.tsx`, `src/lib/formKontrak.ts` (hapus `keKontrak` kalau tidak dipakai lagi)

**Interfaces:**
- Consumes: Task 2 (`isianBaru`, `ubahanKontrak`, `adaUbahan`, `buatKunci`), Task 3 (`tambahKontrak`, `ubahKontrak`, `gantiPks`).
- Produces: `DialogKonfirmasi` mendapat prop `memproses?: boolean`. Selama `true`, kedua tombol mati dan tombol konfirmasi berteks "Menyimpan…".

- [ ] **Step 1: `UnggahFile`** mengisi `berkas: file` dan tidak lagi membuat `URL.createObjectURL`.

Pratinjau di form tidak memakai `url`; kalau ternyata memakainya, buat dan cabut alamatnya di dalam komponen itu.

- [ ] **Step 2: Alur simpan**

- `kunciRef` dibuat saat dialog konfirmasi pertama kali terbuka, dibuang di `ubah()` (isian berubah) dan setelah berhasil.
- Tombol "Simpan" di dialog memakai `memproses`.
- **Tambah:** `tambahKontrak(isianBaru(data), data.filePks.berkas, kunci)`, lalu toast "Kontrak tersimpan." dan pindah ke `/kontrak/{id baru}`.
- **Ubah dengan PKS baru:** `gantiPks(id, ubahanKontrak(lama, data), berkas)`.
- **Ubah tanpa PKS baru:** kalau `adaUbahan`, `ubahKontrak`. Kalau tidak ada ubahan, langsung toast "Perubahan kontrak tersimpan." dan pindah tanpa memanggil API.
- **Gagal:**
  - `kolom` dari server dipetakan ke kotak yang sama namanya (`nama`, `penyedia`, `nomorPks`, `tanggalPks`, `tanggalMulai`, `tanggalBerakhir`, `nilai`, `filePks`). Dialog ditutup dan fokus dipindah ke kotak pertama yang salah, dengan urutan `URUTAN_KOLOM`.
  - `DATA_SUDAH_BERUBAH`: dialog ditutup. Di atas form tampil kotak `role="alert"` "Kontrak ini baru saja diubah orang lain. Isian Anda belum tersimpan. Muat data terbaru, lalu ulangi perubahan." dengan tombol "Muat data terbaru" yang mengisi form dari kontrak terbaru di daftar.
  - Selain itu, toast `pesanGalatUnggah(e)`, dialog ditutup, dan isian tetap utuh.
- Galat dari server disimpan terpisah dari hasil `periksaForm` dan dihapus per kotak saat kotak itu diubah (pola Profil fase 2).

- [ ] **Step 3: Periksa**

Run: `npm test && npx tsc -b && npm run lint && npm run build`
Expected: semua PASS.

- [ ] **Step 4: Commit**

```bash
git add src
git commit -m "frontend: form tambah dan ubah kontrak lewat API (revisi, PKS pengganti, Idempotency-Key)"
```

---

### Task 5: Detail (dokumen dan pratinjau) dan Catat adendum

**Files:**
- Modify: `src/pages/DetailKontrak.tsx`, `src/components/DaftarDokumen.tsx`, `src/components/PratinjauDokumen.tsx`, `src/pages/CatatAdendum.tsx`

**Interfaces:**
- Consumes: Task 2 (`buatKunci`), Task 3 (`tambahDokumen`, `tautanDokumen`, `catatAdendum`).
- Produces:
  - `DaftarDokumen` prop `onUnggah: (file: File, jenis: JenisDokumen) => Promise<void>` dan `mengunggah: boolean`.
  - `PratinjauDokumen` prop `ambilTautan: (unduh: boolean) => Promise<string>`.

- [ ] **Step 1: Unggah dokumen di Detail**

- `DaftarDokumen` tetap menebak jenis dari nama file (`tebakJenis`). Pilihan jenis yang lengkap ditunda.
- Toast "{nama} terunggah." hanya muncul setelah server menjawab berhasil. Kalau gagal, toast `pesanGalatUnggah(e)`.
- Tombol unggah mati selama `mengunggah`.
- Satu kunci baru per file yang dipilih.
- Setelah berhasil, dokumen baru langsung dipilih untuk dipratinjau (`setDokumenDilihat`).

- [ ] **Step 2: Pratinjau lewat tautan**

`PratinjauDokumen` meminta `ambilTautan(false)` setiap kali dokumen yang dipilih berganti, lalu menampilkannya di `<iframe>` hanya untuk PDF dan gambar.
- `BISA_DIPRATINJAU` menjadi `/\.(pdf|png|jpe?g|gif|webp)$/i`. SVG dikeluarkan, karena server menyajikannya sebagai lampiran.
- **"Buka di tab baru":** `const tab = window.open('', '_blank')` dipanggil langsung di dalam klik, supaya tidak diblokir. Setelah itu `tab.location.href = await ambilTautan(false)`. Kalau gagal, tutup tab dan tampilkan toast galat.
- **"Unduh":** buat `<a href=await ambilTautan(true)>` lalu `click()`. Server sudah mengirim `attachment`.
- Selama tautan dimuat, tampil `role="status"` "Memuat pratinjau…". Kalau gagal, tampil pesan galat dan tombol "Coba lagi".

- [ ] **Step 3: Catat adendum**

Pemeriksaan di browser ditambah aturan yang sama dengan backend:
- `tanggalAdendum` tidak boleh sebelum tanggal dokumen PKS/adendum terakhir: "Tanggal adendum tidak boleh sebelum PKS atau adendum terakhir ({formatTanggalSingkat})."
- `tanggalAdendum` tidak boleh setelah hari ini: "Tanggal adendum tidak boleh setelah hari ini."

Simpan:
1. `catatAdendum(kontrak.id, { revisi: kontrak.revisi, tanggalAdendum, tanggalBerakhir, nilai: Number(nilai) }, isian.file.berkas, kunci)`. Kunci dibuat saat dialog terbuka dan dibuang saat isian berubah.
2. Dialog memakai `memproses`.
3. Galat dipetakan seperti Task 4: `kolom` (`tanggalAdendum`, `tanggalBerakhir`, `nilai`, `file`), `DATA_SUDAH_BERUBAH` lewat kotak `role="alert"` dan tombol "Muat data terbaru", selain itu toast.
4. Kalau berhasil, toast tetap seperti sekarang, lalu pindah ke Detail.

- [ ] **Step 4: Periksa**

Run: `npm test && npx tsc -b && npm run lint && npm run build`
Expected: semua PASS.

- [ ] **Step 5: Commit**

```bash
git add src
git commit -m "frontend: unggah dokumen, pratinjau lewat tautan, dan catat adendum lewat API"
```

---

### Task 6: Uji di browser dengan backend, lalu dokumentasi

**Files:**
- Modify: `README.md`, `docs/RANCANGAN-BACKEND.md`

- [ ] **Step 1: Nyalakan** backend (`uvicorn` di port 8000) dan `npm run dev` di latar belakang. Database pengembangan sudah berisi akun dan kontrak contoh.

- [ ] **Step 2: Periksa di browser (Playwright), catat hasil setiap baris**

1. Masuk sebagai Wahyu Contoh: Beranda dan Kontrak menampilkan 9 kontrak contoh dan aktivitas dari server.
2. Buka `/kontrak/<id kontrak 3>` langsung lewat alamat. Tampil "Memuat data kontrak…" lalu Detail, dengan 6 dokumen urut PKS sampai Adendum 5.
3. Pratinjau PDF tampil. "Buka di tab baru" membuka tab tanpa diblokir. "Unduh" mengunduh file.
4. Tambah kontrak uji "Kontrak Uji Contoh" dengan file PDF kecil. Klik ganda "Simpan" di dialog. Hasilnya hanya satu `POST /api/kontrak`, dan hanya satu kontrak baru tampil di daftar.
5. Tambah lagi dengan nomor PKS yang sama. Pesan nomor PKS dipakai tampil di bawah kotak Nomor PKS.
6. Ubah nilai kontrak uji. Muncul "Perubahan kontrak tersimpan.", dan riwayat Detail mencatat "Mengubah kontrak …".
7. Buka form ubah kontrak uji di dua tab. Simpan di tab 1. Simpan di tab 2: kotak "Kontrak ini baru saja diubah orang lain…" tampil, dan "Muat data terbaru" mengisi data tab 1.
8. Unggah BAST di Detail. Toast muncul setelah server menjawab, dan dokumen baru terpilih.
9. Catat adendum kontrak uji dengan tanggal hari ini dan akhir +1 tahun. Detail menunjukkan akhir baru dan "Sudah dilakukan adendum". Tanggal adendum besok ditolak dengan pesan dari aturan di atas.
10. Tandai selesai, lalu buka kembali.
11. Hapus kontrak uji dari daftar Kontrak. Kontrak hilang, dan riwayat "Menghapus kontrak …" tampil di Admin (masuk sebagai Admin Contoh).
12. Matikan backend, lalu muat ulang `/kontrak`. Kotak galat dengan "Coba lagi" tampil. Nyalakan backend, klik "Coba lagi", dan daftar tampil.
13. Konsol tidak menampilkan galat merah selain permintaan yang memang sengaja gagal.

Expected: 13 dari 13 sesuai. Kontrak uji sudah terhapus di akhir, dan kontrak contoh tidak berubah. Yang tidak sesuai diperbaiki dengan systematic-debugging; untuk fungsi murni, tambah uji yang gagal dulu.
Catatan: Chromium headless Playwright tidak punya penampil PDF. Untuk baris 3, cukup periksa bahwa `<iframe>` memuat tautan `/api/berkas/...` dengan jawaban 200, lalu catat bahwa tampilan PDF di Chrome sungguhan perlu dicek Hisyam sekali.

- [ ] **Step 3: Dokumentasi**

`README.md`: website memakai data kontrak dari server, dan kontrak contoh berasal dari `seed.py --contoh`.
`docs/RANCANGAN-BACKEND.md` bagian 8 langkah 3: frontend sudah (3B). Yang masih contoh: daftar akun Admin, notifikasi dibaca, dan email pengingat.

- [ ] **Step 4: Periksa akhir dan commit**

Run: `npm test && npx tsc -b && npm run lint && npm run build && (cd backend && .venv/bin/pytest -q)`
Expected: semua PASS.

```bash
git add README.md docs/RANCANGAN-BACKEND.md
git commit -m "docs: website memakai data kontrak dari server (fase 3B)"
```
