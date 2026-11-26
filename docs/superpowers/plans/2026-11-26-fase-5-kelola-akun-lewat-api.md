# Fase 5: Kelola akun (Admin) lewat API — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Daftar akun di menu Admin dan email pengingat di Profil dibaca dan diubah lewat backend, bukan data akun contoh di memori.

**Architecture:** Backend mendapat router `app/routers/akun.py` (8 endpoint di spec bagian 4 "Akun (admin)") dengan aturan bersama di `app/aturan_akun.py` (alasan nonaktif, cek email pengingat, penjaga admin terakhir) dan `wajib_admin()` di `deps.py`. Tidak ada migrasi: kolom akun sudah ada sejak 0001. Di frontend, `PenyediaData` memuat `GET /api/akun` dan `GET /api/akun/alasan-nonaktif` hanya untuk admin; fungsi akun menjadi async dan mengganti akun di daftar dengan jawaban server. Fungsi murni di `src/lib/akunApi.ts` diuji Vitest; halaman diperiksa di browser.

**Tech Stack:** FastAPI + SQLAlchemy + pytest (Neon cabang uji), React 19 + TypeScript 6 + Vitest 5. Tanpa pustaka baru.

**Spec:** `docs/RANCANGAN-BACKEND.md` bagian 2 (bentuk galat, kode 403 `KHUSUS_ADMIN`), 3 (tabel `akun`, `riwayat`), 4 "Akun (admin)", 8 langkah 5. Aturan produk di `CLAUDE.md` proyek: "Akun yang keluar dinonaktifkan dulu; hanya akun NONAKTIF yang boleh dihapus permanen (dengan konfirmasi, dicatat di riwayat)", "Menonaktifkan wajib memilih alasan (`ALASAN_NONAKTIF`) + keterangan" (di UI saat ini keterangan boleh kosong, hanya alasan yang wajib), email pengingat "Diatur pemilik akun (halaman Profil) atau admin ... perubahan dicatat di riwayat".

## Global Constraints

- Tanpa pustaka baru. "Jangan menambah library baru tanpa bertanya dulu." Uji frontend hanya fungsi murni (Vitest node).
- "JANGAN commit atau push tanpa izin Hisyam." Commit lokal per task (izin diberikan lewat /executing-plans); push tidak termasuk. Jangan commit `.env*`, `backend/berkas/`.
- Data contoh fiktif dan berkata "Contoh". Uji memakai akun dari `seed.py --contoh` atau fixture; akun yang dibuat saat uji browser dihapus lagi di akhir.
- UI Bahasa Indonesia; kontras teks 4,5:1, garis isian dan ikon 3:1; warna hanya token; tombol yang menunggu server memakai `TombolProses` / `DialogKonfirmasi memproses` (fokus tetap, status dibacakan).
- `sandiSementara` hanya ada di jawaban `POST /akun` dan `POST /akun/{id}/reset-sandi`. Tidak pernah di `GET /akun`, riwayat, log, atau `AkunKeluar`.
- Riwayat akun memakai `aksi="akun"` dan kalimat yang sama dengan purwarupa (lihat Task 1–3). Riwayat akun hanya terlihat admin (sudah diatur `routers/riwayat.py`).
- Pesan isian sama dengan frontend sekarang (`DialogTambahAkun.tsx`, `cekEmailNotifikasi` di `src/lib/akun.ts`); backend mengirimnya sebagai `kolom` 422/409 dan frontend menampilkannya apa adanya.
- Peran ditulis "Admin" / "Pengguna" (bukan "Admin IT").
- Kerja langsung di `main`. Pengingat: jangan menjalankan panel dan terminal Claude bersamaan di project yang sama.

## Review Focus

1. **Dua admin menonaktifkan satu sama lain pada saat bersamaan.** Harus tetap tersisa minimal satu admin aktif. Penjaga mengunci baris admin aktif (`FOR UPDATE`) lalu menghitung ulang. Diuji di Task 2 (`test_penjaga_admin_tersisa_saat_pelaku_sudah_nonaktif`).
2. **Email kantor dengan huruf besar/spasi yang sama dengan akun lain** (`"  Dewi.Contoh@BBT.go.id "`). Ditolak 409 `EMAIL_SUDAH_ADA` dengan pesan di kolom email; tersimpan huruf kecil tanpa spasi. Diuji di Task 1.
3. **Sesi yang masih terbuka milik akun yang baru dinonaktifkan atau di-reset sandinya.** Permintaan berikutnya ditolak 401 (pengguna diarahkan ke Masuk). Diuji di Task 2.
4. **Pengguna biasa memanggil endpoint admin, atau mengubah email pengingat orang lain.** 403 `KHUSUS_ADMIN`; mengubah email pengingat sendiri tetap boleh. Diuji di Task 1 dan Task 3.
5. **Admin lain sudah menghapus/menonaktifkan akun yang masih tampil di layar.** Aksi kedua mendapat 404/409 dengan pesan jelas, lalu daftar akun dimuat ulang (tidak menampilkan keadaan basi). Diuji di Task 4 (`perluMuatUlangAkun`) dan Task 5 (browser).

