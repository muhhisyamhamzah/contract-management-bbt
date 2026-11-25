# Fase 3A: Backend kontrak, dokumen (disk), dan riwayat — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Backend menyediakan semua endpoint kontrak, dokumen, dan riwayat yang dibutuhkan halaman Beranda, Kontrak, Detail, form, dan Catat adendum, dengan file disimpan di disk server (diganti R2 di fase 4 tanpa mengubah API).

**Architecture:** Router baru `kontrak.py`, `dokumen.py`, dan `riwayat.py` di atas pola fase 1 (`GalatApi`, `akun_masuk`, `catat_riwayat`, skema camelCase). Satu modul `berkas.py` menyembunyikan tempat file disimpan (folder lokal sekarang) dan membuat tautan bertanda tangan HMAC yang berlaku 10 menit, meniru tautan R2. `versi.py` adalah padanan `src/lib/versiKontrak.ts`; `idempotensi.py` menjaga POST yang bisa membuat data ganda. Frontend belum diubah: itu rencana 3B.

**Tech Stack:** FastAPI 0.141.1, SQLAlchemy 2.0.54, Alembic 1.20.0, psycopg 3, pytest 9.2.0, httpx 0.28.1, **python-multipart 0.0.34 (baru, diizinkan Hisyam 25 Nov 2026)**.

**Spec:** `docs/RANCANGAN-BACKEND.md` (bagian 2, 3 tabel `kontrak`/`dokumen`/`riwayat`/`kunci_idempotensi`, 4 "Kontrak", "Dokumen", "Riwayat", 5 seluruhnya, 8 langkah 3–4). Aturan isian kontrak: `src/lib/formKontrak.ts:95-116`, `src/pages/CatatAdendum.tsx:88-91`. Aturan versi: `src/lib/versiKontrak.ts`. Kalimat riwayat: `src/components/PenyediaData.tsx` (fungsi `simpanKontrak`, `hapusKontrak`, `tandaiSelesai`, `bukaKembaliKontrak`, `tambahDokumen`, `catatAdendum`).

## Global Constraints

- Keputusan Hisyam (25 Nov 2026): **file disimpan di disk server** (`backend/berkas/`, tidak di-commit) sampai fase 4 menggantinya dengan R2. API dan bentuk jawaban tidak boleh bergantung pada tempat penyimpanan.
- Keputusan Hisyam (25 Nov 2026): fase 3 dibagi dua. Rencana ini HANYA backend. Jangan mengubah apa pun di `src/`.
- Pustaka baru yang diizinkan HANYA `python-multipart==0.0.34`. "Jangan menambah library baru tanpa bertanya dulu." Tidak ada boto3 di rencana ini.
- "JANGAN commit atau push tanpa izin Hisyam." Commit lokal per task sesuai langkah; push tidak termasuk. Jangan commit `.env` atau folder `backend/berkas/`.
- Data contoh selalu fiktif dan memakai kata "Contoh". JANGAN memakai isi PKS asli (nama penyedia, nomor, pasal).
- Jangan pernah menampilkan isi `backend/.env` di chat. Uji hanya ke branch Neon `uji` (pengaman di `tests/conftest.py`).
- Semua alamat diawali `/api`, field camelCase, `id` string, tanggal `YYYY-MM-DD`, waktu ISO 8601 zona Asia/Jakarta (`ZONA`). Satu bentuk galat `{detail, kode, kolom?}`; `detail` dalam Bahasa Indonesia dan boleh langsung ditampilkan.
- Status kontrak (berjalan/segera/lewat/selesai) TIDAK dihitung di backend.
- "Penyedia", bukan "Mitra". `nilai` bilangan bulat > 0, paling banyak 15 digit (`NILAI_MAKS = 999_999_999_999_999`).
- Setiap perubahan data mencatat tepat satu baris riwayat dalam transaksi yang sama, dengan kalimat purwarupa.
- Setiap perubahan kontrak (PATCH, PKS pengganti, selesai, buka kembali, unggah dokumen, adendum) menaikkan `revisi` sebesar 1 dan mengisi `diubah_pada`.
- Kode galat baru (status → kode): 409 `NOMOR_PKS_DIPAKAI`, 409 `DATA_SUDAH_BERUBAH`, 409 `SUDAH_SELESAI`, 409 `BELUM_SELESAI`, 409 `MASIH_DIPROSES`, 413 `BERKAS_TERLALU_BESAR`, 422 `KUNCI_DIPAKAI_ULANG`, 403 `TAUTAN_TIDAK_BERLAKU`. Yang lain memakai kode fase 1.
- Kerja langsung di `main` (CLAUDE.md, 23 Nov 2026). Pengingat: jangan menjalankan panel dan terminal Claude bersamaan di project yang sama.

## Review Focus

1. **Penyimpanan database gagal setelah file sudah ditulis** (nomor PKS bentrok karena dua orang menyimpan bersamaan, koneksi putus). Tidak boleh ada file yatim di `berkas/` dan tidak boleh ada kontrak tanpa PKS. Diuji di Task 2 (`test_gagal_simpan_tidak_meninggalkan_berkas`).
2. **Dua orang mengubah kontrak yang sama.** Yang kedua mendapat 409 `DATA_SUDAH_BERUBAH` dan perubahan pertama tetap utuh, termasuk untuk PKS pengganti dan adendum. Diuji di Task 3 dan Task 5.
3. **Klik ganda atau ulangan saat sinyal putus pada "Simpan kontrak" atau "Simpan adendum".** Dengan `Idempotency-Key` yang sama, hanya satu kontrak atau adendum yang tercipta, termasuk saat dua permintaan tiba bersamaan. Diuji di Task 6.
4. **File berbahaya atau bernama aneh** (HTML/SVG berlabel PDF, nama `../../etc/passwd`, nama dengan karakter kendali). File disimpan di bawah kunci acak dan diunduh sebagai lampiran dengan `nosniff`, sehingga tidak bisa dijalankan di browser. Nama yang tampil sudah dibersihkan. Diuji di Task 4.
5. **Tautan file yang kedaluwarsa, diubah, atau milik dokumen yang sudah dihapus** ditolak dengan pesan yang jelas, bukan 500 atau file orang lain. Diuji di Task 4.

---

## File Structure

- Modify `backend/requirements.txt` (+ `python-multipart==0.0.34`), `backend/.env.contoh`, `.gitignore` (+ `backend/berkas/`).
- Modify `backend/app/config.py`: `folder_berkas`, `maks_ukuran_berkas_mb`, `tautan_menit`.
- Create `backend/app/berkas.py`: simpan, hapus, lokasi file; tanda tangan tautan.
- Create `backend/app/format.py`: `format_rupiah`, `format_tanggal_singkat` (padanan `src/lib/format.ts`).
- Create `backend/app/versi.py`: `ambil_versi`, `simpan_versi_berlaku`.
- Create `backend/app/idempotensi.py`.
- Create `backend/app/unggahan.py`: membaca bagian `data` (JSON) dan file dari form multipart, dengan batas ukuran.
- Create `backend/alembic/versions/0002_dokumen_idempotensi.py`.
- Modify `backend/app/models.py` (+ `Dokumen`, `KunciIdempotensi`, relasi `Kontrak.dokumen`), `backend/app/schemas.py`, `backend/app/tampil.py`, `backend/app/main.py` (router baru, batas ukuran permintaan).
- Create `backend/app/routers/kontrak.py`, `backend/app/routers/dokumen.py`, `backend/app/routers/riwayat.py`.
- Modify `backend/seed.py` (kontrak contoh fiktif), `backend/README.md`, `docs/RANCANGAN-BACKEND.md`.
- Tests: `backend/tests/test_berkas.py`, `test_kontrak_baca_tambah.py`, `test_kontrak_ubah_hapus.py`, `test_dokumen.py`, `test_adendum.py`, `test_idempotensi.py`, `test_riwayat.py`; modify `tests/conftest.py`, `tests/test_seed.py`, `tests/test_tabel.py`.

