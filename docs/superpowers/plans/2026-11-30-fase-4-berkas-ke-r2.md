# Fase 4: Berkas ke Cloudflare R2 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Pindahkan penyimpanan file dokumen (PKS, adendum, BAST) dari folder `backend/berkas/` ke Cloudflare R2, dipilih lewat `.env`, tanpa mengubah bentuk API atau frontend.

**Architecture:** `app/berkas.py` menjadi pintu tunggal dengan dua penyimpanan di belakangnya: `PenyimpananDisk` (perilaku sekarang, tetap bawaan) dan `PenyimpananR2` (boto3, API S3). Pilihan lewat `PENYIMPANAN=disk|r2`. Di mode R2, `GET /api/dokumen/{id}/tautan` mengembalikan tautan R2 bertanda tangan (berlaku `TAUTAN_MENIT`), dengan jenis isi dan `Content-Disposition` yang sama aturannya dengan `/api/berkas` sekarang. Skrip `pindah_berkas_ke_r2.py` menyalin file lama dari disk ke R2.

**Tech Stack:** FastAPI, SQLAlchemy 2, boto3 (baru, diizinkan Hisyam 30 Nov 2026), botocore `Stubber` untuk uji (ikut boto3, bukan library tambahan), pytest.

**Spec:** `docs/RANCANGAN-BACKEND.md` (bagian Dokumen dan berkas; "Urutan file dan database"; bagian 7 Pengaturan; langkah 4). Keputusan Hisyam 30 Nov 2026: pakai boto3; akun R2 belum ada (uji memakai R2 tiruan, disk tetap bawaan); tautan langsung dari R2.

## Global Constraints

- "Jangan menambah library baru tanpa bertanya dulu." Hanya boto3 yang diizinkan; jangan tambah moto atau library uji lain.
- "Jangan commit `.env` atau `node_modules`." Jangan commit `backend/berkas/`. Jangan menampilkan isi `backend/.env`, kunci R2, atau alamat database di chat.
- "Data contoh selalu fiktif dan memakai kata "Contoh"." Nama bucket, akun, dan file di uji memakai kata contoh.
- Bentuk API tidak berubah: `POST /api/kontrak/{id}/dokumen`, `GET /api/dokumen/{id}/tautan` → `{url, berlakuSampai}`. Frontend tidak diubah.
- Kunci file tetap `kontrak/{kontrakId}/{uuid}`; nama asli tidak pernah dipakai di kunci.
- Urutan file dan database tetap: file disimpan dulu, lalu transaksi; transaksi gagal → file dihapus; hapus kontrak → baris dulu, lalu file; file gagal dihapus hanya dicatat di log.
- File selain PDF dan gambar (`JENIS_TAMPIL_LANGSUNG`) selalu `attachment` + `application/octet-stream`, juga di tautan R2.
- `PENYIMPANAN` bawaan `disk`. Semua uji yang ada harus tetap lulus tanpa akun R2.
- Pesan galat untuk pengguna dalam Bahasa Indonesia, menyebut masalah dan langkah berikutnya.
- Kerja langsung di `main`. "JANGAN commit atau push tanpa izin Hisyam." Commit per task hanya kalau Hisyam mengizinkannya saat memilih cara eksekusi; push tidak termasuk rencana ini.

## Review Focus

1. R2 tidak bisa dihubungi atau lambat saat unggah → 503 `PENYIMPANAN_GAGAL` dengan pesan jelas, tidak ada baris `Dokumen`, tidak ada file setengah jadi (uji di Task 3 dan Task 4).
2. Transaksi database gagal setelah file sudah di R2 → objek R2 dihapus lagi (uji di Task 4 dengan penyimpanan tiruan yang mencatat penghapusan).
3. Aliran unggahan sudah terbaca sebagian (posisi bukan 0) → seluruh isi file tetap terkirim ke R2 (uji di Task 3).
4. Nama file berhuruf non-ASCII atau berisi tanda kutip → `Content-Disposition` di tautan R2 sama dengan mode disk (`filename*=UTF-8''…`) (uji di Task 3).
5. Server dinyalakan dengan `PENYIMPANAN=r2` tapi salah satu kunci R2 kosong → server menolak menyala dengan pesan yang menyebut nama kuncinya (uji di Task 1).