---

## File Structure

- Create `backend/app/aturan_akun.py`: `ALASAN_NONAKTIF`, `cek_email_notifikasi`, `pastikan_admin_tersisa`, `tolak_akun_sendiri`.
- Modify `backend/app/security.py`: `buat_sandi_sementara()`.
- Modify `backend/app/deps.py`: `wajib_admin()`.
- Modify `backend/app/schemas.py`: isian dan jawaban akun.
- Create `backend/app/routers/akun.py`; register di `backend/app/main.py`.
- Modify `backend/tests/conftest.py`: fixture `token_admin`.
- Create `backend/tests/test_akun_tambah.py`, `test_akun_ubah.py`, `test_akun_email.py`.
- Modify `backend/seed.py` (komentar `SANDI_CONTOH` tidak lagi menunjuk `akunContoh.ts`).
- Create `src/lib/akunApi.ts` (+ `akunApi.test.ts`).
- Modify `src/types/kontrak.ts` (`Akun.sandi` dihapus), `src/lib/akun.ts` (`ALASAN_NONAKTIF` dihapus), `src/lib/data.ts`, `src/components/PenyediaData.tsx`.
- Delete `src/data/akunContoh.ts`.
- Modify `src/pages/Admin.tsx`, `src/components/DialogTambahAkun.tsx`, `src/components/DialogEmailNotifikasi.tsx`.
- Modify `docs/RANCANGAN-BACKEND.md` (bagian 4 "Akun", 8 langkah 5), `README.md`.

---

### Task 1: Backend — aturan akun, `wajib_admin`, daftar akun, alasan nonaktif, tambah akun

**Files:**
- Create: `backend/app/aturan_akun.py`, `backend/app/routers/akun.py`, `backend/tests/test_akun_tambah.py`
- Modify: `backend/app/security.py`, `backend/app/deps.py`, `backend/app/schemas.py`, `backend/app/main.py`, `backend/tests/conftest.py`

**Interfaces:**
- Consumes: `akun_masuk`, `catat_riwayat(db, oleh, aksi, rincian)`, `ke_akun(a) -> AkunKeluar`, `acak_sandi`, `GalatApi(status, kode, detail, kolom=?)`, fixture `buat_akun(**ubah) -> Akun`, `klien`, `SANDI_CONTOH`.
- Produces:
  - `app.security.buat_sandi_sementara() -> str`: 10 karakter dari `ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnpqrstuvwxyz23456789` dengan `secrets.choice`.
  - `app.deps.wajib_admin(akun: Akun = Depends(akun_masuk)) -> Akun`: bukan admin → 403 `KHUSUS_ADMIN`, detail `"Hanya admin yang bisa mengelola akun."`.
  - `app.aturan_akun.ALASAN_NONAKTIF: tuple[str, ...]` = salinan persis 5 butir `src/lib/akun.ts`.
  - `app.aturan_akun.POLA_EMAIL = r"^[^\s@]+@[^\s@]+\.[^\s@]+$"`.
  - `app.aturan_akun.cek_email_notifikasi(teks: str, email_kantor: str) -> str`: `""` kalau sah atau kosong; pesan sama dengan `cekEmailNotifikasi`.
  - `app.aturan_akun.cari_akun(db, id: int) -> Akun`: `db.get(Akun, id, with_for_update=True)`; tidak ada → 404 `TIDAK_DITEMUKAN` `"Akun tidak ditemukan. Mungkin sudah dihapus admin lain."`.
  - Schemas: `IsianAkunBaru{nama≤200, email≤254, jabatan≤200, peran: Literal["pengguna","admin"], email_notifikasi: str|None≤254}`, `HasilAkunBaru{akun: AkunKeluar, sandi_sementara: str}`, `SandiSementara{sandi_sementara: str}`.
  - Fixture `token_admin(buat_akun, klien)`: membuat `Admin Contoh` (`admin.contoh@bbt.go.id`, peran admin), masuk, mengembalikan header.
  - Router `/api/akun`: `GET ""` → `list[AkunKeluar]` urut `id`; `GET /alasan-nonaktif` → `list[str]`; `POST ""` → 201 `HasilAkunBaru`. Semua memakai `wajib_admin`.