---

### Task 1: Penyimpanan berkas, tabel baru, dan batas ukuran

**Files:**
- Modify: `backend/requirements.txt`, `backend/.env.contoh`, `.gitignore`, `backend/app/config.py`, `backend/app/models.py`, `backend/app/main.py`, `backend/tests/conftest.py`, `backend/tests/test_tabel.py`
- Create: `backend/app/berkas.py`, `backend/alembic/versions/0002_dokumen_idempotensi.py`
- Test: `backend/tests/test_berkas.py`

**Interfaces:**
- Consumes: `pengaturan`, `ZONA` (`app/config.py`); `Base`, `Kontrak`, `Akun` (`app/models.py`).
- Produces:
  - `Pengaturan.folder_berkas: str = "berkas"` (relatif terhadap folder `backend/` kalau tidak absolut), `maks_ukuran_berkas_mb: int = 25`, `tautan_menit: int = 10`.
  - `berkas.FOLDER: Path` (sudah absolut).
  - `berkas.buat_kunci(kontrak_id: int) -> str`, hasil `f"kontrak/{kontrak_id}/{uuid4().hex}"`.
  - `berkas.simpan_berkas(kunci: str, isi: BinaryIO) -> None` (menyalin aliran ke `FOLDER / kunci`, membuat folder).
  - `berkas.hapus_berkas(kunci: str) -> None` (diam kalau tidak ada; galat lain dicatat ke log, tidak dilempar).
  - `berkas.lokasi_berkas(kunci: str) -> Path | None` (None kalau tidak ada atau kunci keluar dari `FOLDER`).
  - `berkas.tanda_tangan(dokumen_id: int, sampai: int, unduh: bool) -> str` (hex HMAC-SHA256; kunci = HMAC(`jwt_secret`, `b"berkas"`)).
  - `berkas.tanda_sah(dokumen_id: int, sampai: int, unduh: bool, tanda: str, sekarang: int) -> bool` (`hmac.compare_digest` dan `sekarang <= sampai`).
  - Model `Dokumen` (tabel `dokumen`): `id`, `kontrak_id` FK CASCADE, `nama` String(255), `jenis` String(20) CHECK (`'PKS utama','Adendum','BAST','Lainnya'`), `ukuran` BigInteger, `tipe_isi` String(150), `tanggal` Date, `kunci_berkas` String(200) UNIQUE, `versi` JSONB null, `diunggah_oleh` FK akun SET NULL null, `dibuat_pada` timestamptz. Indeks `ix_dokumen_kontrak_id`. `Kontrak.dokumen` relationship diurutkan `(Dokumen.tanggal, Dokumen.id)`, `cascade="all, delete-orphan"`, `passive_deletes=True`.
  - Model `KunciIdempotensi` (tabel `kunci_idempotensi`): PK (`akun_id` FK CASCADE, `kunci` String(100)), `hash_permintaan` String(64), `keadaan` String(10) CHECK (`'berjalan','selesai'`), `status_jawaban` Integer null, `jawaban` JSONB null, `dibuat_pada` timestamptz. Indeks `ix_kunci_idempotensi_dibuat_pada`.
  - Konstanta `JENIS_DOKUMEN = ("PKS utama", "Adendum", "BAST", "Lainnya")` di `models.py`.

- [ ] **Step 1: Pasang pustaka dan siapkan pengaturan**

Run: `cd backend && .venv/bin/pip install python-multipart==0.0.34`
Expected: terpasang. Tambah baris `python-multipart==0.0.34` ke `requirements.txt`. `.env.contoh`: blok berkomentar untuk `FOLDER_BERKAS=berkas`, `MAKS_UKURAN_BERKAS_MB=25`, `TAUTAN_MENIT=10`, dengan catatan bahwa fase 4 menggantinya dengan R2. `.gitignore`: `backend/berkas/`.
`tests/conftest.py`: sebelum `app` diimpor, set `FOLDER_BERKAS` ke folder sementara dari `tempfile.mkdtemp(prefix="berkas-uji-")`. Tambah `dokumen, kunci_idempotensi` ke daftar `TRUNCATE`. Fixture `folder_berkas` mengembalikan `berkas.FOLDER` dan mengosongkannya di awal setiap uji.

- [ ] **Step 2: Tulis uji yang gagal**

`tests/test_berkas.py`:
```python
def test_simpan_lalu_lokasi_lalu_hapus(folder_berkas):
    kunci = berkas.buat_kunci(7)
    assert kunci.startswith("kontrak/7/") and len(kunci.split("/")[-1]) == 32
    berkas.simpan_berkas(kunci, io.BytesIO(b"isi contoh"))
    assert berkas.lokasi_berkas(kunci).read_bytes() == b"isi contoh"
    berkas.hapus_berkas(kunci)
    assert berkas.lokasi_berkas(kunci) is None

def test_hapus_berkas_yang_tidak_ada_diam_saja(folder_berkas): ...  # tidak melempar

def test_lokasi_menolak_kunci_yang_keluar_dari_folder(folder_berkas):
    assert berkas.lokasi_berkas("../../etc/passwd") is None
    assert berkas.lokasi_berkas("/etc/passwd") is None

def test_tanda_tangan_sah_sampai_batas_waktu():
    t = berkas.tanda_tangan(5, 1000, False)
    assert berkas.tanda_sah(5, 1000, False, t, sekarang=1000)
    assert not berkas.tanda_sah(5, 1000, False, t, sekarang=1001)

def test_tanda_tangan_terikat_pada_dokumen_waktu_dan_unduh():
    t = berkas.tanda_tangan(5, 1000, False)
    assert not berkas.tanda_sah(6, 1000, False, t, sekarang=0)
    assert not berkas.tanda_sah(5, 2000, False, t, sekarang=0)
    assert not berkas.tanda_sah(5, 1000, True, t, sekarang=0)
    assert not berkas.tanda_sah(5, 1000, False, "0" * 64, sekarang=0)
```
`tests/test_tabel.py` tambah:
```python
def test_dokumen_jenis_dibatasi(db, ...):  # INSERT jenis 'Foto' -> IntegrityError ck_dokumen_jenis
def test_dokumen_ikut_terhapus_bersama_kontrak(db, ...):  # hapus kontrak -> baris dokumen hilang
def test_kunci_berkas_unik(db, ...):  # dua dokumen kunci sama -> IntegrityError uq_dokumen_kunci_berkas
def test_kunci_idempotensi_unik_per_akun(db, buat_akun):  # (akun, kunci) ganda -> IntegrityError; kunci sama akun lain -> boleh
```
Uji batas ukuran permintaan di `tests/test_berkas.py`:
```python
def test_permintaan_lebih_besar_dari_batas_ditolak_413_sebelum_dibaca(klien, monkeypatch):
    # monkeypatch pengaturan.maks_ukuran_berkas_mb = 1 (middleware membaca pengaturan saat permintaan)
    # POST /api/kontrak tanpa token, isi 2 MB + 1 byte, header Origin http://localhost:5173
    # -> 413 (bukan 401: ditolak sebelum isi dan token diperiksa), kode BERKAS_TERLALU_BESAR,
    #    detail "Ukuran file melebihi 1 MB.", dan header Access-Control-Allow-Origin ada
```

