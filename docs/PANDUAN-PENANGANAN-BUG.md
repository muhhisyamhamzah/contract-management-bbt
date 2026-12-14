# Panduan Penanganan Bug: Contract Management BBT

Panduan ini untuk tim IT yang melanjutkan pemeliharaan website Contract Management BBT setelah masa magang selesai
(serah terima 14 Des 2026). Setiap masalah ditulis dengan pola **gejala → penyebab → cara menangani**, jadi cari
gejala yang paling mirip dengan laporan pengguna.

Dokumen terkait:
- `README.md`: cara menjalankan website di laptop.
- `backend/README.md`: persiapan backend, migrasi database, akun admin pertama.
- `docs/CHECKLIST-PEMASANGAN.md`: langkah pemasangan di server kantor dan tabel rollback.
- `docs/RANCANGAN-BACKEND.md`: rancangan API, tabel database, dan aturan pengingat.

---

## 1. Gambaran sistem

| Bagian | Nilai |
|---|---|
| Alamat website | https://kontrak.banktanah.id |
| Server | `10.254.42.100` (Ubuntu), dipakai **bersama Sismon**. Masuk dengan `ssh bbt@10.254.42.100` |
| HTTPS | Dipasang di perangkat depan kantor (sertifikat `*.banktanah.id`). Nginx di server hanya port 80 |
| Nginx | `/etc/nginx/sites-available/kontrak` (salinan dari `deploy/nginx-kontrak.conf`) |
| Backend | Layanan systemd `kontrak`, FastAPI di `127.0.0.1:8001`. Sismon memakai 8000 |
| Kode di server | `/srv/kontrak/app` (hasil `git clone` dari GitHub) |
| Tampilan (frontend) | `/srv/kontrak/web`, versi sebelumnya di `/srv/kontrak/web-lama` |
| Pengaturan rahasia | `/srv/kontrak/app/backend/.env` (tidak ada di GitHub) |
| Database | PostgreSQL lokal, database `contract_management_bbt`, pemilik user `bbt` |
| File kontrak (PDF) | Folder sesuai `FOLDER_BERKAS` di `.env` server, biasanya `/srv/kontrak/berkas` |
| Backup database | `/srv/kontrak/backup/sebelum-update-*.dump`, dibuat otomatis setiap update backend (20 terakhir disimpan) |
| Email pengingat | Zimbra `webmail.banktanah.id`, pengirim `no-reply@banktanah.id`, port 25 + STARTTLS |
| Jadwal pengingat | Dijalankan backend sendiri pukul 08.30 WIB, Senin sampai Jumat (tanpa cron) |

**Jangan pernah menyentuh** milik Sismon: `/srv/sismon`, layanan `sismon`, port 8000, database
`sismon_bank_tanah`, dan `/etc/nginx/sites-available/sismon`.

---

## 2. Lima menit pertama setiap ada laporan

Jalankan berurutan di server (`ssh bbt@10.254.42.100`). Biasanya penyebabnya sudah terlihat di langkah 1 sampai 3.

```bash
# 1. Apakah backend dan Nginx hidup?
systemctl is-active kontrak nginx postgresql
# Harus: active, active, active

# 2. Apakah backend menjawab?
curl -s 127.0.0.1:8001/api/cek
# Harus: {"status":"ok"}

# 3. Apa pesan error terakhir?
sudo journalctl -u kontrak -n 80 --no-pager

# 4. Apakah disk penuh?
df -h /srv

# 5. Apakah Sismon masih normal? (patokan bahwa server sehat)
curl -s -o /dev/null -w "%{http_code}\n" -H "Host: sismon.banktanah.id" http://127.0.0.1/
```

Tanyakan juga ke pelapor: **halaman apa, tombol apa yang ditekan, pesan apa yang muncul, jam berapa**, dan minta
tangkapan layar. Jam kejadian dipakai untuk mencari baris log:

```bash
sudo journalctl -u kontrak --since "2026-12-15 09:00" --until "2026-12-15 09:30" --no-pager
```

---

## 3. Perintah yang paling sering dipakai