- [ ] **Step 1: Write the failing tests** in `backend/tests/test_akun_tambah.py`

```python
ISIAN = {"nama": "Dewi Contoh", "email": "dewi.contoh@bbt.go.id", "jabatan": "Tim Pengadaan", "peran": "pengguna"}

def test_daftar_akun_hanya_admin(klien, token_wahyu):
    r = klien.get("/api/akun", headers=token_wahyu)
    assert r.status_code == 403 and r.json()["kode"] == "KHUSUS_ADMIN"

def test_daftar_akun_tanpa_sandi(klien, token_admin, buat_akun):
    r = klien.get("/api/akun", headers=token_admin)
    assert r.status_code == 200
    [a] = r.json()
    assert a["email"] == "admin.contoh@bbt.go.id" and a["peran"] == "admin"
    assert not {"sandi", "passwordHash", "sandiSementara"} & set(a)

def test_alasan_nonaktif_sama_dengan_frontend(klien, token_admin):
    assert klien.get("/api/akun/alasan-nonaktif", headers=token_admin).json() == [
        "Pindah divisi atau unit", "Keluar dari kantor (resign atau pensiun)",
        "Masa kerja atau magang selesai", "Cuti panjang", "Lainnya"]

def test_tambah_akun_memberi_sandi_sementara_sekali(klien, token_admin, db):
    r = klien.post("/api/akun", json={**ISIAN, "emailNotifikasi": "dewi.contoh.pribadi@gmail.com"}, headers=token_admin)
    assert r.status_code == 201, r.text
    h = r.json()
    assert len(h["sandiSementara"]) == 10 and h["akun"]["aktif"] is True
    assert h["akun"]["emailNotifikasi"] == "dewi.contoh.pribadi@gmail.com"
    # Sandi sementara bisa dipakai masuk, dan tidak muncul lagi di daftar.
    assert klien.post("/api/auth/masuk", json={"email": ISIAN["email"], "sandi": h["sandiSementara"]}).status_code == 200
    assert h["sandiSementara"] not in klien.get("/api/akun", headers=token_admin).text
    # riwayat: aksi "akun", rincian "Membuat akun Dewi Contoh (Pengguna)", tanpa sandi

def test_tambah_akun_email_dirapikan_dan_ganda_409(klien, token_admin):
    r = klien.post("/api/akun", json={**ISIAN, "email": "  Dewi.Contoh@BBT.go.id "}, headers=token_admin)
    assert r.json()["akun"]["email"] == "dewi.contoh@bbt.go.id"
    r = klien.post("/api/akun", json={**ISIAN, "email": "DEWI.contoh@bbt.go.id"}, headers=token_admin)
    assert r.status_code == 409 and r.json()["kode"] == "EMAIL_SUDAH_ADA"
    assert r.json()["kolom"]["email"] == "Email ini sudah punya akun. Pakai Reset sandi kalau pemiliknya lupa kata sandi."

def test_tambah_akun_isian_salah_422(klien, token_admin):
    r = klien.post("/api/akun", json={**ISIAN, "nama": " ", "email": "bukan-email", "jabatan": "",
                                      "emailNotifikasi": "dewi.contoh@bbt.go.id"}, headers=token_admin)
    assert r.status_code == 422
    assert r.json()["kolom"] == {
        "nama": "Isi nama lengkap pemilik akun.",
        "email": "Format email belum benar, misalnya nama@banktanah.id.",
        "jabatan": "Isi jabatan, misalnya Tim Pengadaan."}
    # email pengingat sama dengan email kantor:
    r = klien.post("/api/akun", json={**ISIAN, "emailNotifikasi": "Dewi.Contoh@bbt.go.id"}, headers=token_admin)
    assert r.json()["kolom"]["emailNotifikasi"] == "Ini sama dengan email kantor. Isi email pribadi, atau kosongkan."
```

Also unit-test `buat_sandi_sementara()` (10 karakter, hanya dari huruf yang diizinkan, dua panggilan berbeda) and `cek_email_notifikasi("", "x@y.id") == ""`, `cek_email_notifikasi("a@b", "x@y.id") == "Format email belum benar, misalnya nama.anda@gmail.com."`. Assert the riwayat row (`aksi`, `rincian`) for the create test via `db`.

- [ ] **Step 2: Run to verify they fail**

