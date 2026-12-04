# Pemasangan di Server Kantor (bersama Sismon) Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Contract Management BBT berjalan di server kantor yang sama dengan Sismon, bisa diperbarui dari Mac Hisyam
dengan satu perintah (`./deploy.sh`) dan dikembalikan dengan satu perintah (`./rollback-frontend.sh`).

**Architecture:** Meniru Sismon persis, hanya nama, port, dan database yang berbeda. Kode di-clone ke
`/srv/kontrak/app`, backend jalan sebagai layanan systemd `kontrak` di `127.0.0.1:8001`, frontend hasil build
disalin ke `/srv/kontrak/web`, dan Nginx (sudah ada untuk Sismon) melayani alamat dari tim IT: `/api/` diteruskan
ke backend, sisanya `dist/` dengan fallback `index.html`. Berkas pemasangan (systemd, Nginx, skrip server) disimpan
di repo folder `deploy/` dan diuji konsistensinya dengan pytest.

**Tech Stack:** bash (Mac dan Ubuntu), systemd, Nginx 1.18, PostgreSQL di server, FastAPI + uvicorn, Vite build.

**Spec:** `CLAUDE.md` bagian "Keputusan Hisyam (4 Des 2026)" dan "Masih ditanyakan"; acuan Sismon:
`~/Sistem Monitoring BBT/sismon_bank_tanah/deploy.ps1`, `deploy/update-server.sh`, `rollback-frontend.ps1`,
`backend/PANDUAN.md` bagian "Sebelum dipakai di server kantor".

## Global Constraints

- Server (dicek 4 Des 2026): `bbt@10.254.42.100`, Ubuntu 22.04.5, Python 3.10.12 (tanpa 3.12), PostgreSQL 14 di `127.0.0.1:5432`, Nginx 1.18 hanya port 80, tanpa Node (build di Mac). `/srv` milik root (buat `/srv/kontrak` dengan sudo). `sudo` butuh kata sandi: perintah sudo dijalankan Hisyam sendiri.
- HTTPS dan sertifikat `*.banktanah.id` dipasang di perangkat depan kantor, BUKAN di server ini. Nginx di server hanya `listen 80`; Sismon memegang `default_server`. Alamat baru perlu diarahkan tim IT di DNS DAN di perangkat depan itu.
- Jangan mengubah apa pun milik Sismon: folder `/srv/sismon`, layanan `sismon`, port `8000`, database `sismon_bank_tanah`, file Nginx Sismon.
- Nama tetap: folder `/srv/kontrak`, layanan systemd `kontrak`, port `8001` (hanya `127.0.0.1`), database dan user PostgreSQL `contract_management_bbt` / `kontrak`.
- Alamat website diberikan tim IT; di repo ditulis sebagai penanda `ALAMAT_DARI_IT` sampai jawabannya ada.
- Database kantor: SATU admin (`seed.py --admin-email … --admin-nama …`, TANPA `--contoh`). Tidak boleh ada akun contoh atau sandi `contoh123`.
- `.env` server: `PENGINGAT_OTOMATIS=true`, `JAM_PENGINGAT=08:30`, `EMAIL=log`, `PENYIMPANAN=disk`, `FOLDER_BERKAS=/srv/kontrak/berkas`, `MAKS_UKURAN_BERKAS_MB=25`, `ASAL_FRONTEND=https://<alamat dari IT>`, `JWT_SECRET` acak baru (`python -c "import secrets; print(secrets.token_hex(32))"`), kunci VAPID BARU dari `buat_kunci_vapid.py` (jangan memakai kunci laptop).
- `client_max_body_size` Nginx = `30M` (25 MB file + isian form).
- Rahasia (`.env` server, sandi admin, sandi database) TIDAK masuk repo dan tidak dikirim lewat chat grup.
- Frontend dibangun dengan `.env.production` (`VITE_API_URL=` kosong), sudah ada sejak commit `c5536a9`.
- Skrip untuk Mac memakai bash yang ada di macOS (bash 3.2): tanpa `mapfile`, tanpa `${var,,}`.