- [ ] **Step 3: Jalankan, pastikan gagal**

Run: `cd backend && .venv/bin/pytest tests/test_berkas.py tests/test_tabel.py -q`
Expected: FAIL (modul `app.berkas` tidak ada, tabel `dokumen` tidak ada).

- [ ] **Step 4: Implementasi**

- `berkas.py` sesuai Interfaces. `lokasi_berkas` memakai `(FOLDER / kunci).resolve()` dan memeriksa `is_relative_to(FOLDER)`.
- Model dan migrasi `0002` (tulis tangan, nama constraint eksplisit: `ck_dokumen_jenis`, `uq_dokumen_kunci_berkas`, `ck_kunci_idempotensi_keadaan`). Downgrade menghapus kedua tabel.
- `main.py`: middleware HTTP yang menolak `Content-Length` > `(maks_ukuran_berkas_mb + 1) * 1024 * 1024` dengan 413 `BERKAS_TERLALU_BESAR` "Ukuran file melebihi {maks} MB." sebelum isi dibaca. Middleware ini harus berada DI DALAM `CORSMiddleware` (didaftarkan sebelum CORS; di Starlette yang terakhir didaftarkan menjadi lapisan terluar), supaya header CORS ikut di jawaban 413. Permintaan tanpa `Content-Length` (chunked) tetap dibatasi oleh `baca_berkas` di Task 2.

- [ ] **Step 5: Jalankan semua uji**

Run: `cd backend && .venv/bin/pytest -q`
Expected: semua PASS (76 lama + yang baru).

- [ ] **Step 6: Commit**

```bash
git add .gitignore backend/requirements.txt backend/.env.contoh backend/app/config.py backend/app/berkas.py backend/app/models.py backend/app/main.py backend/alembic/versions/0002_dokumen_idempotensi.py backend/tests/conftest.py backend/tests/test_berkas.py backend/tests/test_tabel.py
git commit -m "backend: penyimpanan berkas di disk, tabel dokumen dan kunci idempotensi"
```

---

### Task 2: Baca dan tambah kontrak

**Files:**
- Create: `backend/app/format.py`, `backend/app/versi.py`, `backend/app/unggahan.py`, `backend/app/routers/kontrak.py`
- Modify: `backend/app/schemas.py`, `backend/app/tampil.py`, `backend/app/main.py`
- Test: `backend/tests/test_kontrak_baca_tambah.py`

**Interfaces:**
- Consumes: Task 1 (`berkas.*`, `Dokumen`, `JENIS_DOKUMEN`); fase 1 (`akun_masuk`, `catat_riwayat`, `GalatApi`, `SkemaDasar`).
- Produces:
  - `format.format_rupiah(nilai: int) -> str` (`1500000000` → `"Rp 1.500.000.000"`); `format.format_tanggal_singkat(t: date) -> str` (`date(2026,12,13)` → `"13 Des 2026"`, bulan `Jan Feb Mar Apr Mei Jun Jul Agu Sep Okt Nov Des`).
  - `versi.ambil_versi(k: Kontrak) -> dict`, berisi kunci camelCase VersiKontrak: `nama, penyedia, nomorPks, tanggalPks, tanggalMulai, tanggalBerakhir` (teks ISO), `nilai` (int), `ketentuan {pengakhiran, denda, jaminan, keterangan}`, `perpanjangan`.
  - `versi.simpan_versi_berlaku(k: Kontrak) -> None`: dokumen berversi (`PKS utama`/`Adendum`) terakhir menurut `(tanggal, id)` yang `versi`-nya kosong diisi `ambil_versi(k)`.
  - `unggahan.baca_data(teks: str | None, model: type[T]) -> T`: JSON rusak atau kosong → 400 `PERMINTAAN_RUSAK`; tidak lolos validasi → 422 `ISIAN_TIDAK_SAH` dengan `kolom` (pakai `kolom_dari_galat` dari `app/galat.py`, nama kolom camelCase).
  - `unggahan.BerkasMasuk` (dataclass: `nama: str`, `tipe_isi: str`, `ukuran: int`, `sha256: str`, `aliran: BinaryIO`) dan `unggahan.baca_berkas(file: UploadFile | None, kolom: str, wajib_pesan: str) -> BerkasMasuk`: tidak ada → 422 `kolom={kolom: wajib_pesan}`; 0 byte → 422 `kolom={kolom: "File kosong. Pilih file yang benar."}`; lebih dari batas → 413 `BERKAS_TERLALU_BESAR`. Nama dibersihkan: bagian terakhir setelah `/` atau `\`, karakter kendali dibuang, dipotong 255 karakter, kosong menjadi `"berkas"`.
  - Skema: `KetentuanSkema {pengakhiran, denda, jaminan, keterangan}` (masing-masing `str`, default `""`, maks 10000); `DokumenKeluar {id, nama, jenis, ukuran, tanggal, versi?}` (tanpa `url`); `KontrakKeluar {id, nama, penyedia, nomorPks, tanggalPks, tanggalMulai, tanggalBerakhir, nilai, ketentuan, perpanjangan, dokumen: list[DokumenKeluar], ditandaiSelesai, keteranganSelesai, revisi: int}`; `IsianKontrakBaru {nama (1–300), penyedia (1–300), nomorPks (1–100), tanggalPks, tanggalMulai, tanggalBerakhir: date, nilai: int, ketentuan: KetentuanSkema = kosong}`. Teks di-trim sebelum dicek. Tidak menerima `perpanjangan` (kontrak baru selalu `belum`).
  - `tampil.ke_kontrak(k: Kontrak) -> KontrakKeluar`.
  - `kontrak.cek_isian(nama, penyedia, nomor_pks, tanggal_mulai, tanggal_berakhir, nilai) -> dict[str, str]` (kolom → pesan, sama dengan `formKontrak.ts`), dipakai juga oleh Task 3.
  - `kontrak.cek_nomor_unik(db, nomor_pks, kecuali_id: int | None) -> None` (409 `NOMOR_PKS_DIPAKAI`, `kolom={"nomorPks": ...}`).
  - Router `/api/kontrak` dengan `ambil_kontrak_atau_404(db, id: int, kunci: bool = False) -> Kontrak` (`kunci=True` memakai `with_for_update()`; 404 `TIDAK_DITEMUKAN` "Kontrak tidak ditemukan. Mungkin sudah dihapus.").

- [ ] **Step 1: Tulis uji yang gagal di `tests/test_kontrak_baca_tambah.py`**

Pembantu uji: `kirim_kontrak(klien, token, data: dict, file=("PKS Contoh.pdf", b"%PDF-1.4 contoh", "application/pdf"), kunci=None)` mengirim multipart `data=json.dumps(data)` + `filePks`. `ISIAN` = kontrak fiktif dasar (`nama="Jasa Contoh Kebersihan"`, `penyedia="PT Contoh Bersih"`, `nomorPks="001/CONTOH/PKS/2026"`, tanggal 2026-01-10 / 2026-02-01 / 2027-01-31, `nilai=150000000`).

```python
def test_format_rupiah_dan_tanggal_sama_dengan_frontend():
    assert format_rupiah(1500000000) == "Rp 1.500.000.000"
    assert format_tanggal_singkat(date(2026, 8, 5)) == "5 Agu 2026"
    assert format_tanggal_singkat(date(2026, 12, 13)) == "13 Des 2026"