---

## File Structure

- Modify `backend/requirements.txt`: tambah `boto3==<versi terpasang>` dengan komentar izin.
- Modify `backend/app/config.py`: `penyimpanan`, `r2_account_id`, `r2_access_key`, `r2_secret_key`, `r2_bucket`, validator.
- Modify `backend/app/berkas.py`: protokol `Penyimpanan`, `PenyimpananDisk`, aturan tampil bersama, pintu `penyimpanan`.
- Create `backend/app/berkas_r2.py`: `PenyimpananR2` (boto3). Dipisah supaya mode disk tidak perlu mengimpor boto3 saat uji lama.
- Modify `backend/app/routers/dokumen.py`: tautan memakai `berkas.tautan_langsung`, header memakai aturan bersama.
- Modify `backend/app/routers/kontrak.py:144`: kirim `tipe_isi` ke `simpan_berkas`.
- Create `backend/pindah_berkas_ke_r2.py`: skrip pindah file lama.
- Create `backend/tests/pembantu_berkas.py`: `PenyimpananMemori` (tiruan untuk uji router).
- Create `backend/tests/test_config_r2.py`, `backend/tests/test_berkas_r2.py`, `backend/tests/test_dokumen_r2.py`, `backend/tests/test_pindah_berkas.py`.
- Modify `backend/.env.contoh`, `docs/RANCANGAN-BACKEND.md`, `README.md` (bagian backend).

---

### Task 1: Pengaturan R2 dan boto3

**Files:**
- Modify: `backend/requirements.txt`, `backend/app/config.py`, `backend/.env.contoh`
- Test: `backend/tests/test_config_r2.py`

**Interfaces:**
- Produces: `Pengaturan.penyimpanan: Literal["disk", "r2"] = "disk"`, `r2_account_id: str = ""`, `r2_access_key: str = ""`, `r2_secret_key: str = ""`, `r2_bucket: str = ""`. `tautan_menit` yang sudah ada dipakai juga untuk R2 (bukan `R2_URL_MENIT`).

- [ ] **Step 1: Pasang boto3 dan catat versinya**

Run: `cd backend && .venv/bin/pip install boto3 && .venv/bin/pip show boto3 | head -2`
Expected: `Name: boto3` dan `Version: X.Y.Z`. Tambahkan ke `requirements.txt` di bawah python-multipart:
```
# Cloudflare R2 lewat API S3 (fase 4). Diizinkan Hisyam 30 Nov 2026.
boto3==X.Y.Z
```

- [ ] **Step 2: Tulis uji yang gagal**

```python
# tests/test_config_r2.py
import pytest
from pydantic import ValidationError
from app.config import Pengaturan

RAHASIA = "r" * 40
LENGKAP = dict(r2_account_id="akun-contoh", r2_access_key="kunci-contoh", r2_secret_key="rahasia-contoh", r2_bucket="bucket-contoh")

def test_bawaan_disk_tanpa_kunci_r2():
    p = Pengaturan(_env_file=None, jwt_secret=RAHASIA)
    assert p.penyimpanan == "disk"

def test_r2_lengkap_diterima():
    p = Pengaturan(_env_file=None, jwt_secret=RAHASIA, penyimpanan="r2", **LENGKAP)
    assert p.r2_bucket == "bucket-contoh"

@pytest.mark.parametrize("kosong", ["r2_account_id", "r2_access_key", "r2_secret_key", "r2_bucket"])
def test_r2_tanpa_salah_satu_kunci_ditolak_dengan_nama_kuncinya(kosong):
    with pytest.raises(ValidationError) as e:
        Pengaturan(_env_file=None, jwt_secret=RAHASIA, penyimpanan="r2", **{**LENGKAP, kosong: ""})
    assert kosong.upper() in str(e.value)

def test_penyimpanan_lain_ditolak():
    with pytest.raises(ValidationError):
        Pengaturan(_env_file=None, jwt_secret=RAHASIA, penyimpanan="s3")
```