## Review Focus

- Upload PKS 20 MB lewat alamat asli: Nginx menolak dengan 413 kalau `client_max_body_size` lupa → dicek di Task 4 langkah verifikasi.
- Tautan pratinjau PKS di belakang Nginx harus menuju alamat website, bukan `127.0.0.1` → dicek di Task 4.
- `deploy.sh` dijalankan dengan perubahan belum di-commit atau build gagal: server TIDAK boleh berubah → diuji di Task 2 langkah 4.
- Restart backend gagal setelah migrasi: frontend lama tetap terpasang dan ada backup database sebelum update → diuji di Task 1 (urutan di `update-server.sh`) dan Task 5.
- Alamat dibuka langsung di halaman dalam (misalnya `/kontrak/12` lalu muat ulang): harus tampil, bukan 404 Nginx → `try_files` diuji di Task 1 dan dicek di Task 4.

---

## Menunggu jawaban (Bang Reza, lalu Arifky kalau diarahkan)

| Hal | Dari | Dipakai di |
|---|---|---|
| Izin memasang di server Sismon (database terpisah) | Bang Reza | semua task server |
| Alamat website (subdomain) | tim IT | Task 3 (`ALAMAT_DARI_IT`), `.env` server |
| Akses SSH (user, dan apakah `sudo` boleh untuk `systemctl`/Nginx/postgres) | Bang Reza / Arifky | Task 3–5 |
| Repo GitHub `muhhisyamhamzah/contract-management-bbt` publik atau privat? Kalau privat: deploy key baca-saja untuk server | Hisyam cek sendiri | Task 3 langkah 2 |
| Alamat baru diarahkan ke server ini di perangkat depan (HTTPS) | tim IT | Task 3 langkah 6 |
| Python di server 3.10: pin `python-multipart==0.0.32` ATAU Python 3.12 lewat uv di user `bbt` | Hisyam | Task 3 langkah 4 |

Task 1 dan 2 bisa dikerjakan SEKARANG (tanpa server). Task 3–5 menunggu tabel di atas.

---

### Task 1: Berkas pemasangan di repo (systemd, Nginx, skrip server) + uji konsistensi

**Files:**
- Create: `deploy/kontrak.service`
- Create: `deploy/nginx-kontrak.conf`
- Create: `deploy/update-server.sh`
- Test: `backend/tests/test_berkas_pemasangan.py`

**Interfaces:**
- Produces: `deploy/update-server.sh` dipanggil di server dari `/srv/kontrak/app` (dipakai Task 2). Keluar 0 kalau
  `curl -fs http://127.0.0.1:8001/api/cek` berhasil dalam 15 detik setelah restart, keluar 1 kalau tidak.
- Produces: `deploy/nginx-kontrak.conf` dengan penanda `ALAMAT_DARI_IT`, `SERTIFIKAT_CRT`, `SERTIFIKAT_KEY` (diganti di Task 3).

- [ ] **Step 1: Tulis uji yang gagal** — `backend/tests/test_berkas_pemasangan.py` membaca ketiga file dari `../deploy/` (relatif ke folder backend) dan menegaskan:

```python
def test_layanan_di_port_8001_hanya_lokal():       # ExecStart memuat "--host 127.0.0.1 --port 8001", User bukan root,
                                                    # WorkingDirectory=/srv/kontrak/app/backend, Restart=always
def test_layanan_tidak_memakai_port_sismon():       # "8000" tidak muncul di kontrak.service dan nginx-kontrak.conf
def test_nginx_meneruskan_api_ke_8001():            # "location /api/" + "proxy_pass http://127.0.0.1:8001"
                                                    # + proxy_set_header Host $host dan X-Forwarded-Proto $scheme
def test_nginx_halaman_dalam_tidak_404():           # root /srv/kontrak/web + "try_files $uri $uri/ /index.html"
def test_nginx_batas_unggah_cukup():                # client_max_body_size dalam MB >= Pengaturan().maks_ukuran_berkas_mb + 5
def test_nginx_http_dialihkan_ke_https():           # blok listen 80 berisi "return 301 https://$host$request_uri"
def test_update_server_backup_sebelum_migrasi():    # di update-server.sh: urutan baris pg_dump contract_management_bbt <
                                                    # pip install < alembic upgrade head < systemctl restart kontrak
def test_update_server_menyimpan_20_backup():       # SIMPAN_BACKUP=20, BACKUP=/srv/kontrak/backup
```