Run: `cd backend && .venv/bin/python -m pytest -q tests/test_akun_tambah.py`
Expected: FAIL (404 for `/api/akun`, fixture `token_admin` not found, ImportError for `buat_sandi_sementara`).

- [ ] **Step 3: Implement** `buat_sandi_sementara`, `wajib_admin`, `aturan_akun.py` (Task 1 parts), schemas, fixture `token_admin`, and `routers/akun.py` (`GET`, `GET /alasan-nonaktif`, `POST`); register in `main.py`.

POST rules: trim `nama`, `jabatan`, `email_notifikasi`; email `strip().lower()`. Collect all field errors into one 422 `ISIAN_TIDAK_SAH` with `kolom` (keys camelCase); empty email → `"Isi email kantor, misalnya nama@banktanah.id."`. Duplicate email: check first, and also catch `IntegrityError` on commit (race) → same 409. Empty `emailNotifikasi` stored as `None`. Riwayat: `f"Membuat akun {nama} ({'Admin' if peran == 'admin' else 'Pengguna'})"`.

- [ ] **Step 4: Run to verify they pass**

Run: `cd backend && .venv/bin/python -m pytest -q tests/test_akun_tambah.py`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add backend/app/aturan_akun.py backend/app/routers/akun.py backend/app/security.py backend/app/deps.py backend/app/schemas.py backend/app/main.py backend/tests/conftest.py backend/tests/test_akun_tambah.py
git commit -m "backend: daftar dan tambah akun (admin)"
```

---

### Task 2: Backend — reset sandi, nonaktifkan, aktifkan, hapus

**Files:**
- Modify: `backend/app/aturan_akun.py`, `backend/app/routers/akun.py`, `backend/app/schemas.py`
- Test: `backend/tests/test_akun_ubah.py`

**Interfaces:**
- Consumes: Task 1 (`cari_akun`, `wajib_admin`, `buat_sandi_sementara`, `SandiSementara`, `ALASAN_NONAKTIF`, `token_admin`).
- Produces:
  - `aturan_akun.tolak_akun_sendiri(oleh: Akun, target: Akun) -> None`: sama → 409 `AKUN_SENDIRI` `"Akun Anda sendiri tidak bisa diubah dari menu ini. Pakai halaman Profil."`.
  - `aturan_akun.pastikan_admin_tersisa(db: Session, target: Akun) -> None`: kunci semua baris `Akun` dengan `peran="admin"` dan `aktif=True` (`with_for_update`, urut id), lalu kalau tidak ada admin aktif selain `target` → 409 `ADMIN_TERAKHIR` `"Harus ada minimal satu admin aktif. Buat atau aktifkan admin lain dulu."`. Dipanggil sebelum menonaktifkan akun ber-peran admin.
  - Schema `IsianNonaktif{alasan: str≤200, keterangan: str = ""≤1000}`.
  - Endpoint: `POST /{id}/reset-sandi` → `SandiSementara`; `POST /{id}/nonaktifkan` → `AkunKeluar`; `POST /{id}/aktifkan` → `AkunKeluar`; `DELETE /{id}` → 204.

- [ ] **Step 1: Write the failing tests** in `backend/tests/test_akun_ubah.py` (helper `_wahyu_id(klien, token_admin)` mencari id Wahyu Contoh dari `GET /api/akun` setelah fixture `token_wahyu` dibuat)

```python
def test_reset_sandi_membatalkan_sesi_lama(klien, token_admin, token_wahyu):
    id_ = _wahyu_id(klien, token_admin)
    r = klien.post(f"/api/akun/{id_}/reset-sandi", headers=token_admin)
    assert r.status_code == 200 and len(r.json()["sandiSementara"]) == 10
    assert klien.get("/api/kontrak", headers=token_wahyu).status_code == 401
    # riwayat: "Mereset kata sandi Wahyu Contoh"

def test_nonaktifkan_wajib_alasan_dari_daftar(klien, token_admin, token_wahyu):
    r = klien.post(f"/api/akun/{_wahyu_id(klien, token_admin)}/nonaktifkan", json={"alasan": "Bosan", "keterangan": ""}, headers=token_admin)
    assert r.status_code == 422 and r.json()["kolom"]["alasan"] == "Pilih alasan dari daftar."