- [ ] **Step 3: Jalankan, pastikan gagal**

Run: `cd backend && .venv/bin/pytest tests/test_config_r2.py -q`
Expected: FAIL (`penyimpanan` belum ada).

- [ ] **Step 4: Tambah field dan `model_validator(mode="after")` di `Pengaturan`**

Kalau `penyimpanan == "r2"`, kumpulkan nama field R2 yang kosong (setelah `strip()`) dan lempar `ValueError` berbunyi:
`"PENYIMPANAN=r2 tetapi kunci ini kosong di backend/.env: R2_BUCKET, …. Isi semuanya, atau pakai PENYIMPANAN=disk."`
Perbarui komentar `folder_berkas` (dipakai kalau `PENYIMPANAN=disk`).

- [ ] **Step 5: Jalankan, pastikan lulus; jalankan seluruh uji**

Run: `cd backend && .venv/bin/pytest -q`
Expected: semua lulus (218 lama + 7 baru).

- [ ] **Step 6: Perbarui `.env.contoh`**

Ganti blok "File kontrak" menjadi: `# PENYIMPANAN=disk` (bawaan; `r2` untuk Cloudflare R2), `# FOLDER_BERKAS=berkas` (mode disk), lalu `# R2_ACCOUNT_ID=  R2_ACCESS_KEY=  R2_SECRET_KEY=  R2_BUCKET=` dengan komentar "dari Cloudflare dashboard → R2 → Manage API tokens; izin Object Read & Write untuk bucket ini saja". Tanpa nilai asli.

- [ ] **Step 7: Commit**

```bash
git add backend/requirements.txt backend/app/config.py backend/.env.contoh backend/tests/test_config_r2.py
git commit -m "backend: pengaturan penyimpanan disk atau R2, dan boto3"
```

---

### Task 2: Pintu penyimpanan dan aturan tampil bersama (tanpa ubah perilaku)

**Files:**
- Modify: `backend/app/berkas.py`, `backend/app/routers/dokumen.py`, `backend/app/routers/kontrak.py:144`
- Create: `backend/tests/pembantu_berkas.py`
- Test: `backend/tests/test_berkas.py` (tambah)

**Interfaces:**
- Consumes: `pengaturan.penyimpanan` (Task 1).
- Produces (di `app/berkas.py`):
  - `class Penyimpanan(Protocol)`: `simpan(kunci: str, isi: BinaryIO, tipe_isi: str) -> None`; `hapus(kunci: str) -> None`; `tautan_langsung(kunci: str, nama: str, tipe_isi: str, unduh: bool, detik: int) -> str | None` (None = pakai `/api/berkas`).
  - `class PenyimpananDisk` (isi `simpan`/`hapus` dari kode sekarang; `tautan_langsung` → `None`; `lokasi(kunci) -> Path | None`).
  - `@dataclass(frozen=True) class Tampilan: disposisi: str; media_type: str; sandbox: bool` dan `aturan_tampil(tipe_isi: str, unduh: bool) -> Tampilan` (pindahan logika dari `ambil_berkas`).
  - `disposisi_header(jenis: str, nama: str) -> str` (pindahan `_disposisi`).
  - `JENIS_TAMPIL_LANGSUNG` pindah ke `berkas.py` (router mengimpornya dari sana).
  - Variabel modul `penyimpanan: Penyimpanan`, dibuat sekali oleh `pilih_penyimpanan(p: Pengaturan) -> Penyimpanan` (disk → `PenyimpananDisk(FOLDER)`; r2 → impor `app.berkas_r2` di dalam fungsi, Task 3).
  - Fungsi lama tetap ada dan meneruskan ke `penyimpanan`: `simpan_berkas(kunci, isi, tipe_isi="application/octet-stream")`, `hapus_berkas(kunci)`; `lokasi_berkas(kunci)` → `None` kalau `penyimpanan` bukan `PenyimpananDisk`.
  - `tests/pembantu_berkas.py`: `class PenyimpananMemori` dengan `isi: dict[str, bytes]`, `tipe: dict[str, str]`, `dihapus: list[str]`, `gagal_simpan: Exception | None = None`; `tautan_langsung` → `f"https://r2.contoh/{kunci}?unduh={int(unduh)}&detik={detik}"`.