- [ ] **Step 2: Jalankan, pastikan gagal**

Run: `cd backend && .venv/bin/pytest tests/test_berkas_pemasangan.py -q`
Expected: FAIL, `FileNotFoundError` untuk `deploy/kontrak.service`.

- [ ] **Step 3: Buat ketiga file**
  - `kontrak.service`: `[Unit] After=network.target postgresql.service`; `[Service] User=<user SSH dari IT>` (penanda `USER_SERVER`), `EnvironmentFile` tidak dipakai (pengaturan dibaca dari `backend/.env`), `ExecStart=/srv/kontrak/app/backend/.venv/bin/uvicorn app.main:app --host 127.0.0.1 --port 8001 --proxy-headers --forwarded-allow-ips 127.0.0.1`, satu worker (pengingat harian berjalan di dalam proses; klaim `pengingat_terkirim` tetap aman bila kelak ditambah).
  - `nginx-kontrak.conf`: dua blok `server` (80 → 301 ke https; 443 ssl dengan `ssl_certificate SERTIFIKAT_CRT; ssl_certificate_key SERTIFIKAT_KEY;`), `server_name ALAMAT_DARI_IT;`, `client_max_body_size 30M;`, `location /api/` ke `127.0.0.1:8001` dengan `proxy_read_timeout 120s` (unggah 25 MB), `location /` dengan `try_files`. Isi header keamanan disalin dari file Nginx Sismon saat Task 3, bukan dikarang.
  - `update-server.sh`: salinan pola `sismon/deploy/update-server.sh` dengan nama di Global Constraints; komentar kepala menjelaskan bahwa ia dipanggil `deploy.sh` lewat SSH.

- [ ] **Step 4: Jalankan uji dan cek sintaks**

Run: `cd backend && .venv/bin/pytest tests/test_berkas_pemasangan.py -q && bash -n ../deploy/update-server.sh`
Expected: 8 passed, `bash -n` tanpa keluaran.

- [ ] **Step 5: Commit**

```bash
git add deploy/ backend/tests/test_berkas_pemasangan.py
git commit -m "pemasangan: berkas systemd, Nginx, dan skrip server meniru Sismon (port 8001)"
```

---

### Task 2: `deploy.sh` dan `rollback-frontend.sh` untuk Mac

**Files:**
- Create: `deploy.sh`, `rollback-frontend.sh` (root repo, `chmod +x`)
- Modify: `backend/tests/test_berkas_pemasangan.py` (tambah uji skrip)

**Interfaces:**
- Consumes: `deploy/update-server.sh` (Task 1).
- Produces: `./deploy.sh [--paksa-backend]` dan `./rollback-frontend.sh`; keduanya membaca `SERVER` dari
  `deploy/server.conf` (TIDAK di-commit, contoh di `deploy/server.conf.contoh`: `SERVER=user@alamat` dan
  `ALAMAT_APP=https://…`).

Urutan `deploy.sh` sama dengan `deploy.ps1` Sismon (6 langkah): (1) tolak kalau `git status --porcelain` tidak
kosong atau `.env.production` tidak berisi `VITE_API_URL=` kosong; (2) `git pull --ff-only`; (3) `git push`;
(4) `npm ci && npm test && npm run build` (Sismon tidak menjalankan tes; di sini wajib); (5) SSH: `cd /srv/kontrak/app &&
LAMA=$(git rev-parse HEAD) && git pull --ff-only && (paksa atau backend/ berubah) && bash deploy/update-server.sh`;
(6) `scp -r dist` ke `/tmp/kontrak-web-baru`, lalu tukar `web` → `web-lama`, `web-baru` → `web`. Setiap langkah
gagal → pesan Bahasa Indonesia yang menyebut bahwa server belum/sudah berubah, keluar 1.