def test_nonaktifkan_mencatat_alasan_dan_menutup_sesi(klien, token_admin, token_wahyu, db):
    id_ = _wahyu_id(klien, token_admin)
    r = klien.post(f"/api/akun/{id_}/nonaktifkan", json={"alasan": "Cuti panjang", "keterangan": "Contoh cuti 3 bulan"}, headers=token_admin)
    a = r.json()
    assert a["aktif"] is False and a["nonaktif"]["alasan"] == "Cuti panjang" and a["nonaktif"]["oleh"] == "Admin Contoh"
    assert a["nonaktif"]["waktu"].endswith("+07:00")
    assert klien.get("/api/kontrak", headers=token_wahyu).status_code == 401
    # riwayat: "Menonaktifkan akun Wahyu Contoh. Alasan: Cuti panjang (Contoh cuti 3 bulan)"
    assert klien.post(f"/api/akun/{id_}/nonaktifkan", json={"alasan": "Cuti panjang"}, headers=token_admin).json()["kode"] == "SUDAH_NONAKTIF"

def test_aktifkan_mengosongkan_catatan_nonaktif(klien, token_admin, token_wahyu):
    # nonaktifkan dulu, lalu aktifkan → 200, "nonaktif" tidak ada di jawaban; aktifkan lagi → 409 SUDAH_AKTIF
    # riwayat: "Mengaktifkan akun Wahyu Contoh"; Wahyu bisa masuk lagi dengan sandi lama
    ...

def test_hapus_hanya_akun_nonaktif(klien, token_admin, token_wahyu):
    id_ = _wahyu_id(klien, token_admin)
    r = klien.delete(f"/api/akun/{id_}", headers=token_admin)
    assert r.status_code == 409 and r.json()["kode"] == "AKUN_MASIH_AKTIF"
    klien.post(f"/api/akun/{id_}/nonaktifkan", json={"alasan": "Lainnya"}, headers=token_admin)
    assert klien.delete(f"/api/akun/{id_}", headers=token_admin).status_code == 204
    assert klien.delete(f"/api/akun/{id_}", headers=token_admin).status_code == 204  # aman diulang
    # riwayat: "Menghapus akun Wahyu Contoh (wahyu.contoh@bbt.go.id). Alasan nonaktif: Lainnya."
    # riwayat lama milik Wahyu tetap ada dengan oleh_nama "Wahyu Contoh" (oleh_id menjadi NULL)

def test_tidak_bisa_mengubah_akun_sendiri(klien, token_admin):
    id_ = klien.get("/api/akun", headers=token_admin).json()[0]["id"]
    for r in (klien.post(f"/api/akun/{id_}/nonaktifkan", json={"alasan": "Lainnya"}, headers=token_admin),
              klien.post(f"/api/akun/{id_}/reset-sandi", headers=token_admin),
              klien.delete(f"/api/akun/{id_}", headers=token_admin)):
        assert r.status_code == 409 and r.json()["kode"] == "AKUN_SENDIRI"

def test_penjaga_admin_tersisa_saat_pelaku_sudah_nonaktif(db, buat_akun):
    from app.aturan_akun import pastikan_admin_tersisa
    a = buat_akun(nama="Admin Satu Contoh", email="admin1.contoh@bbt.go.id", peran="admin")
    b = buat_akun(nama="Admin Dua Contoh", email="admin2.contoh@bbt.go.id", peran="admin")
    a.aktif = False; db.commit()  # admin lain sudah dinonaktifkan di permintaan yang menang lebih dulu
    with pytest.raises(GalatApi) as e:
        pastikan_admin_tersisa(db, b)
    assert e.value.kode == "ADMIN_TERAKHIR"

def test_akun_tidak_ada_404(klien, token_admin):
    for r in (klien.post("/api/akun/999/reset-sandi", headers=token_admin),
              klien.post("/api/akun/999/aktifkan", headers=token_admin)):
        assert r.status_code == 404 and r.json()["kode"] == "TIDAK_DITEMUKAN"
