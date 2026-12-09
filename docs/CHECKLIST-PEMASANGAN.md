# Checklist Pemasangan: Contract Management BBT di Server Kantor

**Server:** 10.254.42.100 (dipakai bersama Sismon) | **Pelaksana:** Hisyam | **Tanggal:** ____________

Ganti `<ALAMAT>` dengan alamat dari tim IT, misalnya `kontrak.banktanah.id` (tanpa `https://`).
Ada dua tempat untuk menjalankan perintah:
- **[Mac]** Terminal biasa di folder `contract-management-bbt`.
- **[Server]** Terminal yang sudah masuk lewat `ssh bbt@10.254.42.100`.

Perintah dengan `sudo` akan meminta kata sandi server. Kata sandi ini hanya kamu yang tahu.

---

## 0. Sudah selesai (4 Des 2026)

- [x] Folder `/srv/kontrak/{app,web,backup,berkas}` sudah dibuat.
- [x] Database `contract_management_bbt` sudah dibuat, terpisah dari database Sismon.
- [x] Isi `.env` server sudah lengkap: kunci baru, `PENGINGAT_OTOMATIS=true`, `EMAIL=log`.
- [x] 10 tabel database sudah dibuat, dengan 1 admin `admincontoh@banktanah.id`.
- [x] Layanan `kontrak` sudah aktif di `127.0.0.1:8001`. Sismon tetap jalan di 8000.

## 1. Sebelum mulai

- [ ] **Alamat website sudah didapat dari IT:** `<ALAMAT>` = ____________________
- [ ] **IT sudah mengarahkan `<ALAMAT>` ke 10.254.42.100**, dengan cara yang sama seperti `sismon.banktanah.id`.
      Pastikan juga perangkat depan meneruskan nama alamatnya (header `Host`). Kalau tidak, permintaan akan nyasar ke Sismon.
- [ ] **[Mac]** Kode sudah bersih dan sama dengan GitHub: `git status` tidak menampilkan perubahan, `git pull` beres.
- [ ] **[Mac]** Semua tes lolos: `cd backend && .venv/bin/pytest -q` lalu `cd .. && npm test`.
- [ ] **[Mac]** `deploy/server.conf` berisi `ALAMAT_APP=https://<ALAMAT>`.
- [ ] **[Mac]** Pastikan kedua aplikasi masih sehat sebelum mengubah apa pun:
      `ssh bbt@10.254.42.100 'systemctl is-active kontrak sismon; curl -s 127.0.0.1:8001/api/cek'`
      Yang diharapkan: `active`, `active`, `{"status":"ok"}`.
- [ ] Buka https://sismon.banktanah.id/masuk di browser. Halaman ini harus terbuka. Ini patokan "Sismon aman".

## 2. Pasang Nginx [Server]

Pilih waktu saat Sismon sedang sepi. Proses reload Nginx tidak memutus koneksi yang sedang berjalan.

```bash
cd /srv/kontrak/app && git pull
sed 's/ALAMAT_DARI_IT/<ALAMAT>/g' deploy/nginx-kontrak.conf | sudo tee /etc/nginx/sites-available/kontrak > /dev/null
grep server_name /etc/nginx/sites-available/kontrak        # harus berisi <ALAMAT>
sudo ln -s /etc/nginx/sites-available/kontrak /etc/nginx/sites-enabled/kontrak
sudo nginx -t
```

- [ ] `nginx -t` menampilkan **"syntax is ok"** dan **"test is successful"**.
      **Kalau gagal, JANGAN reload.** Hapus dulu pengaturannya dengan `sudo rm /etc/nginx/sites-enabled/kontrak`, lalu catat pesan error-nya.
- [ ] Muat ulang Nginx: `sudo systemctl reload nginx`
- [ ] **Langsung cek bahwa Sismon masih terbuka** di https://sismon.banktanah.id/masuk.

## 3. Isi alamat website di `.env` server [Server]

```bash
sed -i 's#^ASAL_FRONTEND=.*#ASAL_FRONTEND=https://<ALAMAT>#' /srv/kontrak/app/backend/.env
grep ASAL_FRONTEND /srv/kontrak/app/backend/.env
sudo systemctl restart kontrak
sleep 10 && curl -s 127.0.0.1:8001/api/cek                  # {"status":"ok"}
```

- [ ] Perintah `grep` menampilkan `ASAL_FRONTEND=https://<ALAMAT>`, dan pengecekan `/api/cek` menjawab `ok`.

## 4. Kirim tampilan website [Mac]

```bash
./deploy.sh
```