| Keperluan | Perintah (di server) |
|---|---|
| Restart backend | `sudo systemctl restart kontrak` lalu `sleep 10 && curl -s 127.0.0.1:8001/api/cek` |
| Log backend terbaru | `sudo journalctl -u kontrak -n 100 --no-pager` |
| Log backend langsung (live) | `sudo journalctl -u kontrak -f` (keluar dengan Ctrl+C) |
| Log Nginx | `sudo tail -n 50 /var/log/nginx/error.log` |
| Cek pengaturan Nginx | `sudo nginx -t` (**selalu sebelum** `sudo systemctl reload nginx`) |
| Lihat isi `.env` tanpa sandi | `grep -v -i -E "sandi|secret|privat|key" /srv/kontrak/app/backend/.env` |
| Masuk ke database | `psql contract_management_bbt` (keluar dengan `\q`) |
| Versi kode yang terpasang | `cd /srv/kontrak/app && git log -1 --oneline` |
| Kirim pengingat manual | `cd /srv/kontrak/app/backend && .venv/bin/python kirim_pengingat.py` |

Dari laptop (folder proyek), update dikirim dengan `./deploy.sh`, dan tampilan dikembalikan ke versi sebelumnya dengan
`./rollback-frontend.sh`. Keduanya butuh `deploy/server.conf` (salin dari `deploy/server.conf.contoh`) dan terminal
bash (Mac/Linux, atau Git Bash/WSL di Windows).

---

## 4. Daftar masalah dan cara menangani

### A. Website tidak bisa dibuka sama sekali

**A1. Muncul "502 Bad Gateway"**
- Penyebab: Nginx hidup, tetapi backend `kontrak` mati atau sedang restart.
- Tangani: `systemctl is-active kontrak`. Kalau `failed` atau `activating`, lihat penyebabnya di
  `sudo journalctl -u kontrak -n 80 --no-pager`, perbaiki (biasanya bagian **H**), lalu `sudo systemctl restart kontrak`.

**A2. Halaman tidak terbuka sama sekali (timeout, "This site can't be reached")**
- Penyebab: server mati, jaringan kantor bermasalah, atau perangkat depan/DNS berubah.
- Tangani: cek apakah https://sismon.banktanah.id terbuka. Kalau Sismon juga mati, masalahnya di server atau jaringan,
  bukan di aplikasi ini. Kalau hanya kontrak yang mati, cek `sudo nginx -t` dan
  `ls -l /etc/nginx/sites-enabled/` (harus ada `kontrak`).

**A3. Alamat kontrak malah menampilkan halaman Sismon**
- Penyebab: permintaan tidak cocok dengan `server_name` di Nginx kontrak sehingga jatuh ke Sismon (pemegang
  `default_server`), atau perangkat depan tidak meneruskan header `Host`.
- Tangani: `grep server_name /etc/nginx/sites-available/kontrak` harus berisi `kontrak.banktanah.id`. Kalau benar,
  periksa pengaturan perangkat depan. Sismon sendiri aman.

### B. Halaman putih, rusak, atau tidak muncul setelah update

**B1. Halaman putih setelah `./deploy.sh`**
- Penyebab: build tampilan yang baru bermasalah.
- Tangani: dari laptop jalankan `./rollback-frontend.sh`, lalu minta pengguna menekan Ctrl+Shift+R (Cmd+Shift+R di
  Mac). Perbaiki kodenya di laptop, jalankan `npm run build` dan `npm test`, baru deploy lagi.

**B2. Pesan "Importing a module script failed" atau "Failed to fetch dynamically imported module"**
- Penyebab: tab dibuka sebelum deploy dan masih meminta file versi lama. Website sudah otomatis memuat ulang sekali,
  dan file versi lama disimpan 7 hari oleh `deploy.sh`.
- Tangani: minta pengguna menekan Ctrl+Shift+R. Kalau tetap muncul, cek bahwa folder `/srv/kontrak/web/assets`
  tidak kosong.

**B3. Muat ulang halaman seperti `/kontrak/12` menghasilkan 404**
- Penyebab: aturan `try_files ... /index.html` di Nginx hilang atau berubah.
- Tangani: bandingkan `/etc/nginx/sites-available/kontrak` dengan `deploy/nginx-kontrak.conf` di repo. Pulihkan bagian
  `location /`, jalankan `sudo nginx -t`, lalu `sudo systemctl reload nginx`.

**B4. Perubahan tampilan tidak terlihat padahal deploy sukses**
- Penyebab: cache browser.
- Tangani: Ctrl+Shift+R. `index.html` sudah diatur `no-cache`, jadi biasanya cukup sekali muat ulang paksa.

### C. Masalah masuk (login) dan sesi

**C1. "Akun dengan email ini tidak ditemukan."**
- Penyebab: email salah ketik atau akun belum dibuat.
- Tangani: admin menambahkan akun di menu **Admin**.