- [ ] **Step 1: Tulis uji yang gagal**

```python
# tambah di tests/test_berkas.py
def test_aturan_tampil():
    from app.berkas import Tampilan, aturan_tampil
    assert aturan_tampil("application/pdf", False) == Tampilan("inline", "application/pdf", False)
    assert aturan_tampil("image/png", False) == Tampilan("inline", "image/png", True)
    assert aturan_tampil("application/pdf", True) == Tampilan("attachment", "application/pdf", True)
    assert aturan_tampil("text/html", False) == Tampilan("attachment", "application/octet-stream", True)

def test_disposisi_header_nama_non_ascii_dan_kutip():
    from app.berkas import disposisi_header
    h = disposisi_header("attachment", 'BAST "Contoh" Ü.pdf')
    assert h == "attachment; filename=\"BAST _Contoh_ _.pdf\"; filename*=UTF-8''BAST%20%22Contoh%22%20%C3%9C.pdf"

def test_penyimpanan_bawaan_disk_tanpa_tautan_langsung(folder_berkas):
    from app import berkas
    assert isinstance(berkas.penyimpanan, berkas.PenyimpananDisk)
    assert berkas.penyimpanan.tautan_langsung("kontrak/1/a", "x.pdf", "application/pdf", False, 600) is None
```

- [ ] **Step 2: Jalankan, pastikan gagal**

Run: `cd backend && .venv/bin/pytest tests/test_berkas.py -q`
Expected: FAIL dengan ImportError `aturan_tampil`.

- [ ] **Step 3: Pindahkan kode sesuai Interfaces**

`ambil_berkas` memakai `aturan_tampil` dan `disposisi_header`; header `Content-Security-Policy: sandbox` hanya kalau `tampilan.sandbox`. `kontrak.py:144` menjadi `berkas.simpan_berkas(kunci, masuk.aliran, masuk.tipe_isi)`. Docstring modul: disk atau R2 dipilih `PENYIMPANAN`.

- [ ] **Step 4: Jalankan seluruh uji**

Run: `cd backend && .venv/bin/pytest -q`
Expected: semua lulus; uji header di `test_dokumen.py` tidak berubah.

- [ ] **Step 5: Commit**

```bash
git add backend/app/berkas.py backend/app/routers/dokumen.py backend/app/routers/kontrak.py backend/tests/test_berkas.py backend/tests/pembantu_berkas.py
git commit -m "backend: pintu penyimpanan berkas dan aturan tampil bersama"
```

---

### Task 3: PenyimpananR2

**Files:**
- Create: `backend/app/berkas_r2.py`
- Test: `backend/tests/test_berkas_r2.py`

**Interfaces:**
- Consumes: `Penyimpanan`, `aturan_tampil`, `disposisi_header` (Task 2); field R2 di `Pengaturan` (Task 1).
- Produces: `class PenyimpananR2(klien, bucket: str)` memenuhi `Penyimpanan`; `buat_klien_r2(p: Pengaturan)` → klien boto3 S3 dengan `endpoint_url=f"https://{account_id}.r2.cloudflarestorage.com"`, `region_name="auto"`, `Config(signature_version="s3v4", connect_timeout=5, read_timeout=30, retries={"max_attempts": 3, "mode": "standard"}, request_checksum_calculation="when_required", response_checksum_validation="when_required")`. `pilih_penyimpanan` di `berkas.py` memakai keduanya untuk `PENYIMPANAN=r2`.
- Perilaku:
  - `simpan`: `isi.seek(0)` lalu `put_object(Bucket, Key, Body=isi, ContentType=tipe_isi)`. `ClientError`/`BotoCoreError` → log, lalu `GalatApi(503, "PENYIMPANAN_GAGAL", "File belum bisa disimpan ke penyimpanan. Coba lagi sebentar lagi.")`.
  - `hapus`: `delete_object`; galat apa pun hanya `log.exception("Berkas %s gagal dihapus dari R2; perlu dibersihkan manual.", kunci)`.
  - `tautan_langsung`: `generate_presigned_url("get_object", Params={Bucket, Key, ResponseContentType: tampilan.media_type, ResponseContentDisposition: disposisi_header(tampilan.disposisi, nama)}, ExpiresIn=detik)` dengan `tampilan = aturan_tampil(tipe_isi, unduh)`.
  - Tambahan untuk skrip Task 5: `ada(kunci) -> bool` lewat `head_object` (404/NoSuchKey → False; galat lain dilempar).