- [ ] Keenam langkah selesai dan muncul tulisan **"SELESAI. Buka https://<ALAMAT> …"**.

## 5. Uji di alamat asli (browser, tekan Cmd+Shift+R dulu)

- [ ] Halaman Masuk terbuka dengan gembok HTTPS.
- [ ] Bisa masuk dengan `admincontoh@banktanah.id`. Menu Admin hanya berisi **1 akun**, tanpa akun contoh.
- [ ] Bisa menambah kontrak uji dan mengunggah PDF sekitar **20 MB**. File harus tersimpan, tidak muncul error 413.
- [ ] Unggahan file **26 MB** ditolak dengan pesan "Ukuran file melebihi 25 MB."
- [ ] Pratinjau PKS di halaman Detail bisa dibuka. Tautan di DevTools → Network harus diawali `https://<ALAMAT>`, **bukan** `127.0.0.1`.
- [ ] Buka `https://<ALAMAT>/kontrak` langsung lalu tekan muat ulang. Yang muncul harus halaman Kontrak, **bukan 404**.
- [ ] Di Profil, izinkan notifikasi di perangkat. Tidak ada tombol "Kirim uji": notifikasi uji dikirim dari server
      dengan `kirim_push` (app/kirim_push.py) ke langganan akun admin. Notifikasi harus muncul di laptop.
- [ ] Sismon masih normal.
- [ ] Hapus kontrak uji.

## 6. Latihan update dan rollback (sebelum pegawai lain memakai)

- [ ] **[Mac]** Ubah satu teks kecil, commit, lalu jalankan `./deploy.sh`. Harus muncul "Backend tidak berubah, dilewati", dan teks baru tampil.
- [ ] **[Mac]** Jalankan `./rollback-frontend.sh`. Teks lama harus kembali.
- [ ] **[Mac]** Jalankan `./deploy.sh --paksa-backend`. Harus ada file baru `/srv/kontrak/backup/sebelum-update-*.dump`, lalu muncul "Backend hidup kembali".
- [ ] Kembalikan teks percobaan, lalu deploy sekali lagi.

## 7. Sesudah semua lolos

- [ ] Ganti kata sandi admin (`banktanah123`) di **Profil**.
- [ ] Tambahkan akun pegawai asli lewat menu **Admin**.
- [ ] Hari kerja berikutnya setelah jam 08.30, cek bahwa pengingat jalan dengan perintah ini. **[Server]**
      `sudo journalctl -u kontrak --since today | grep Pengingat`
      Harus muncul satu baris "Pengingat <tanggal>: …".
- [ ] Kabari Bang Reza dan Pak Wahyu bahwa website sudah bisa dipakai, sertakan alamatnya.
- [ ] Email pengingat: minta ke IT satu akun pengirim dan server SMTP. Isi `EMAIL=smtp` dan `SMTP_*` di `.env`
      server, restart, lalu kirim satu email uji. Server kantor hanya tembus ke `webmail.banktanah.id` lewat port 25
      (587 dan 465 tertutup dari server ini; dicek 9 Des 2026).

---

## Kapan harus mundur (rollback)

Tentukan dari sekarang, jangan baru diputuskan saat panik.

| Kalau terjadi | Lakukan |
|---|---|
| `nginx -t` gagal | Jangan reload. `sudo rm /etc/nginx/sites-enabled/kontrak`. Catat pesan error-nya. |
| **Sismon tidak bisa dibuka** setelah reload | **Langsung** `sudo rm /etc/nginx/sites-enabled/kontrak && sudo nginx -t && sudo systemctl reload nginx`, lalu kabari Bang Reza. Sismon nomor satu. |
| `<ALAMAT>` malah menampilkan Sismon | Permintaan nyasar ke Sismon. Cek `server_name` dan tanyakan ke IT apakah header `Host` diteruskan. Sismon sendiri aman. |
| Halaman putih atau rusak setelah `./deploy.sh` | **[Mac]** `./rollback-frontend.sh` |
| Login gagal atau muncul error 500 | **[Server]** `sudo journalctl -u kontrak -n 50`, periksa pesan error-nya. |
| Database rusak setelah update backend | Pulihkan dari `/srv/kontrak/backup/sebelum-update-*.dump` yang terakhir. Pastikan perintah pemulihannya benar sebelum dijalankan, jangan menebak. |

**Yang tidak boleh disentuh:** `/srv/sismon`, layanan `sismon`, port 8000, database `sismon_bank_tanah`, dan `/etc/nginx/sites-available/sismon`.