**C2. "Akun ini sudah dinonaktifkan. Silakan hubungi admin."**
- Penyebab: akun dinonaktifkan admin (alasannya terlihat di menu Admin).
- Tangani: admin mengaktifkan lagi akun itu di menu **Admin**.

**C3. Akun terkunci setelah salah kata sandi**
- Penyebab: 5 kali salah sandi berturut-turut mengunci akun selama `LAMA_KUNCI_DETIK` (bawaan 300 detik = 5 menit).
  Ini fitur keamanan, bukan bug.
- Tangani: tunggu 5 menit, atau admin **mereset kata sandi** akun itu di menu Admin (kuncinya langsung terbuka).

**C4. Admin lupa kata sandi, atau semua admin terkunci/nonaktif**
- Tangani: buat admin baru langsung dari server, lalu dari akun baru itu reset sandi admin lama:
  ```bash
  cd /srv/kontrak/app/backend
  .venv/bin/python seed.py --admin-email nama.admin@banktanah.id --admin-nama "Nama Admin"
  # kata sandi akan ditanyakan; email yang sudah ada dilewati
  ```
  **Jangan** memakai `--contoh` di server: pilihan itu mengisi akun dan kontrak fiktif.

**C5. Tiba-tiba keluar sendiri, atau muncul "Silakan masuk terlebih dahulu"**
- Penyebab: sesi berlaku `JWT_MENIT` (bawaan 720 menit = 12 jam), kata sandi akun baru diganti, atau `JWT_SECRET`
  di `.env` diganti (semua orang ikut keluar).
- Tangani: cukup masuk lagi. Kalau terjadi pada semua orang sekaligus, cek apakah `.env` baru diubah.

**C6. "Sesi sudah berganti. Muat ulang halaman."**
- Penyebab: akun yang sama masuk ulang atau ganti sandi di tab lain.
- Tangani: muat ulang halaman.

**C7. "Tidak bisa terhubung ke server. Pastikan backend sudah berjalan, lalu coba lagi."**
- Penyebab: tampilan tidak bisa menghubungi `/api`: backend mati (lihat **A1**), jaringan pengguna putus, atau
  `ASAL_FRONTEND` di `.env` tidak sama dengan alamat website (ditolak CORS).
- Tangani: cek `curl -s 127.0.0.1:8001/api/cek`, lalu `grep ASAL_FRONTEND /srv/kontrak/app/backend/.env` harus
  `https://kontrak.banktanah.id`. Kalau diubah, restart backend.

### D. Error saat bekerja dengan kontrak

**D1. "Terjadi galat di server. Coba lagi sebentar lagi." (error 500)**
- Penyebab: error tak terduga di kode atau database.
- Tangani: catat jam kejadian, lalu cari baris `Galat tak terduga di ...` di log:
  ```bash
  sudo journalctl -u kontrak --since "1 hour ago" --no-pager | grep -A 30 "Galat tak terduga"
  ```
  Baris itu menyebut alamat API yang gagal dan jejak error Python (traceback). Baris terakhir traceback biasanya
  menunjukkan penyebabnya. Kalau berupa `OperationalError` atau `connection refused`, cek PostgreSQL (bagian **G1**).

**D2. "Periksa lagi isian yang ditandai." (422)**
- Penyebab: isian form tidak sah (kosong, tanggal salah, terlalu panjang). Kolom yang salah diberi tanda merah.
- Tangani: bukan bug. Kalau isian sudah benar tapi tetap ditolak, cek nama kolom di respons API melalui DevTools
  (F12 → Network) lalu bandingkan dengan `backend/app/schemas.py`.

**D3. Nomor PKS ditolak karena sudah dipakai (409 NOMOR_PKS_DIPAKAI)**
- Penyebab: nomor PKS harus unik. Bukan bug.
- Tangani: cari kontrak dengan nomor itu di halaman Kontrak. Mungkin kontrak sudah pernah dicatat.

**D4. "Permintaan yang sama masih diproses. Tunggu sebentar." (409)**
- Penyebab: tombol simpan ditekan dua kali atau koneksi lambat. Sistem mencegah data ganda.
- Tangani: tunggu beberapa detik lalu muat ulang. Klaim yang tertinggal dilepas otomatis setelah 5 menit.

**D5. "Kunci permintaan ini sudah dipakai untuk isian lain." (422)**
- Penyebab: form diubah lalu dikirim ulang dengan kunci lama.
- Tangani: muat ulang halaman lalu isi lagi.