```

Fill the `...` test with the assertions in its comments, and assert each riwayat sentence through `db` exactly as written in the comments. Check the attribute name on `GalatApi` for the code (`kode`) in `app/galat.py` before writing the assertion.

- [ ] **Step 2: Run to verify they fail**

Run: `cd backend && .venv/bin/python -m pytest -q tests/test_akun_ubah.py`
Expected: FAIL (405/404 for the new paths, ImportError for `pastikan_admin_tersisa`).

- [ ] **Step 3: Implement** the four endpoints and the two guards.

Order inside each handler: `cari_akun` (row lock) → `tolak_akun_sendiri` → state check (`SUDAH_NONAKTIF` `"Akun ini sudah nonaktif."` / `SUDAH_AKTIF` `"Akun ini sudah aktif."` / `AKUN_MASIH_AKTIF` `"Nonaktifkan akun ini dulu sebelum menghapusnya."`) → for nonaktifkan of an admin: `pastikan_admin_tersisa` → change → `catat_riwayat` → commit. Reset sandi sets `password_hash = acak_sandi(sandi)` (old tokens die through `sidik_sandi`). Nonaktifkan fills `nonaktif_alasan`, `nonaktif_keterangan` (trimmed, `None` when empty), `nonaktif_waktu = now(ZONA)`, `nonaktif_oleh = oleh.nama`; aktifkan clears all four. Delete of a missing id → 204 without riwayat. `alasan` not in `ALASAN_NONAKTIF` → 422 `kolom.alasan = "Pilih alasan dari daftar."`. Riwayat sentences exactly as in the test comments; the keterangan part is `f" ({keterangan})"` only when non-empty, and the delete sentence's `f" Alasan nonaktif: {alasan}."` only when `nonaktif_alasan` is set.

- [ ] **Step 4: Run to verify they pass**

Run: `cd backend && .venv/bin/python -m pytest -q tests/test_akun_ubah.py tests/test_akun_tambah.py`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add backend/app/aturan_akun.py backend/app/routers/akun.py backend/app/schemas.py backend/tests/test_akun_ubah.py
git commit -m "backend: reset sandi, nonaktifkan, aktifkan, dan hapus akun"
```

---

### Task 3: Backend — email pengingat, seed, dokumen spec

**Files:**
- Modify: `backend/app/routers/akun.py`, `backend/app/schemas.py`, `backend/seed.py`, `docs/RANCANGAN-BACKEND.md`
- Test: `backend/tests/test_akun_email.py`

**Interfaces:**
- Consumes: `cek_email_notifikasi`, `cari_akun`, `akun_masuk`.
- Produces: Schema `IsianEmailNotifikasi{email_notifikasi: str≤254}`; `PUT /api/akun/{id}/email-notifikasi` → `AkunKeluar` (admin, atau pemilik akun; selain itu 403 `KHUSUS_ADMIN`).

- [ ] **Step 1: Write the failing tests**

```python
def test_pemilik_mengatur_email_pengingat_sendiri(klien, token_wahyu, db):
    saya = klien.get("/api/auth/saya", headers=token_wahyu).json()
    r = klien.put(f"/api/akun/{saya['id']}/email-notifikasi", json={"emailNotifikasi": " wahyu.contoh.pribadi@gmail.com "}, headers=token_wahyu)
    assert r.status_code == 200 and r.json()["emailNotifikasi"] == "wahyu.contoh.pribadi@gmail.com"
    # riwayat: "Mengatur email pengingat Wahyu Contoh ke wahyu.contoh.pribadi@gmail.com"
    r = klien.put(f"/api/akun/{saya['id']}/email-notifikasi", json={"emailNotifikasi": ""}, headers=token_wahyu)
    assert "emailNotifikasi" not in r.json()
    # riwayat: "Mengembalikan email pengingat Wahyu Contoh ke email kantor"

def test_pengguna_tidak_bisa_mengatur_email_orang_lain(klien, token_wahyu, token_admin):
    id_admin = klien.get("/api/akun", headers=token_admin).json()[0]["id"]
    r = klien.put(f"/api/akun/{id_admin}/email-notifikasi", json={"emailNotifikasi": ""}, headers=token_wahyu)
    assert r.status_code == 403 and r.json()["kode"] == "KHUSUS_ADMIN"

def test_admin_mengatur_email_pengingat_akun_lain_dan_isian_salah(klien, token_admin, token_wahyu):
    # admin → 200; "Wahyu.Contoh@bbt.go.id" → 422 kolom.emailNotifikasi "Ini sama dengan email kantor. ..."
    # tanpa perubahan (alamat sama) → 200 dan tidak ada riwayat baru
    ...
```

Fill the `...` test with the assertions in its comments.

- [ ] **Step 2: Run to verify they fail**

Run: `cd backend && .venv/bin/python -m pytest -q tests/test_akun_email.py`
Expected: FAIL (405 for the new path).

- [ ] **Step 3: Implement** the PUT endpoint (depends on `akun_masuk`, checks `oleh.peran == "admin" or oleh.id == id`), trim input, empty → `None`, riwayat only when the value changes. Update `seed.py` comment on `SANDI_CONTOH` (no longer refers to `src/data/akunContoh.ts`). In `docs/RANCANGAN-BACKEND.md` bagian 4 "Akun (admin)", add the codes `KHUSUS_ADMIN`, `EMAIL_SUDAH_ADA`, `AKUN_SENDIRI`, `SUDAH_NONAKTIF`, `SUDAH_AKTIF`, `ADMIN_TERAKHIR`, and that delete of a missing account is 204; bagian 8 langkah 5 "Backend sudah (tanggal)".