def test_tanpa_token_ditolak(klien): ...  # GET /api/kontrak -> 401 PERLU_MASUK

def test_tambah_kontrak_dengan_pks(klien, token_wahyu, folder_berkas):
    r = kirim_kontrak(...)
    assert r.status_code == 201
    k = r.json()
    assert k["id"].isdigit() and k["perpanjangan"] == "belum" and k["revisi"] == 1
    assert k["ditandaiSelesai"] is False and k["keteranganSelesai"] == ""
    assert k["ketentuan"] == {"pengakhiran": "", "denda": "", "jaminan": "", "keterangan": ""}
    [d] = k["dokumen"]
    assert d["jenis"] == "PKS utama" and d["nama"] == "PKS Contoh.pdf" and d["ukuran"] == 15 and "url" not in d
    assert d["tanggal"] == hari_ini_jakarta().isoformat()
    assert d["versi"]["nomorPks"] == "001/CONTOH/PKS/2026" and d["versi"]["nilai"] == 150000000
    assert len(list(folder_berkas.rglob("*"))) ...  # tepat satu file tersimpan di kontrak/<id>/

def test_tambah_mencatat_riwayat(klien, token_wahyu, db):
    # riwayat: aksi "tambah", rincian 'Menambah kontrak "Jasa Contoh Kebersihan"', kontrak_id = id, oleh_nama "Wahyu Contoh"

def test_daftar_dan_detail(klien, token_wahyu): ...  # GET /api/kontrak berisi kontrak itu; GET /api/kontrak/{id} sama
def test_detail_yang_tidak_ada_404(klien, token_wahyu): ...  # /api/kontrak/999 -> 404 TIDAK_DITEMUKAN; /api/kontrak/abc -> 422

@pytest.mark.parametrize("ubah, kolom, pesan", [
    ({"nama": "  "}, "nama", "Isi nama kontrak sesuai dokumen PKS."),
    ({"penyedia": ""}, "penyedia", "Isi nama penyedia, misalnya nama perusahaan."),
    ({"nomorPks": " "}, "nomorPks", "Isi nomor PKS, misalnya 045/BBT/PKS/2026."),
    ({"tanggalBerakhir": "2026-02-01"}, "tanggalBerakhir", "Tanggal akhir harus setelah tanggal awal kontrak."),
    ({"nilai": 0}, "nilai", "Isi nilai kontrak dalam rupiah, lebih dari 0."),
    ({"nilai": 10**15}, "nilai", "Nilai kontrak paling banyak 15 digit."),
])
def test_isian_tidak_sah_422_dengan_kolom(klien, token_wahyu, ubah, kolom, pesan, folder_berkas):
    # 422 ISIAN_TIDAK_SAH, kolom[kolom] == pesan, tidak ada file tersimpan

def test_tanpa_file_pks_422(klien, token_wahyu): ...  # kolom filePks == "Unggah file PKS sebagai bukti kontrak."
def test_file_kosong_422(klien, token_wahyu): ...     # kolom filePks == "File kosong. Pilih file yang benar."
def test_data_bukan_json_400(klien, token_wahyu): ... # data="{rusak" -> 400 PERMINTAAN_RUSAK
def test_perpanjangan_di_isian_baru_diabaikan_tetap_belum(...): ...

def test_nomor_pks_ganda_409(klien, token_wahyu, folder_berkas):
    # kontrak kedua dengan nomorPks sama (beda spasi/huruf besar tetap dianggap beda? -> SAMA persis setelah trim)
    # -> 409 NOMOR_PKS_DIPAKAI, kolom.nomorPks == 'Nomor PKS ini sudah dipakai kontrak "Jasa Contoh Kebersihan". Periksa lagi nomornya.'
    # dan hanya file kontrak pertama yang ada di folder

def test_gagal_simpan_tidak_meninggalkan_berkas(klien, token_wahyu, folder_berkas, monkeypatch):
    # monkeypatch app.routers.kontrak.catat_riwayat agar melempar RuntimeError
    # -> 500 GALAT_SERVER; tidak ada baris kontrak/dokumen; folder_berkas tidak berisi file apa pun
```
Fixture `token_wahyu` (di `conftest.py`): buat akun lewat `buat_akun()`, masuk lewat `/api/auth/masuk`, kembalikan header `{"Authorization": "Bearer …"}`.

- [ ] **Step 2: Jalankan, pastikan gagal**

Run: `cd backend && .venv/bin/pytest tests/test_kontrak_baca_tambah.py -q`
Expected: FAIL (modul atau rute tidak ada).

- [ ] **Step 3: Implementasi**

`POST /api/kontrak` (multipart `data` + `filePks`), urutannya:
1. `baca_data` → `cek_isian` (422 kalau ada) → `baca_berkas` → `cek_nomor_unik`.
2. Buat `Kontrak`, `flush` (dapat id) → `kunci = buat_kunci(id)` → `simpan_berkas`.
3. Tambah `Dokumen` (`jenis="PKS utama"`, `tanggal` = hari ini Jakarta, `versi=ambil_versi(k)`, `diunggah_oleh=akun.id`) → `catat_riwayat(..., "tambah", f'Menambah kontrak "{nama}"', k.id)` → commit.
4. Galat apa pun setelah file ditulis: rollback, `hapus_berkas(kunci)`, lempar lagi. `IntegrityError` pada `uq_kontrak_nomor_pks` menjadi 409 `NOMOR_PKS_DIPAKAI` (dua orang menyimpan bersamaan).

`GET /api/kontrak` mengurutkan `tanggal_berakhir`, lalu `id`. Dokumen dimuat dengan `selectinload` (bukan satu query per kontrak). Pesan 15 digit: `"Nilai kontrak paling banyak 15 digit."`.

- [ ] **Step 4: Jalankan semua uji**

Run: `cd backend && .venv/bin/pytest -q`
Expected: semua PASS.

- [ ] **Step 5: Commit**

```bash
git add backend/app backend/tests
git commit -m "backend: daftar, detail, dan tambah kontrak dengan file PKS"
```

---

### Task 3: Ubah kontrak, ganti PKS, hapus kontrak

**Files:**
- Modify: `backend/app/routers/kontrak.py`, `backend/app/schemas.py`
- Test: `backend/tests/test_kontrak_ubah_hapus.py`

**Interfaces:**
- Consumes: Task 2 (`cek_isian`, `cek_nomor_unik`, `ambil_kontrak_atau_404`, `ke_kontrak`, `baca_data`, `baca_berkas`, `ambil_versi`, `simpan_versi_berlaku`).
- Produces:
  - `IsianUbahKontrak {revisi: int (wajib), nama?, penyedia?, nomorPks?, tanggalPks?, tanggalMulai?, tanggalBerakhir?, nilai?, ketentuan?: KetentuanSkema, perpanjangan?: Literal['belum','proses','diperpanjang','tidak']}`.
  - `kontrak.cek_revisi(k: Kontrak, revisi: int) -> None`: beda → 409 `DATA_SUDAH_BERUBAH` "Kontrak ini baru saja diubah orang lain. Muat ulang untuk melihat data terbaru."
  - `kontrak.naikkan_revisi(k: Kontrak) -> None`: `revisi += 1`, `diubah_pada = now()`. Dipakai Task 4 dan 5.

- [ ] **Step 1: Tulis uji yang gagal**

```python
def test_patch_mengubah_field_yang_dikirim_saja(...):
    # PATCH {revisi:1, nilai: 200000000, perpanjangan:"proses"} -> 200; nilai & perpanjangan berubah; nama tetap; revisi == 2
    # riwayat aksi "ubah", rincian 'Mengubah kontrak "Jasa Contoh Kebersihan"'