- [ ] **Step 1: Tulis uji yang gagal** (di file uji Task 1):

```python
def test_skrip_mac_sintaks_bash_benar():          # subprocess "bash -n deploy.sh" dan "bash -n rollback-frontend.sh" → returncode 0
def test_deploy_menolak_perubahan_belum_commit(tmp_path):
    # salin deploy.sh ke repo git sementara berisi satu file belum di-commit dan deploy/server.conf palsu
    # (SERVER=tidak.ada); jalankan "bash deploy.sh" → returncode 1, keluaran memuat "belum di-commit",
    # dan TIDAK memuat "ssh" (tidak menyentuh server)
def test_server_conf_tidak_di_commit():           # "deploy/server.conf" cocok dengan .gitignore (git check-ignore)
```

- [ ] **Step 2: Jalankan, pastikan gagal**

Run: `cd backend && .venv/bin/pytest tests/test_berkas_pemasangan.py -q -k "skrip or deploy or server_conf"`
Expected: 3 FAIL (file belum ada).

- [ ] **Step 3: Buat `deploy.sh`, `rollback-frontend.sh`, `deploy/server.conf.contoh`, tambah `deploy/server.conf` ke `.gitignore`**

- [ ] **Step 4: Jalankan uji**

Run: `cd backend && .venv/bin/pytest tests/test_berkas_pemasangan.py -q`
Expected: 11 passed.

- [ ] **Step 5: Commit**

```bash
git add deploy.sh rollback-frontend.sh deploy/server.conf.contoh .gitignore backend/tests/test_berkas_pemasangan.py
git commit -m "pemasangan: deploy.sh dan rollback-frontend.sh untuk Mac, meniru deploy.ps1 Sismon"
```

---

### Task 3: Pemasangan pertama di server (setelah izin dan akses dari Bang Reza)

**Files:**
- Create: `docs/PANDUAN-SERVER.md` (catatan perintah yang BENAR-BENAR dijalankan, tanpa rahasia)
- Modify: `deploy/nginx-kontrak.conf` (isi `ALAMAT_DARI_IT`, `SERTIFIKAT_*`, header dari Sismon), `deploy/kontrak.service` (`USER_SERVER`), `CLAUDE.md` (alamat resmi)

**Interfaces:**
- Consumes: semua file Task 1–2.
- Produces: `https://<alamat dari IT>/api/cek` menjawab `{"status":"ok"}`.