**D6. "Data atau alamat tidak ditemukan." (404)**
- Penyebab: kontrak atau akun sudah dihapus orang lain, atau tautan lama.
- Tangani: kembali ke daftar kontrak. Cek di tab **Riwayat** atau tabel `riwayat` di database siapa yang menghapus.

### E. Unggah dan pratinjau file PDF

**E1. "Ukuran file melebihi 25 MB."**
- Penyebab: batas `MAKS_UKURAN_BERKAS_MB` (bawaan 25). Bukan bug.
- Tangani: kompres PDF dulu. Kalau batas memang perlu dinaikkan, ubah `MAKS_UKURAN_BERKAS_MB` di `.env` **dan**
  `client_max_body_size` di Nginx (harus lebih besar sekitar 5 MB), lalu restart backend dan reload Nginx.

**E2. Muncul halaman "413 Request Entity Too Large" dari Nginx (bukan pesan Indonesia)**
- Penyebab: `client_max_body_size` di Nginx lebih kecil dari batas backend.
- Tangani: samakan dengan `deploy/nginx-kontrak.conf` (`30M`), `sudo nginx -t`, `sudo systemctl reload nginx`.

**E3. "File belum bisa disimpan ke penyimpanan. Coba lagi sebentar lagi." (503)**
- Penyebab: disk server penuh, atau folder file tidak bisa ditulis user `bbt`.
- Tangani:
  ```bash
  df -h /srv
  grep FOLDER_BERKAS /srv/kontrak/app/backend/.env
  ls -ld /srv/kontrak/berkas          # pemilik harus bbt
  ```
  Kalau disk penuh, lihat bagian **G3**.

**E4. Unggahan besar gagal di tengah jalan (timeout)**
- Penyebab: jaringan pengguna lambat; Nginx menunggu maksimal 120 detik.
- Tangani: coba dari jaringan kantor. Kalau sering terjadi, naikkan `proxy_read_timeout` dan `proxy_send_timeout`
  di Nginx.

**E5. Pratinjau atau unduh PDF gagal, "File tidak ditemukan", atau tautan tidak berlaku**
- Penyebab: tautan file hanya berlaku `TAUTAN_MENIT` (bawaan 10 menit) setelah halaman dibuka; atau file benar-benar
  hilang dari folder.
- Tangani: muat ulang halaman Detail supaya tautan baru dibuat. Kalau masih gagal, cek apakah file ada di folder
  `FOLDER_BERKAS`.

**E6. Tautan file mengarah ke `127.0.0.1` atau `http://` (bukan `https://kontrak.banktanah.id`)**
- Penyebab: header dari Nginx tidak diteruskan, atau baris `ExecStart` di layanan systemd kehilangan
  `--proxy-headers --forwarded-allow-ips 127.0.0.1`.
- Tangani: bandingkan `/etc/systemd/system/kontrak.service` dengan `deploy/kontrak.service` dan Nginx dengan
  `deploy/nginx-kontrak.conf`. Setelah mengubah layanan: `sudo systemctl daemon-reload && sudo systemctl restart kontrak`.

### F. Pengingat email dan notifikasi

**F1. Email pengingat tidak sampai**

Cek berurutan:
1. Apakah pengingat berjalan hari ini (hari kerja, setelah 08.30)?
   ```bash
   sudo journalctl -u kontrak --since today --no-pager | grep -i pengingat
   ```
   Baris normal: `Pengingat 2026-12-15: email 3, push 1, gagal 0, ...`.
   - Tidak ada baris sama sekali: cek `grep PENGINGAT_OTOMATIS /srv/kontrak/app/backend/.env` harus `true`.
   - Angka `gagal` lebih dari 0, atau ada "Email ke ... gagal dikirim (...)": lanjut ke langkah 3.
2. `grep ^EMAIL= /srv/kontrak/app/backend/.env` harus `EMAIL=smtp`. Kalau `log`, email hanya ditulis ke log.
3. Apakah server bisa menghubungi server email?
   ```bash
   nc -vz webmail.banktanah.id 25
   ```
   Port 587 dan 465 **tertutup** dari server ini, jadi `SMTP_PORT` harus `25`. Kalau sandi akun
   `no-reply@banktanah.id` diganti di Zimbra, `SMTP_SANDI` di `.env` juga harus diganti, lalu restart backend.