def test_patch_tanpa_perubahan_tidak_menaikkan_revisi_dan_tidak_mencatat(...): ...  # kirim nilai yang sama -> revisi tetap 1, riwayat tetap 1 baris
def test_patch_revisi_lama_409_dan_data_tetap(...):
    # PATCH rev 1 (nama A) sukses -> rev 2; PATCH rev 1 (nama B) -> 409 DATA_SUDAH_BERUBAH; GET nama == A
def test_patch_tanpa_revisi_422(...): ...  # kolom revisi
def test_patch_validasi_memakai_gabungan_data_lama_dan_baru(...):
    # tanggalBerakhir sebelum tanggalMulai yang lama -> 422 kolom tanggalBerakhir
def test_patch_nomor_pks_milik_kontrak_lain_409(...): ...; def test_patch_nomor_pks_sendiri_boleh(...): ...
def test_patch_perpanjangan_tidak_dikenal_422(...): ...

def test_ganti_pks_menyimpan_versi_lama_dan_pks_baru_berversi(..., folder_berkas):
    # Kosongkan versi PKS awal lewat db dulu (meniru data lama tanpa versi), supaya simpan_versi_berlaku teruji.
    # POST /api/kontrak/{id}/pks data={revisi, nilai: 300000000} + filePks "PKS Pengganti Contoh.pdf"
    # -> 200; dokumen = [PKS awal (versi.nilai == 150000000), PKS pengganti (versi.nilai == 300000000)]; kontrak.nilai == 300000000
    # PKS lama tetap ada, file lama tetap ada di folder; revisi naik 1
    # riwayat 'Mengubah kontrak "Jasa Contoh Kebersihan" dan mengganti file PKS dengan PKS Pengganti Contoh.pdf'
def test_ganti_pks_revisi_lama_409_tanpa_berkas_tersimpan(..., folder_berkas): ...

def test_hapus_kontrak(..., folder_berkas, db):
    # DELETE -> 204; GET -> 404; dokumen terhapus; file di folder hilang
    # riwayat aksi "hapus", rincian 'Menghapus kontrak "Jasa Contoh Kebersihan" (001/CONTOH/PKS/2026)', kontrak_id None
    # riwayat "tambah" sebelumnya tetap ada dengan kontrak_id None (SET NULL)
def test_hapus_dua_kali_tetap_204_dan_riwayat_satu(...): ...
def test_hapus_tetap_berhasil_walau_berkas_gagal_dihapus(..., monkeypatch): ...  # berkas.hapus_berkas melempar -> tetap 204
```

- [ ] **Step 2: Jalankan, pastikan gagal**

Run: `cd backend && .venv/bin/pytest tests/test_kontrak_ubah_hapus.py -q`
Expected: FAIL (405/404 pada rute yang belum ada).

- [ ] **Step 3: Implementasi**

- `PATCH /api/kontrak/{id}` (JSON):
  1. Kunci baris `kunci=True`, lalu `cek_revisi`.
  2. Gabungkan field yang dikirim dengan data lama. Jalankan `cek_isian` pada hasil gabungan, lalu `cek_nomor_unik(kecuali_id=id)` kalau `nomorPks` berubah.
  3. Kalau ada yang berbeda: terapkan, `naikkan_revisi`, catat riwayat, commit.
- `POST /api/kontrak/{id}/pks` (multipart `data` = `IsianUbahKontrak` + `filePks`):
  1. Kunci baris, `cek_revisi`, validasi.
  2. `simpan_versi_berlaku(k)` dijalankan sebelum data diganti.
  3. Terapkan data, tulis file baru, tambah Dokumen `PKS utama` dengan `versi=ambil_versi(k)` (data sesudah perubahan), `naikkan_revisi`, catat riwayat, commit. Kalau gagal: rollback dan hapus file baru.
- `DELETE /api/kontrak/{id}`: tidak ada → 204 tanpa riwayat. Kalau ada:
  1. Kumpulkan `kunci_berkas`, catat riwayat (kontrak_id None), hapus kontrak, commit.
  2. Baru setelah itu `hapus_berkas` per kunci. Galat dicatat di log, tidak dilempar.

- [ ] **Step 4: Jalankan semua uji**

Run: `cd backend && .venv/bin/pytest -q`
Expected: semua PASS.

- [ ] **Step 5: Commit**

```bash
git add backend/app backend/tests
git commit -m "backend: ubah kontrak dengan revisi, ganti PKS berversi, hapus kontrak"
```

---

### Task 4: Selesai, buka kembali, unggah dokumen, tautan file

**Files:**
- Modify: `backend/app/routers/kontrak.py`, `backend/app/schemas.py`, `backend/app/main.py`
- Create: `backend/app/routers/dokumen.py`
- Test: `backend/tests/test_dokumen.py` (termasuk selesai dan buka kembali)

**Interfaces:**
- Consumes: Task 1 (`berkas.*`), Task 2 (`baca_berkas`, `ambil_kontrak_atau_404`, `ke_kontrak`, `ambil_versi`, `simpan_versi_berlaku`), Task 3 (`naikkan_revisi`).
- Produces:
  - `IsianSelesai {keterangan: str (trim, 1–2000)}`: kosong → 422 `kolom.keterangan` "Isi keterangan, misalnya pekerjaan sudah selesai dan BAST sudah diterima."
  - `TautanKeluar {url: str, berlakuSampai: str}` (ISO zona Jakarta).
  - Rute `GET /api/berkas/{dokumen_id}` bernama `ambil_berkas` (dipakai `url_for`).
  - `JENIS_TAMPIL_LANGSUNG = {"application/pdf", "image/png", "image/jpeg", "image/gif", "image/webp"}` di `dokumen.py`.

- [ ] **Step 1: Tulis uji yang gagal**

```python
# selesai dan buka kembali
def test_selesai_mengubah_perpanjangan_belum_menjadi_tidak(...):
    # POST /selesai {keterangan:"Pekerjaan contoh selesai"} -> ditandaiSelesai True, keteranganSelesai, perpanjangan "tidak", revisi +1
    # riwayat aksi "selesai": 'Menandai selesai "Jasa Contoh Kebersihan". Keterangan: Pekerjaan contoh selesai. Status adendum menjadi Tidak diperpanjang.'