- [ ] **Step 4: Run the whole backend suite**

Run: `cd backend && .venv/bin/python -m pytest -q`
Expected: all pass (192 existing + new).

- [ ] **Step 5: Commit**

```bash
git add backend/app/routers/akun.py backend/app/schemas.py backend/seed.py backend/tests/test_akun_email.py docs/RANCANGAN-BACKEND.md
git commit -m "backend: email pengingat lewat API dan catatan rancangan akun"
```

---

### Task 4: Frontend — fungsi murni akun

**Files:**
- Create: `src/lib/akunApi.ts`, `src/lib/akunApi.test.ts`

**Interfaces:**
- Consumes: `GalatApi` (`src/lib/api.ts`), `Akun` and `IsianAkunBaru` types.
- Produces:
  - `type IsianAkunApi = { nama: string; email: string; jabatan: string; peran: Peran; emailNotifikasi?: string }`
  - `isianAkunApi(isi: IsianAkunBaru): IsianAkunApi`: trim every text field; `emailNotifikasi` omitted when empty after trim. Email is trimmed, not lowercased (the server owns that rule).
  - `gantiAkunDiDaftar(daftar: Akun[], baru: Akun): Akun[]`: replace by id, or append at the end when new.
  - `buangAkun(daftar: Akun[], id: string): Akun[]`
  - `perluMuatUlangAkun(e: unknown): boolean`: true for `GalatApi` with status 404, or `kode` in `AKUN_MASIH_AKTIF`, `SUDAH_NONAKTIF`, `SUDAH_AKTIF`, `ADMIN_TERAKHIR`.

- [ ] **Step 1: Write the failing tests**

```ts
describe('isianAkunApi()', () => {
  it('merapikan spasi dan membuang email pengingat kosong', () => {
    expect(isianAkunApi({ nama: ' Dewi Contoh ', email: ' Dewi.Contoh@bbt.go.id ', jabatan: ' Tim Pengadaan ', peran: 'pengguna', emailNotifikasi: '  ' }))
      .toEqual({ nama: 'Dewi Contoh', email: 'Dewi.Contoh@bbt.go.id', jabatan: 'Tim Pengadaan', peran: 'pengguna' })
  })
})
describe('gantiAkunDiDaftar()', () => {
  it('mengganti akun yang sama tanpa mengubah urutan', ...)   // [a, b] + b' → [a, b']
  it('menambah akun baru di akhir', ...)                       // [a] + c → [a, c]
})
describe('perluMuatUlangAkun()', () => {
  it('404 dan bentrok keadaan akun perlu memuat ulang', ...)  // 404, AKUN_MASIH_AKTIF, SUDAH_NONAKTIF, SUDAH_AKTIF, ADMIN_TERAKHIR → true
  it('galat isian dan jaringan tidak', ...)                   // 422 ISIAN_TIDAK_SAH, 409 EMAIL_SUDAH_ADA, status 0, new Error() → false
})
```

Also `buangAkun([a, b], a.id)` → `[b]`. Fill each `...` with the values in its comment.

- [ ] **Step 2: Run to verify they fail**

Run: `npx vitest run src/lib/akunApi.test.ts`
Expected: FAIL (module not found).

- [ ] **Step 3: Implement** `src/lib/akunApi.ts`.

- [ ] **Step 4: Run to verify they pass**