4. Kalau email ada di log tapi tidak sampai ke kotak masuk, cek folder spam penerima dan antrean di Zimbra.

Catatan: pengingat yang gagal dikirim akan dicoba lagi otomatis pada hari kerja berikutnya. Mengirim manual dengan
`kirim_pengingat.py` aman, karena tahap yang sudah terkirim tidak dikirim dua kali.

**F2. Pengingat tidak dikirim di hari tertentu**
- Penyebab: pengingat hanya Senin sampai Jumat; yang jatuh di akhir pekan terkirim Senin pagi. Hari libur nasional
  **belum** dikecualikan (pengingat tetap dikirim kalau libur jatuh di hari kerja).
- Tangani: bukan bug. Kalau perlu mengecualikan hari libur, ubah fungsi `hari_kerja()` di
  `backend/app/jadwal_pengingat.py`.

**F3. Pengingat tidak terkirim setelah server mati semalaman atau setelah update**
- Penyebab: backend yang hidup lagi setelah 08.30 di hari kerja langsung menyusulkan pengingat hari itu. Kalau tetap
  tidak ada, kemungkinan pengingat gagal (lihat **F1**).
- Tangani: jalankan manual `.venv/bin/python kirim_pengingat.py` dari `/srv/kontrak/app/backend`.

**F4. Kontrak tidak masuk pengingat**
- Penyebab: pengingat dikirim pada tahap 3, 2, dan 1 bulan sebelum tanggal berakhir, hanya tahap terbaru per kontrak.
  Kontrak yang sudah ditandai **selesai** tidak diingatkan.
- Tangani: cek tanggal berakhir dan status kontrak di halaman Detail.

**F5. Notifikasi di perangkat (Web Push) tidak muncul**
- Penyebab: pengguna belum mengizinkan notifikasi di Profil, izin diblokir di browser atau di pengaturan sistem
  operasi (Windows: Focus Assist; Mac: Notifications), atau kunci `VAPID_*` di `.env` kosong.
- Tangani: minta pengguna membuka Profil dan mengizinkan notifikasi lagi. Langganan yang sudah tidak berlaku dihapus
  otomatis. **Jangan mengganti kunci VAPID**: semua langganan lama akan berhenti dan pengguna harus mengizinkan ulang.

### G. Server, database, dan disk

**G1. Database tidak bisa dihubungi (`OperationalError`, `connection refused` di log)**
- Penyebab: PostgreSQL berhenti. Pernah terjadi karena **update otomatis Ubuntu** (unattended-upgrades) memperbarui
  paket PostgreSQL dan menghentikannya sekitar 20 menit.
- Tangani:
  ```bash
  systemctl is-active postgresql
  pgrep -a dpkg            # ada isinya = update otomatis sedang berjalan, tunggu selesai
  sudo systemctl start postgresql   # kalau mati dan tidak ada update yang berjalan
  sudo systemctl restart kontrak
  ```
  Ingat bahwa database Sismon ada di PostgreSQL yang sama, jadi Sismon juga terdampak.

**G2. `./deploy.sh` gagal di langkah backup (`pg_dump` error)**
- Penyebab: sama dengan **G1** (PostgreSQL sedang diperbarui atau mati).
- Tangani: cek `pgrep -a dpkg`, tunggu sampai kosong, lalu jalankan `./deploy.sh` lagi. Update backend akan diulang
  otomatis karena ada penanda `/srv/kontrak/.backend-belum-selesai`.

**G3. Disk server penuh**
- Tangani:
  ```bash
  df -h /srv
  sudo du -sh /srv/kontrak/* /var/log/journal 2>/dev/null
  ```
  Yang aman dikurangi: backup lama di `/srv/kontrak/backup` (sisakan beberapa terbaru) dan log journal
  (`sudo journalctl --vacuum-time=30d`). **Jangan** menghapus isi folder file kontrak (`FOLDER_BERKAS`).

**G4. Backend tidak mau menyala setelah `.env` diubah**

Pesan error di `journalctl` menyebut penyebabnya:

| Pesan di log | Perbaikan di `.env` |
|---|---|
| `JWT_SECRET ... masih bawaan atau kurang dari 32 karakter` | Isi nilai acak: `python3 -c "import secrets; print(secrets.token_hex(32))"` |
| `EMAIL=smtp tetapi kunci ini kosong` | Isi `SMTP_HOST` dan `SMTP_PENGIRIM`, atau ganti `EMAIL=log` |
| `Kunci VAPID harus diisi ketiganya` | Isi ketiga `VAPID_*` atau kosongkan ketiganya |
| `PENYIMPANAN=r2 tetapi kunci ini kosong` | Pakai `PENYIMPANAN=disk` (server kantor memakai disk) |

