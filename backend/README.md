# Backend Contract Management BBT

FastAPI + SQLAlchemy + Alembic + PostgreSQL (Neon). Rancangan lengkap: `../docs/RANCANGAN-BACKEND.md`.

Daftar alamat API, isi, jawaban, dan kode galat: [`KONTRAK-API.md`](KONTRAK-API.md).

## Menjalankan pertama kali

```bash
cd backend
/opt/anaconda3/bin/python3.12 -m venv .venv          # laptop: 3.12; server kantor: Python 3.10 (sama dengan Sismon)
.venv/bin/pip install -r requirements-dev.txt          # server cukup requirements.txt
cp .env.contoh .env                                    # lalu isi; .env TIDAK PERNAH di-commit
.venv/bin/alembic upgrade head                         # buat/ubah tabel (lewat DATABASE_URL_MIGRASI)
.venv/bin/python seed.py --admin-email admin@kantor.go.id --admin-nama "Nama Admin"
.venv/bin/uvicorn app.main:app --reload --port 8000    # dokumentasi API: http://localhost:8000/docs
```

Tambahkan `--contoh` pada `seed.py` untuk akun contoh fiktif (sandi `contoh123`) dan 9 kontrak contoh fiktif beserta
file PDF contohnya. Hanya untuk database pengembangan. Aman diulang: email dan nomor PKS yang sudah ada dilewati.

## File kontrak (disk atau Cloudflare R2)

Tempat file PKS, adendum, dan BAST dipilih `PENYIMPANAN` di `.env`. Database hanya menyimpan keterangan file.

- `PENYIMPANAN=disk` (bawaan): folder `backend/berkas/` di server (bisa diganti lewat `FOLDER_BERKAS`). Folder ini
  **tidak di-commit** dan **wajib ikut dicadangkan** bersama database.
- `PENYIMPANAN=r2`: Cloudflare R2. Pratinjau dan unduh memakai tautan R2 bertanda tangan, langsung dari R2.

Pindah dari disk ke R2:

1. Di Cloudflare dashboard → R2, buat satu bucket, lalu **Manage API tokens** → token dengan izin
   **Object Read & Write** untuk bucket itu saja.
2. **Matikan backend dulu**, supaya tidak ada file baru yang masuk ke disk selama pindah. Lalu isi di `.env`:
   `PENYIMPANAN=r2`, `R2_ACCOUNT_ID`, `R2_ACCESS_KEY`, `R2_SECRET_KEY`, `R2_BUCKET`. Server menolak menyala kalau
   salah satunya kosong.
3. Jalankan `.venv/bin/python pindah_berkas_ke_r2.py`. Aman diulang; file yang sudah ada di R2 dilewati, file di disk
   tidak dihapus.
4. Nyalakan backend, lalu buka pratinjau dan unduh beberapa dokumen.
5. Jalankan skripnya sekali lagi. Folder `berkas/` baru boleh dihapus kalau hasilnya `Dipindah: 0` dan `hilang: 0`;
   kalau tidak, simpan foldernya sebagai cadangan.

- Batas ukuran satu file: `MAKS_UKURAN_BERKAS_MB` (bawaan 25, [ASUMSI] sampai atasan menetapkan).
- Tautan pratinjau dan unduh berlaku `TAUTAN_MENIT` menit (bawaan 10).
- Nama file asli tidak dipakai sebagai kunci (kunci acak `kontrak/{id}/{uuid}`). Selain PDF dan gambar biasa, file
  selalu diunduh sebagai lampiran supaya tidak dijalankan di browser, di kedua mode.
- R2 tidak bisa dihubungi saat unggah → `503 PENYIMPANAN_GAGAL`; kontrak tidak tersimpan setengah.

## Pengingat harian (email dan Web Push)

`kirim_pengingat.py` mengirim pengingat 3, 2, 1 bulan ke semua akun aktif, tepat sekali per tahap (aturannya di
`docs/RANCANGAN-BACKEND.md` bagian 6). Dijalankan **backend sendiri** pukul 08.30 WIB, Senin sampai Jumat, tanpa cron
(`app/jadwal_pengingat.py`, 4 Des 2026; server kantor dipakai bersama Sismon yang juga tanpa cron):

```
PENGINGAT_OTOMATIS=true   # isi HANYA di .env server; bawaannya mati supaya laptop tim tidak ikut mengirim
JAM_PENGINGAT=08:30       # jam kirim, WIB, hanya hari kerja (bawaan 08:30 = jam masuk kantor)
```

- Pengingat yang jatuh di Sabtu/Minggu terkirim Senin 08.30. Backend yang di-restart setelah jam itu di hari kerja
  langsung menyusulkan pengingat hari itu; yang hidup dini hari atau di akhir pekan menunggu sampai jamnya.
  [ASUMSI] Hari libur nasional belum dikecualikan. Tidak ada kiriman dobel karena tiap tahap diklaim sekali di `pengingat_terkirim`.
- Hasilnya tercatat di log backend (`sudo journalctl -u <nama layanan>` di server), baris "Pengingat <tanggal>: …".

- **Email.** Bawaan `EMAIL=log`: email tidak dikirim dan tidak dicatat terkirim, hanya ditulis ke log (aman untuk
  mencoba). Jadi setelah SMTP aktif, pengingat yang sedang berjalan tetap dikirim lewat email. Setelah tim IT memberi
  akun SMTP, isi `EMAIL=smtp`, `SMTP_HOST`, `SMTP_PORT`, `SMTP_USER`, `SMTP_SANDI`, `SMTP_PENGIRIM` di `.env`.
- Koneksi SMTP selalu memeriksa sertifikat server (TLS). Port 465 memakai SSL, port lain STARTTLS.
- **Web Push.** Buat kunci sekali dengan `.venv/bin/python buat_kunci_vapid.py`, salin sendiri ketiga barisnya ke `.env`
  (jangan dibagikan), lalu nyalakan ulang backend. Pengguna mengizinkan notifikasi di halaman Profil website.
  Mengganti kunci berarti semua browser harus mengizinkan lagi (Profil otomatis kembali ke "Belum aktif"). Di iPhone,
  Web Push hanya jalan kalau website ditambahkan ke Layar Utama dari Safari (`public/manifest.webmanifest`).
- Mencoba sekarang: `.venv/bin/python kirim_pengingat.py`. Menjalankannya dua kali di hari yang sama tidak mengirim dobel.

## Uji

```bash
.venv/bin/pytest
```

Uji memakai `DATABASE_URL_UJI` (branch Neon `uji`) dan **menghapus isi tabelnya** setiap uji. Uji menolak jalan kalau
alamat itu sama dengan `DATABASE_URL`.

## Pindah ke server perusahaan

Kode tidak berubah. Isi `.env` server dengan alamat PostgreSQL dari tim IT, lalu jalankan `alembic upgrade head` dan
`seed.py` (tanpa `--contoh`). Kalau masih `PENYIMPANAN=disk`, pindahkan juga isi folder `berkas/`; kalau `r2`, file sudah di R2.