Run: `npx vitest run src/lib/akunApi.test.ts`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add src/lib/akunApi.ts src/lib/akunApi.test.ts
git commit -m "frontend: fungsi murni untuk akun lewat API"
```

---

### Task 5: Frontend — Admin, tambah akun, email pengingat lewat API

**Files:**
- Modify: `src/types/kontrak.ts`, `src/lib/akun.ts`, `src/lib/data.ts`, `src/components/PenyediaData.tsx`, `src/pages/Admin.tsx`, `src/components/DialogTambahAkun.tsx`, `src/components/DialogEmailNotifikasi.tsx`, `README.md`, `docs/RANCANGAN-BACKEND.md`
- Delete: `src/data/akunContoh.ts`

**Interfaces:**
- Consumes: Task 4 helpers; `api`, `pesanGalat`, `pesanKolom`, `sesiBerganti`; `GagalMuat`, `TombolProses`, `DialogKonfirmasi memproses`.
- Produces (`NilaiData` in `src/lib/data.ts`):
  - `akun: Akun[]`, `akunDimuat: boolean`, `galatAkun: string`, `muatUlangAkun: () => void`, `alasanNonaktif: string[]`
  - `tambahAkun(isi: IsianAkunBaru): Promise<string>` (returns `sandiSementara`)
  - `resetSandi(akunId: string): Promise<string>`
  - `ubahAktifAkun(akunId: string, aktif: boolean, alasan?: Pick<CatatanNonaktif, 'alasan' | 'keterangan'>): Promise<void>`
  - `hapusAkun(akunId: string): Promise<void>`
  - `ubahEmailNotifikasi(akunId: string, email: string): Promise<void>`
  - `Akun.sandi` and `ALASAN_NONAKTIF` are removed; `src/data/akunContoh.ts` is deleted.

- [ ] **Step 1: Data layer.** In `PenyediaData`, load `GET /api/akun` and `GET /api/akun/alasan-nonaktif` together only when `pengguna?.peran === 'admin'` (keyed state like `useRiwayat`, so a list from a previous session never shows; reset on Keluar and session expiry). Every account function calls the matching endpoint, puts the answer in `akun` with `gantiAkunDiDaftar`/`buangAkun`, bumps `nomorPerubahan` (riwayat reloads), and updates `pengguna` when `akunId === pengguna.id`. On `perluMuatUlangAkun(e)` reload the list, then rethrow. `ubahEmailNotifikasi` for a non-admin only updates `pengguna`.

- [ ] **Step 2: Type check**

Run: `npx tsc -b`
Expected: errors only in `Admin.tsx`, `DialogTambahAkun.tsx`, `DialogEmailNotifikasi.tsx` (sync → async, removed `ALASAN_NONAKTIF`/`sandi`).

- [ ] **Step 3: Pages.**
  - `Admin.tsx`: account tab shows `Memuat akun…` (`role="status"`), or `GagalMuat` "Akun belum bisa dimuat." with `muatUlangAkun`. "(Anda)" is matched by `pengguna.id` (remove the email-matching comment). Reset, nonaktifkan, and hapus dialogs pass `memproses` and keep the dialog open on failure with a toast `pesanGalat(e)`; success toasts stay as today. Alasan options come from `alasanNonaktif`. "Aktifkan" from the row menu awaits the call and toasts the result.
  - `DialogTambahAkun.tsx`: `onSimpan: (isi) => Promise<void>` and prop `memproses`. Server `kolom` errors (`pesanKolom(e, 'email')`, `nama`, `jabatan`, `emailNotifikasi`) show under the matching field; any other error shows as a `role="alert"` line in the dialog. Keep the client checks.
  - `DialogEmailNotifikasi.tsx`: await `ubahEmailNotifikasi`, `memproses` while saving, server `kolom.emailNotifikasi` under the field, dialog stays open on failure.
  - Update the header comments of `data.ts` / `PenyediaData.tsx` (accounts are no longer sample data), `README.md`, and `docs/RANCANGAN-BACKEND.md` bagian 8 langkah 5 ("Frontend sudah").

- [ ] **Step 4: Checks**

Run: `npx tsc -b && npx eslint src && npm test && npm run build`
Expected: all pass.

- [ ] **Step 5: Browser check** with backend and `npm run dev`, logged in as `admin.contoh@banktanah.id` (and `wahyu.contoh@banktanah.id` where noted):
  1. Admin shows the 6 seeded accounts; "(Anda)" on Admin Contoh.
  2. Tambah akun "Uji Contoh" (`uji.contoh@banktanah.id`): sandi sementara card appears; logging in with it works in a second context. Same email again → message under the email field.
  3. Reset sandi Uji Contoh → new card; the old session of Uji Contoh is sent to Masuk on its next action.
  4. Nonaktifkan Uji Contoh with "Cuti panjang"; filter Nonaktif shows alasan and "Admin Contoh". Aktifkan, then nonaktifkan again and hapus. Riwayat tab shows all five sentences.
  5. Wahyu Contoh: Profil → email pengingat saved, survives reload; Wahyu's riwayat does not show account entries.
  6. Stale screen: delete Uji Contoh through the API in another context, then click Reset sandi on the stale row → clear message and the list reloads.
  7. Backend stopped → "Akun belum bisa dimuat." with "Coba lagi" that recovers.
  The test account is deleted at the end; Wahyu's email pengingat is set back to its seed value.

- [ ] **Step 6: Commit**

```bash
git add -A src README.md docs/RANCANGAN-BACKEND.md
git commit -m "frontend: kelola akun dan email pengingat lewat API"
```