def test_selesai_saat_diperpanjang_tetap_diperpanjang_tanpa_kalimat_tambahan(...): ...
def test_selesai_dua_kali_409_sudah_selesai(...): ...
def test_selesai_tanpa_keterangan_422(...): ...
def test_buka_kembali(...):
    # setelah selesai (perpanjangan "tidak"): POST /buka-kembali -> ditandaiSelesai False, keteranganSelesai "", perpanjangan "belum"
    # riwayat aksi "ubah": 'Membuka kembali kontrak "Jasa Contoh Kebersihan" yang sudah ditandai selesai'
def test_buka_kembali_yang_belum_selesai_409_belum_selesai(...): ...

# unggah dokumen
def test_unggah_bast_tidak_membuat_versi(...):
    # POST /api/kontrak/{id}/dokumen multipart file "BAST Contoh.pdf", jenis "BAST" -> 201 DokumenKeluar tanpa "versi"; revisi kontrak +1
    # riwayat aksi "unggah": 'Mengunggah BAST Contoh.pdf ke "Jasa Contoh Kebersihan"'
def test_unggah_adendum_lewat_detail_membuat_versi_dengan_data_sekarang(...): ...
def test_unggah_jenis_tidak_dikenal_422(...): ...  # kolom jenis
def test_unggah_ke_kontrak_yang_tidak_ada_404_tanpa_berkas_tersimpan(..., folder_berkas): ...
def test_nama_file_dibersihkan(...):
    # nama "../../etc/pass\x00wd.pdf" -> DokumenKeluar.nama == "pass" + "wd.pdf"; file tersimpan di bawah kontrak/<id>/<hex>
def test_berkas_lebih_dari_batas_413(..., monkeypatch): ...  # pengaturan.maks_ukuran_berkas_mb = 1, file 1 MB + 1 byte

# tautan dan unduh
def test_tautan_lalu_ambil_pdf_tampil_langsung(...):
    # GET /api/dokumen/{id}/tautan -> {url, berlakuSampai}; url absolut ke /api/berkas/{id}?sampai=…&unduh=0&tanda=…
    # GET url TANPA token -> 200, isi sama, Content-Type application/pdf, Content-Disposition mulai "inline",
    # X-Content-Type-Options nosniff
def test_tautan_unduh_selalu_attachment_dengan_nama_asli(...): ...  # ?unduh=true -> attachment; filename*=UTF-8''…
def test_html_berlabel_apa_pun_selalu_attachment_octet_stream(...):
    # unggah "laporan.html" content-type "text/html" -> ambil -> Content-Type application/octet-stream, attachment
def test_tautan_kedaluwarsa_403(..., monkeypatch): ...  # waktu sekarang digeser > tautan_menit -> 403 TAUTAN_TIDAK_BERLAKU
def test_tanda_diubah_403(...): ...
def test_tautan_dokumen_yang_sudah_dihapus_404(...): ...  # tautan dibuat, kontrak dihapus, ambil -> 404
def test_tautan_perlu_masuk(...): ...  # GET /api/dokumen/{id}/tautan tanpa token -> 401
```

- [ ] **Step 2: Jalankan, pastikan gagal**

Run: `cd backend && .venv/bin/pytest tests/test_dokumen.py -q`
Expected: FAIL.

- [ ] **Step 3: Implementasi**

- `POST /api/kontrak/{id}/selesai`: perpanjangan menjadi `diperpanjang` kalau sudah `diperpanjang`, selain itu `tidak`. Kalimat " Status adendum menjadi Tidak diperpanjang." hanya kalau berubah.
- `POST /api/kontrak/{id}/buka-kembali`: `tidak` kembali menjadi `belum`, yang lain tetap.
- `POST /api/kontrak/{id}/dokumen` (multipart `file`, `jenis`):
  1. Kunci kontrak.
  2. Untuk `PKS utama` atau `Adendum`: `simpan_versi_berlaku(k)` dulu, lalu dokumen baru `versi=ambil_versi(k)`. Jenis lain tanpa versi.
  3. Tanggal = hari ini Jakarta, `naikkan_revisi`, riwayat `unggah`.
  4. Kalau gagal: rollback dan hapus file.
- `GET /api/dokumen/{id}/tautan?unduh=` dibuat dengan `sampai = now + tautan_menit`.
- `GET /api/berkas/{dokumen_id}?sampai&unduh&tanda` tanpa login:
  1. Tanda tidak sah atau kedaluwarsa → 403 "Tautan file sudah kedaluwarsa atau tidak sah. Buka lagi dari halaman kontrak."
  2. Dokumen atau file tidak ada → 404.
  3. Kirim `FileResponse` dengan header `X-Content-Type-Options: nosniff`, `Content-Security-Policy: sandbox`, `Cache-Control: private, no-store`.
  4. Jenis isi: `tipe_isi` hanya kalau ada di `JENIS_TAMPIL_LANGSUNG`, selain itu `application/octet-stream`.
  5. Disposition: `inline` hanya untuk jenis itu dan `unduh=0`, selain itu `attachment`. Nama memakai `filename*=UTF-8''` (percent-encoded) ditambah `filename` ASCII cadangan.

- [ ] **Step 4: Jalankan semua uji**

Run: `cd backend && .venv/bin/pytest -q`
Expected: semua PASS.

- [ ] **Step 5: Commit**

```bash
git add backend/app backend/tests
git commit -m "backend: tandai selesai, buka kembali, unggah dokumen, dan tautan file bertanda tangan"
```

---

### Task 5: Catat adendum

**Files:**
- Modify: `backend/app/routers/kontrak.py`, `backend/app/schemas.py`
- Test: `backend/tests/test_adendum.py`

**Interfaces:**
- Consumes: Task 2–4 (`baca_data`, `baca_berkas`, `cek_revisi`, `naikkan_revisi`, `simpan_versi_berlaku`, `ambil_versi`, `format_rupiah`, `format_tanggal_singkat`).
- Produces: `IsianAdendum {revisi: int, tanggalAdendum: date, tanggalBerakhir: date, nilai: int}`; `POST /api/kontrak/{id}/adendum` (multipart `data` + `file`) → `KontrakKeluar`.

- [ ] **Step 1: Tulis uji yang gagal**

```python
def test_adendum_satu_langkah(..., folder_berkas):
    # kontrak berakhir 2027-01-31 nilai 150000000; data {revisi:1, tanggalAdendum:"2026-11-20", tanggalBerakhir:"2027-12-31", nilai:180000000}
    # -> 200: tanggalBerakhir "2027-12-31", nilai 180000000, perpanjangan "diperpanjang", revisi 2
    # dokumen: PKS awal (versi tetap data lama: tanggalBerakhir 2027-01-31) + Adendum (jenis "Adendum", tanggal "2026-11-20",
    #   versi.tanggalBerakhir "2027-12-31", versi.perpanjangan "diperpanjang")
    # riwayat aksi "ubah": 'Mencatat adendum ke-1 "Jasa Contoh Kebersihan": akhir kontrak 31 Jan 2027 menjadi 31 Des 2027, nilai Rp 150.000.000 menjadi Rp 180.000.000'