- [ ] **Step 1: Cek server tanpa mengubah apa pun** — `ssh` lalu `python3 --version` (backend butuh 3.12, sama dengan Sismon; kalau beda, catat dan pakai versi yang dipakai Sismon: `/srv/sismon/app/backend/.venv/bin/python --version`), `df -h /srv`, `ss -ltn | grep 8001` (harus kosong), `cat /etc/nginx/sites-enabled/*sismon*` (salin letak sertifikat dan header).
- [ ] **Step 2: Folder dan kode** — `sudo mkdir -p /srv/kontrak/{app,web,backup,berkas}` dimiliki user SSH; `git clone` repo ke `/srv/kontrak/app` (deploy key kalau repo privat).
- [ ] **Step 3: Database** — sebagai `postgres`: buat user `kontrak` (sandi acak, simpan di pengelola sandi Hisyam) dan database `contract_management_bbt` milik `kontrak`. Cek: `psql -U kontrak -h 127.0.0.1 contract_management_bbt -c "select 1"`.
- [ ] **Step 4: Backend** — `python3.12 -m venv .venv`, `pip install -r requirements.txt`, tulis `backend/.env` dari `.env.contoh` dengan nilai di Global Constraints (`DATABASE_URL` dan `DATABASE_URL_MIGRASI` sama, ke `127.0.0.1`), `python buat_kunci_vapid.py` → salin ke `.env`, `alembic upgrade head`, lalu `python seed.py --admin-email <email kantor Hisyam> --admin-nama "<nama>"` (TANPA `--contoh`). Cek: `psql … -c "select count(*) from akun"` = 1.
- [ ] **Step 5: Layanan** — salin `deploy/kontrak.service` ke `/etc/systemd/system/`, `daemon-reload`, `enable --now kontrak`. Cek: `curl -fs http://127.0.0.1:8001/api/cek` → `{"status":"ok"}`; `curl -fs http://127.0.0.1:8000/api/cek` (Sismon) tetap ok.
- [ ] **Step 6a: Lindungi Sismon dari "default server"** (tinjauan akhir 4 Des) — `sudo nginx -T | grep -n 'listen\|server_name'`. Kalau blok 80 dan 443 Sismon TIDAK punya `default_server`, file kontrak (urutan abjad lebih dulu) akan menerima kunjungan lewat IP atau nama yang tidak cocok. Minta tim IT/Arifky menambah `default_server` di Sismon, atau beri nama file `zz-kontrak`. Samakan juga `listen 443 ssl` dengan Sismon (misalnya `http2`).
- [ ] **Step 6: Nginx** — isi penanda, salin ke `/etc/nginx/sites-available/kontrak`, symlink ke `sites-enabled`, `sudo nginx -t` HARUS "syntax is ok" sebelum `sudo systemctl reload nginx`. Cek: `https://sismon.banktanah.id/masuk` tetap terbuka.
- [ ] **Step 7: Frontend pertama** — dari Mac: isi `deploy/server.conf`, jalankan `./deploy.sh`. Expected: "SELESAI".
- [ ] **Step 8: Commit** penanda yang sudah diisi + `docs/PANDUAN-SERVER.md` + alamat resmi di `CLAUDE.md`.

---

### Task 4: Verifikasi di alamat asli

**Files:** tidak ada perubahan kode (temuan → task perbaikan baru).

- [ ] **Step 1:** Masuk dengan admin dari Task 3. Cek akun contoh tidak ada: menu Admin hanya 1 akun.
- [ ] **Step 2:** Tambah kontrak uji dengan PKS PDF ±20 MB. Expected: tersimpan (bukan 413). Lalu file 26 MB → pesan "Ukuran file melebihi 25 MB."
- [ ] **Step 3:** Buka Detail, pratinjau PKS. Expected: tautan di DevTools Network diawali alamat website, bukan `127.0.0.1`.
- [ ] **Step 4:** Buka `https://<alamat>/kontrak` langsung lalu muat ulang. Expected: halaman Kontrak, bukan 404.
- [ ] **Step 5:** Profil → izinkan notifikasi → "Kirim uji". Expected: notifikasi muncul di laptop.
- [ ] **Step 6:** Di server: `sudo journalctl -u kontrak --since today | grep Pengingat`. Expected: satu baris "Pengingat <tanggal>: …" di hari kerja setelah 08.30.
- [ ] **Step 7:** Hapus kontrak uji. Tambah akun pengguna asli lewat menu Admin.

---

### Task 5: Update kedua dan rollback (latihan sebelum dipakai pengguna)

- [ ] **Step 1:** Ubah satu teks kecil di frontend, commit, `./deploy.sh`. Expected: "Backend tidak berubah, dilewati." dan teks baru tampil setelah Ctrl+Shift+R.
- [ ] **Step 2:** `./rollback-frontend.sh`. Expected: teks lama kembali.
- [ ] **Step 3:** `./deploy.sh --paksa-backend`. Expected: file baru di `/srv/kontrak/backup/sebelum-update-*.dump`, "Backend hidup kembali."
- [ ] **Step 4:** Catat hasil latihan di `docs/PANDUAN-SERVER.md` bagian "Kalau ada masalah", commit.