- [ ] **Step 1: Tulis uji yang gagal (botocore Stubber, tanpa jaringan)**

```python
# tests/test_berkas_r2.py
import io
from urllib.parse import parse_qs, urlparse
import pytest
from botocore.stub import ANY, Stubber
from app.berkas_r2 import PenyimpananR2, buat_klien_r2
from app.config import Pengaturan
from app.galat import GalatApi

def _p():
    return Pengaturan(_env_file=None, jwt_secret="r" * 40, penyimpanan="r2", r2_account_id="akun-contoh",
                      r2_access_key="kunci-contoh", r2_secret_key="rahasia-contoh", r2_bucket="bucket-contoh")

@pytest.fixture
def r2():
    klien = buat_klien_r2(_p())
    with Stubber(klien) as stub:
        yield PenyimpananR2(klien, "bucket-contoh"), stub

def test_simpan_mengirim_seluruh_isi_dari_awal_dengan_jenis(r2):
    s, stub = r2
    aliran = io.BytesIO(b"%PDF-1.4 contoh"); aliran.read(4)
    stub.add_response("put_object", {}, {"Bucket": "bucket-contoh", "Key": "kontrak/1/a", "Body": ANY, "ContentType": "application/pdf"})
    s.simpan("kontrak/1/a", aliran, "application/pdf")
    stub.assert_no_pending_responses()
    assert aliran.tell() == len(b"%PDF-1.4 contoh")  # terkirim dari awal sampai habis

def test_simpan_gagal_jadi_503_penyimpanan_gagal(r2):
    s, stub = r2
    stub.add_client_error("put_object", service_error_code="InternalError", http_status_code=500)
    with pytest.raises(GalatApi) as e:
        s.simpan("kontrak/1/a", io.BytesIO(b"x"), "application/pdf")
    assert (e.value.status, e.value.kode) == (503, "PENYIMPANAN_GAGAL")

def test_hapus_gagal_hanya_dicatat(r2, caplog):
    s, stub = r2
    stub.add_client_error("delete_object", service_error_code="InternalError", http_status_code=500)
    s.hapus("kontrak/1/a")
    assert "kontrak/1/a" in caplog.text

def test_ada(r2):
    s, stub = r2
    stub.add_response("head_object", {}, {"Bucket": "bucket-contoh", "Key": "kontrak/1/a"})
    stub.add_client_error("head_object", service_error_code="404", http_status_code=404)
    assert s.ada("kontrak/1/a") is True
    assert s.ada("kontrak/1/b") is False

def test_tautan_pdf_inline_berlaku_sesuai_detik():
    klien = buat_klien_r2(_p())
    u = urlparse(PenyimpananR2(klien, "bucket-contoh").tautan_langsung("kontrak/1/a", "PKS Contoh.pdf", "application/pdf", False, 600))
    q = parse_qs(u.query)
    assert u.hostname == "akun-contoh.r2.cloudflarestorage.com" and u.path == "/bucket-contoh/kontrak/1/a"
    assert q["X-Amz-Expires"] == ["600"]
    assert q["response-content-type"] == ["application/pdf"]
    assert q["response-content-disposition"][0].startswith("inline")

def test_tautan_html_dipaksa_unduh_octet_stream_dengan_nama_non_ascii():
    klien = buat_klien_r2(_p())
    q = parse_qs(urlparse(PenyimpananR2(klien, "bucket-contoh").tautan_langsung(
        "kontrak/1/a", 'Laporan "Contoh" Ü.html', "text/html", False, 600)).query)
    assert q["response-content-type"] == ["application/octet-stream"]
    assert q["response-content-disposition"] == ["attachment; filename=\"Laporan _Contoh_ _.html\"; filename*=UTF-8''Laporan%20%22Contoh%22%20%C3%9C.html"]
```
Catatan: kalau addressing bawaan boto3 menghasilkan `bucket-contoh.akun-contoh.r2…` (virtual host), set `s3={"addressing_style": "path"}` di `Config` supaya uji host/path di atas berlaku. Itu keputusan, bukan pilihan bebas: R2 mendukung keduanya, path-style dipilih supaya satu sertifikat host akun cukup.