def test_adendum_nilai_sama_tanpa_kalimat_nilai(...): ...  # rincian berakhir setelah "31 Des 2027"
def test_adendum_kedua_bernomor_ke_2(...): ...  # adendum yang diunggah lewat /dokumen ikut dihitung (jumlah dokumen jenis Adendum + 1)
def test_akhir_baru_tidak_setelah_akhir_sekarang_422(...):
    # tanggalBerakhir "2027-01-31" -> kolom tanggalBerakhir == "Harus setelah akhir kontrak sekarang (31 Jan 2027). Kalau adendum tidak memperpanjang, unggah filenya lewat kartu Dokumen di halaman detail."
def test_adendum_revisi_lama_409_tanpa_berkas_tersimpan(..., folder_berkas): ...
def test_adendum_tanpa_file_422(...): ...  # kolom file == "Unggah file adendum."
def test_adendum_nilai_tidak_sah_422(...): ...  # 0 dan 10**15, pesan sama dengan Task 2
```

- [ ] **Step 2: Jalankan, pastikan gagal**

Run: `cd backend && .venv/bin/pytest tests/test_adendum.py -q`
Expected: FAIL.

- [ ] **Step 3: Implementasi**

Satu transaksi:
1. Kunci baris, `cek_revisi`, validasi.
2. `ke` = jumlah dokumen `Adendum` + 1 (dihitung sebelum menambah).
3. `simpan_versi_berlaku(k)`.
4. Ganti `tanggal_berakhir`, `nilai`, dan `perpanjangan="diperpanjang"`.
5. Tulis file, tambah Dokumen `Adendum` (`tanggal=tanggalAdendum`, `versi=ambil_versi(k)`), `naikkan_revisi`, catat riwayat, commit.
6. Kalau gagal: rollback dan hapus file.

- [ ] **Step 4: Jalankan semua uji**

Run: `cd backend && .venv/bin/pytest -q`
Expected: semua PASS.

- [ ] **Step 5: Commit**

```bash
git add backend/app backend/tests
git commit -m "backend: catat adendum dalam satu transaksi dengan versi"
```

---

### Task 6: Idempotency-Key untuk tambah kontrak, unggah dokumen, dan adendum

**Files:**
- Create: `backend/app/idempotensi.py`
- Modify: `backend/app/routers/kontrak.py`
- Test: `backend/tests/test_idempotensi.py`

**Interfaces:**
- Consumes: `KunciIdempotensi` (Task 1); tiga endpoint POST dari Task 2, 4, 5; `BerkasMasuk.sha256`.
- Produces:
  - `idempotensi.hash_permintaan(metode: str, path: str, data_teks: str, sha256_berkas: str, lain: str = "") -> str` (hex SHA-256).
  - `idempotensi.klaim(db, akun_id: int, kunci: str | None, hash_: str) -> JSONResponse | None`:
    - `kunci` None berarti tidak dijaga dan langsung `None`.
    - Kunci tidak sah (kosong, lebih dari 100, bukan ASCII tampak) → 400 `PERMINTAAN_RUSAK`.
    - Hapus baris yang lebih tua dari 7 hari.
    - `INSERT ... ON CONFLICT DO NOTHING` (keadaan `berjalan`) lalu commit. Kalau baris baru: `None`.
    - Kalau bentrok: hash beda → 422 `KUNCI_DIPAKAI_ULANG`; `berjalan` → 409 `MASIH_DIPROSES` "Permintaan yang sama masih diproses. Tunggu sebentar."; `selesai` → `JSONResponse(status_jawaban, jawaban)`.
  - `idempotensi.selesaikan(db, akun_id, kunci, status: int, isi: dict) -> None`: mengisi baris dalam transaksi kerja, tanpa commit.
  - `idempotensi.lepas(akun_id, kunci) -> None`: menghapus klaim memakai sesi baru, dipanggil saat kerja gagal, supaya boleh diulang.

- [ ] **Step 1: Tulis uji yang gagal**

```python
def test_tanpa_kunci_tetap_jalan_seperti_biasa(...): ...
def test_kunci_sama_isi_sama_mengirim_ulang_jawaban_pertama(...):
    # POST /api/kontrak dua kali dengan header Idempotency-Key "kunci-contoh-1" -> keduanya 201, id sama; hanya 1 kontrak, 1 file, 1 riwayat
def test_kunci_sama_isi_beda_422(...): ...  # nama beda -> 422 KUNCI_DIPAKAI_ULANG
def test_kunci_sama_file_beda_422(...): ...
def test_kunci_milik_akun_lain_tidak_bentrok(...): ...  # akun kedua memakai kunci yang sama -> kontrak baru (nomor PKS beda)
def test_kunci_setelah_galat_boleh_diulang(...):
    # percobaan pertama gagal 409 NOMOR_PKS_DIPAKAI -> klaimnya dilepas (baris kunci hilang)
    # percobaan kedua dengan kunci yang sama dan nomor PKS yang sudah diperbaiki -> 201 (bukan KUNCI_DIPAKAI_ULANG)
def test_dua_permintaan_bersamaan_hanya_satu_kontrak(..., folder_berkas):
    # 2 thread, kunci sama, isi sama, barrier: status masing-masing dalam {201, 409}; minimal satu 201;
    # yang 409 berkode MASIH_DIPROSES; jumlah kontrak == 1; jumlah file == 1