Setelah diperbaiki: `sudo systemctl restart kontrak`.

**G5. Jam atau tanggal di aplikasi terasa salah**
- Penyebab: aplikasi selalu memakai WIB (`Asia/Jakarta`). Kalau tetap salah, jam server yang keliru.
- Tangani: `timedatectl` di server; pastikan sinkronisasi waktu (NTP) aktif.

### H. Update gagal dan rollback

**H1. `./deploy.sh` berhenti dengan "Masih ada perubahan yang belum di-commit"**
- Tangani: `git status`, commit atau buang perubahannya, lalu ulangi. Server belum diubah.

**H2. `./deploy.sh` berhenti di "Tes frontend gagal" atau "Build gagal"**
- Tangani: perbaiki error yang tampil di laptop. Server belum diubah.

**H3. `./deploy.sh` berhenti di ".env.production harus berisi satu baris: VITE_API_URL="**
- Tangani: isi `.env.production` dengan tepat satu baris `VITE_API_URL=` (kosong).

**H4. Backend tidak hidup lagi setelah update ("Backend TIDAK merespons setelah restart")**
- Tangani: lihat `sudo journalctl -u kontrak -n 40 --no-pager`. Tampilan lama masih dipakai karena frontend belum
  dikirim. Perbaiki kodenya lalu jalankan `./deploy.sh` lagi.

**H5. Database rusak setelah update (migrasi Alembic salah)**

Lakukan dengan tenang dan baca setiap perintah sebelum dijalankan. Data yang masuk setelah backup akan hilang.
```bash
ls -1t /srv/kontrak/backup/ | head -3            # backup terbaru ada di baris pertama
sudo systemctl stop kontrak
pg_restore --clean --if-exists --no-owner -d contract_management_bbt /srv/kontrak/backup/<NAMA-FILE>.dump
# Kode juga harus kembali ke versi sebelum update, karena struktur database ikut mundur:
cd /srv/kontrak/app && git log --oneline -5      # pilih commit sebelum update
git checkout <commit-lama>
sudo systemctl start kontrak && sleep 10 && curl -s 127.0.0.1:8001/api/cek
```
Setelah diperbaiki di laptop dan di-push, kembalikan server ke cabang utama dengan
`cd /srv/kontrak/app && git checkout main`, lalu deploy seperti biasa.

---

## 5. Memperbaiki kode

1. Jalankan website di laptop (lihat `README.md` dan `backend/README.md`). Database pengembangan memakai Neon,
   **bukan** database server kantor.
2. Ulangi bug-nya di laptop, perbaiki, lalu jalankan tes:
   ```bash
   cd backend && .venv/bin/pytest -q
   cd .. && npm test
   ```
3. Commit, lalu `./deploy.sh`. Kalau tampilan bermasalah, `./rollback-frontend.sh`.

Letak kode berdasarkan jenis masalah:

| Masalah di | Lihat |
|---|---|
| Login, sesi, kunci akun | `backend/app/routers/auth.py`, `backend/app/batas_masuk.py`, `src/lib/sesi.ts` |
| Kontrak, adendum, status | `backend/app/routers/kontrak.py`, `src/pages/FormKontrak.tsx`, `src/pages/DetailKontrak.tsx` |
| Unggah dan pratinjau file | `backend/app/routers/dokumen.py`, `backend/app/berkas.py`, `src/components/UnggahFile.tsx` |
| Kelola akun (menu Admin) | `backend/app/routers/akun.py`, `src/pages/Admin.tsx` |
| Pengingat email dan push | `backend/kirim_pengingat.py`, `backend/app/pengingat.py`, `backend/app/kirim_email.py` |
| Pesan error ke pengguna | `backend/app/galat.py`, `src/lib/api.ts` |
| Unduh Excel | `src/lib/excel.ts`, `src/lib/rekapExcel.ts` |

---

## 6. Mencatat bug

Catat setiap bug supaya polanya terlihat dari waktu ke waktu:

```
Tanggal/jam   :
Pelapor       :
Halaman/fitur :
Langkah       : 1. ... 2. ... 3. ...
Pesan yang muncul :
Penyebab (dari log) :
Penanganan    :
Commit perbaikan :
```