- [ ] **Step 2: Jalankan, pastikan gagal**

Run: `cd backend && .venv/bin/pytest tests/test_berkas_r2.py -q`
Expected: FAIL dengan ModuleNotFoundError `app.berkas_r2`.

- [ ] **Step 3: Tulis `app/berkas_r2.py` sesuai Interfaces, sambungkan di `pilih_penyimpanan`**

- [ ] **Step 4: Jalankan uji ini lalu seluruh uji**

Run: `cd backend && .venv/bin/pytest tests/test_berkas_r2.py -q && .venv/bin/pytest -q`
Expected: semua lulus.

- [ ] **Step 5: Commit**

```bash
git add backend/app/berkas_r2.py backend/app/berkas.py backend/tests/test_berkas_r2.py
git commit -m "backend: penyimpanan berkas Cloudflare R2"
```

---

### Task 4: Router memakai tautan R2

**Files:**
- Modify: `backend/app/routers/dokumen.py`
- Test: `backend/tests/test_dokumen_r2.py`

**Interfaces:**
- Consumes: `berkas.penyimpanan`, `Penyimpanan.tautan_langsung` (Task 2), `PenyimpananMemori` (Task 2).
- Produces: `GET /api/dokumen/{id}/tautan` → kalau `berkas.penyimpanan.tautan_langsung(d.kunci_berkas, d.nama, d.tipe_isi, unduh, pengaturan.tautan_menit * 60)` bukan `None`, `url` = nilai itu; selain itu tautan `/api/berkas` seperti sekarang. `berlakuSampai` sama di kedua mode. `GET /api/berkas/{id}` di mode non-disk → 404 `TIDAK_DITEMUKAN` (lewat `lokasi_berkas` → `None`).

- [ ] **Step 1: Tulis uji yang gagal**