def test_adendum_dengan_kunci_sama_tidak_dobel(...): ...  # 2x POST /adendum kunci sama -> 1 dokumen Adendum, revisi naik sekali
def test_unggah_dokumen_dengan_kunci_sama_tidak_dobel(...): ...
def test_kunci_tidak_sah_400(...): ...  # "x" * 101
def test_kunci_lebih_dari_7_hari_dibersihkan(...): ...  # baris dengan dibuat_pada 8 hari lalu hilang setelah klaim baru
```

- [ ] **Step 2: Jalankan, pastikan gagal**

Run: `cd backend && .venv/bin/pytest tests/test_idempotensi.py -q`
Expected: FAIL.

- [ ] **Step 3: Implementasi**

Di ketiga endpoint: baca header `Idempotency-Key` → baca dan validasi isian serta file → hitung hash → `klaim`. Jawaban kiriman ulang langsung dikembalikan (file yang baru dibaca tidak disimpan). Kalau kerja berhasil, `selesaikan` dijalankan dalam transaksi yang sama sebelum commit. Kalau gagal (galat apa pun), `lepas` lalu galat dilempar lagi. Header boleh tidak ada; perilaku lama tetap.

- [ ] **Step 4: Jalankan semua uji (dua kali, karena ada uji bersamaan)**

Run: `cd backend && .venv/bin/pytest -q && .venv/bin/pytest tests/test_idempotensi.py -q`
Expected: semua PASS dua kali.

- [ ] **Step 5: Commit**

```bash
git add backend/app backend/tests
git commit -m "backend: Idempotency-Key untuk tambah kontrak, unggah dokumen, dan adendum"
```

---

### Task 7: Daftar riwayat

**Files:**
- Create: `backend/app/routers/riwayat.py`
- Modify: `backend/app/schemas.py`, `backend/app/main.py`
- Test: `backend/tests/test_riwayat.py`

**Interfaces:**
- Consumes: `Riwayat`, `akun_masuk`.
- Produces:
  - `CatatanRiwayatKeluar {id: str, waktu: str (ISO Jakarta), oleh: str, aksi, rincian, kontrakId?: str}`.
  - `HalamanRiwayat {data: list[CatatanRiwayatKeluar], berikutnya: str | None}`.
  - `GET /api/riwayat?kontrakId=&sebelum=&batas=20` (`batas` 1–100, bawaan 20).

- [ ] **Step 1: Tulis uji yang gagal**

```python
def test_urut_terbaru_dulu_dengan_kursor(...):
    # 25 baris riwayat kontrak -> halaman 1: 20 baris, id menurun, berikutnya == id baris ke-20
    # ?sebelum=<berikutnya> -> 5 baris, berikutnya None
def test_saring_per_kontrak(...): ...
def test_pengguna_tidak_melihat_riwayat_akun(...): ...  # aksi "akun" tidak ada untuk peran pengguna
def test_admin_melihat_riwayat_akun(...): ...
def test_bentuk_catatan(...):
    # oleh = oleh_nama (tetap terbaca walau akunnya dihapus), waktu berakhiran "+07:00", kontrakId string, tanpa kontrakId kalau null
def test_batas_di_luar_rentang_422(...): ...  # batas=0 dan batas=101
def test_tanpa_token_401(...): ...
```

- [ ] **Step 2: Jalankan, pastikan gagal**

Run: `cd backend && .venv/bin/pytest tests/test_riwayat.py -q`
Expected: FAIL.

- [ ] **Step 3: Implementasi**

Query `ORDER BY id DESC LIMIT batas+1` dengan `id < sebelum` kalau ada. Baris ke-`batas+1` hanya dipakai untuk menentukan `berikutnya`.

- [ ] **Step 4: Jalankan semua uji**

Run: `cd backend && .venv/bin/pytest -q`
Expected: semua PASS.

- [ ] **Step 5: Commit**

```bash
git add backend/app backend/tests
git commit -m "backend: daftar riwayat dengan kursor"
```

---

### Task 8: Kontrak contoh di seed, dokumentasi, dan uji asap

**Files:**
- Modify: `backend/seed.py`, `backend/tests/test_seed.py`, `backend/README.md`, `docs/RANCANGAN-BACKEND.md`

**Interfaces:**
- Consumes: semua task sebelumnya.
- Produces: `seed.isi_kontrak_contoh(db) -> list[str]` (nomor PKS yang ditambahkan). Dipanggil oleh `--contoh` setelah akun.

- [ ] **Step 1: Tulis uji yang gagal di `tests/test_seed.py`**

```python
def test_isi_kontrak_contoh_fiktif_dan_berkas_ada(db, folder_berkas):
    nomor = isi_kontrak_contoh(db)
    assert len(nomor) == len(KONTRAK_CONTOH) >= 9
    for k in db.scalars(select(Kontrak)):
        assert "Contoh" in k.nama or "Contoh" in k.penyedia
        assert any(d.jenis == "PKS utama" for d in k.dokumen)
        for d in k.dokumen:
            assert berkas.lokasi_berkas(d.kunci_berkas) is not None
def test_isi_kontrak_contoh_dua_kali_tidak_ganda(db, folder_berkas): ...  # panggilan kedua -> []
def test_status_contoh_bervariasi(db, folder_berkas):
    # tanggal dihitung dari hari ini: minimal satu sudah lewat, satu dalam 90 hari, satu > 90 hari, satu ditandai selesai
```

- [ ] **Step 2: Jalankan, pastikan gagal**

Run: `cd backend && .venv/bin/pytest tests/test_seed.py -q`
Expected: FAIL (`isi_kontrak_contoh` belum ada).

- [ ] **Step 3: Implementasi**

`KONTRAK_CONTOH` disalin dari `src/data/kontrakContoh.ts`: data fiktif yang sama, tanggal lewat `hari_ini_plus(n)` dengan zona Jakarta, termasuk adendum dan versinya.
- Setiap dokumen diberi file PDF kecil yang sah bertuliskan "Dokumen contoh fiktif", disimpan lewat `berkas.simpan_berkas`. `ukuran` = ukuran file sebenarnya.
- Kontrak yang nomor PKS-nya sudah ada dilewati.
- Tanpa riwayat (data awal).

- [ ] **Step 4: Dokumentasi**

`backend/README.md`: folder `berkas/` (letak, tidak di-commit, perlu dicadangkan di server sampai R2 dipakai), `MAKS_UKURAN_BERKAS_MB`, dan bahwa `--contoh` sekarang juga mengisi kontrak contoh.
`docs/RANCANGAN-BACKEND.md`:
- Bagian 1: `berkas.py` menyimpan ke disk sekarang, R2 di fase 4.
- Bagian 3: kolom `kunci_berkas` (dulu `kunci_r2`) dan PK `kunci_idempotensi` (akun_id, kunci).
- Bagian 4: `Kontrak.revisi`, `adendum` memakai `data` JSON berisi `tanggalAdendum`, rute `GET /api/berkas/{id}`, dan `filePks` wajib di `POST /kontrak`.
- Bagian 8 langkah 3: "backend sudah (rencana 3A), frontend menyusul (3B)".

- [ ] **Step 5: Uji asap ke database pengembangan**

Run (backend):
1. `cd backend && .venv/bin/alembic upgrade head`
2. `.venv/bin/python -c "from app.database import SesiLokal; from seed import isi_kontrak_contoh; s=SesiLokal(); print(isi_kontrak_contoh(s)); s.commit()"`
3. Nyalakan `uvicorn` di port 8000.
4. Dengan `curl`: masuk sebagai Wahyu Contoh, `GET /api/kontrak`, `GET /api/dokumen/{id}/tautan`, lalu buka tautannya tanpa token.

Expected: migrasi 0002 jalan. Jumlah kontrak contoh tercetak. Daftar berisi kontrak contoh. Tautan mengembalikan PDF 200. Matikan uvicorn setelahnya.

- [ ] **Step 6: Periksa akhir dan commit**

Run: `cd backend && .venv/bin/pytest -q`
Expected: semua PASS.

```bash
git add backend/seed.py backend/tests/test_seed.py backend/README.md docs/RANCANGAN-BACKEND.md
git commit -m "backend: kontrak contoh fiktif di seed dan dokumentasi fase 3A"
```