```python
# tests/test_dokumen_r2.py
import pytest
from app import berkas
from tests.pembantu_berkas import PenyimpananMemori
from tests.pembantu_kontrak import buat_kontrak  # pola yang sama dengan test_dokumen.py

@pytest.fixture
def memori(monkeypatch):
    m = PenyimpananMemori()
    monkeypatch.setattr(berkas, "penyimpanan", m)
    return m

def test_unggah_menyimpan_ke_penyimpanan_dengan_jenis_isi(klien, token_wahyu, memori):
    k = buat_kontrak(klien, token_wahyu)
    kunci = next(iter(memori.isi))
    assert memori.isi[kunci] == b"%PDF-1.4 contoh" and memori.tipe[kunci] == "application/pdf"

def test_tautan_memakai_tautan_langsung_r2(klien, token_wahyu, memori):
    k = buat_kontrak(klien, token_wahyu)
    r = klien.get(f"/api/dokumen/{k['dokumen'][0]['id']}/tautan?unduh=true", headers={"Authorization": f"Bearer {token_wahyu}"})
    assert r.status_code == 200
    assert r.json()["url"].startswith("https://r2.contoh/kontrak/") and "unduh=1&detik=600" in r.json()["url"]

def test_penyimpanan_gagal_503_tanpa_kontrak_tersimpan(klien, token_wahyu, memori, db):
    from app.galat import GalatApi
    memori.gagal_simpan = GalatApi(503, "PENYIMPANAN_GAGAL", "File belum bisa disimpan ke penyimpanan. Coba lagi sebentar lagi.")
    r = buat_kontrak(klien, token_wahyu, harap=503)   # tambah parameter `harap` di pembantu kalau belum ada
    assert r["kode"] == "PENYIMPANAN_GAGAL"
    # tidak ada baris kontrak/dokumen baru: hitung dengan query yang sama seperti test_kontrak_baca_tambah

def test_transaksi_gagal_setelah_simpan_menghapus_objek(klien, token_wahyu, memori, monkeypatch):
    # Paksa nomor PKS ganda (409) setelah file tersimpan; pakai buat_kontrak dua kali dengan nomor sama.
    buat_kontrak(klien, token_wahyu, nomor="PKS/CONTOH/001")
    buat_kontrak(klien, token_wahyu, nomor="PKS/CONTOH/001", harap=409)
    assert len(memori.dihapus) == 1 and memori.dihapus[0] not in memori.isi

def test_ambil_berkas_lewat_backend_404_di_mode_r2(klien, token_wahyu, memori):
    k = buat_kontrak(klien, token_wahyu)
    from app.routers.dokumen import sekarang_detik
    d = k["dokumen"][0]["id"]; sampai = sekarang_detik() + 60
    r = klien.get(f"/api/berkas/{d}", params={"sampai": sampai, "unduh": 0, "tanda": berkas.tanda_tangan(int(d), sampai, False)})
    assert r.status_code == 404
```
Sesuaikan nama parameter `buat_kontrak` dengan `tests/pembantu_kontrak.py`; kalau `harap`/`nomor` belum ada, tambahkan di pembantu (bukan di uji).

- [ ] **Step 2: Jalankan, pastikan gagal**

Run: `cd backend && .venv/bin/pytest tests/test_dokumen_r2.py -q`
Expected: `test_tautan_memakai_tautan_langsung_r2` dan `test_ambil_berkas_lewat_backend_404_di_mode_r2` FAIL; yang lain boleh sudah lulus dari Task 2 (catat di ledger).

- [ ] **Step 3: Ubah `tautan()` sesuai Interfaces**

`db.get(Dokumen, id)` disimpan ke variabel karena butuh `kunci_berkas`, `nama`, `tipe_isi`.

- [ ] **Step 4: Jalankan seluruh uji**

Run: `cd backend && .venv/bin/pytest -q`
Expected: semua lulus.

- [ ] **Step 5: Commit**

```bash
git add backend/app/routers/dokumen.py backend/tests/test_dokumen_r2.py backend/tests/pembantu_kontrak.py
git commit -m "backend: tautan dokumen langsung dari R2"
```

---

### Task 5: Skrip pindah berkas lama dan dokumen

**Files:**
- Create: `backend/pindah_berkas_ke_r2.py`
- Modify: `docs/RANCANGAN-BACKEND.md`, `README.md`
- Test: `backend/tests/test_pindah_berkas.py`

**Interfaces:**
- Consumes: `PenyimpananDisk.lokasi`, `PenyimpananR2.ada/simpan` (atau `PenyimpananMemori` dengan `ada` di uji).
- Produces: `@dataclass class Laporan: dipindah: int; sudah_ada: int; hilang: list[str]` dan `pindahkan(db: Session, sumber: PenyimpananDisk, tujuan) -> Laporan`. Untuk tiap `Dokumen` (urut id): sudah ada di tujuan → `sudah_ada`; file disk tidak ada → `hilang` (kunci); selain itu `tujuan.simpan(kunci, file, d.tipe_isi)` → `dipindah`. File disk tidak dihapus. CLI: `python pindah_berkas_ke_r2.py` menolak jalan kecuali `PENYIMPANAN=r2`, lalu mencetak `Dipindah: N, sudah ada: N, hilang: N` plus daftar kunci yang hilang. Aman diulang.

- [ ] **Step 1: Tulis uji yang gagal**

```python
# tests/test_pindah_berkas.py
from app import berkas
from pindah_berkas_ke_r2 import pindahkan
from tests.pembantu_berkas import PenyimpananMemori
from tests.pembantu_kontrak import buat_kontrak

def _tiga_kontrak(klien, token):
    return [buat_kontrak(klien, token, nomor=f"PKS/CONTOH/PINDAH/{i}") for i in range(3)]

def _kunci(db):
    from app.models import Dokumen
    return [d.kunci_berkas for d in db.query(Dokumen).order_by(Dokumen.id)]

def test_pindahkan_menyalin_melewati_yang_ada_dan_melaporkan_yang_hilang(klien, token_wahyu, db, folder_berkas):
    _tiga_kontrak(klien, token_wahyu)
    k0, k1, k2 = _kunci(db)
    disk = berkas.PenyimpananDisk(folder_berkas)
    disk.lokasi(k1).unlink()                         # file hilang dari disk
    memori = PenyimpananMemori(); memori.isi[k2] = b"lama"; memori.tipe[k2] = "application/pdf"  # sudah ada
    lap = pindahkan(db, disk, memori)
    assert (lap.dipindah, lap.sudah_ada, lap.hilang) == (1, 1, [k1])
    assert memori.isi[k0] == b"%PDF-1.4 contoh" and memori.tipe[k0] == "application/pdf"
    assert disk.lokasi(k0) is not None              # file disk tidak dihapus

def test_pindahkan_dua_kali_tidak_menyalin_ulang(klien, token_wahyu, db, folder_berkas):
    _tiga_kontrak(klien, token_wahyu)
    disk, memori = berkas.PenyimpananDisk(folder_berkas), PenyimpananMemori()
    pindahkan(db, disk, memori)
    lap = pindahkan(db, disk, memori)
    assert (lap.dipindah, lap.sudah_ada) == (0, 3)
```
Tambahkan `ada(kunci)` ke `PenyimpananMemori`.

- [ ] **Step 2: Jalankan, pastikan gagal**

Run: `cd backend && .venv/bin/pytest tests/test_pindah_berkas.py -q`
Expected: FAIL dengan ModuleNotFoundError.

- [ ] **Step 3: Tulis skrip sesuai Interfaces**

- [ ] **Step 4: Jalankan seluruh uji backend dan frontend**

Run: `cd backend && .venv/bin/pytest -q` lalu `cd .. && npm test --silent && npm run build`
Expected: backend semua lulus; frontend 64 lulus; build OK (frontend tidak berubah).

- [ ] **Step 5: Perbarui dokumen**

- `RANCANGAN-BACKEND.md`: struktur `berkas.py` + `berkas_r2.py`; bagian 7 ganti `R2_URL_MENIT` dengan `TAUTAN_MENIT` dan tambah `PENYIMPANAN`; kode galat `PENYIMPANAN_GAGAL` (503); di mode R2 `/api/berkas` menjawab 404; langkah 4 "Sudah (30 Nov 2026, rencana fase 4)", sisa: isi `.env` R2 asli dan jalankan skrip pindah.
- `README.md` (bagian backend): cara pindah ke R2 dalam 4 baris: buat bucket dan token R2, isi `.env`, `PENYIMPANAN=r2`, jalankan `python pindah_berkas_ke_r2.py`.

- [ ] **Step 6: Cek manual di browser (mode disk)**

Nyalakan backend (bawaan disk) dan Vite; buka Detail kontrak contoh; pratinjau PDF tampil dan Unduh memberi nama asli. Ini memastikan Task 2 tidak mengubah perilaku. Mode R2 asli belum bisa dicek sampai bucket ada.

- [ ] **Step 7: Commit**

```bash
git add backend/pindah_berkas_ke_r2.py backend/tests/test_pindah_berkas.py backend/tests/pembantu_berkas.py docs/RANCANGAN-BACKEND.md README.md
git commit -m "fase 4: skrip pindah berkas ke R2 dan catatan rancangan"
```
