# Kontrak API Contract Management BBT

Acuan API untuk tim IT yang merawat backend. Alasan desain ada di `docs/RANCANGAN-BACKEND.md`; dokumen ini hanya
menjawab "alamat apa, kirim apa, dapat apa". Daftar yang selalu cocok dengan kode: buka `http://<server>:8000/docs`
(Swagger, dibuat otomatis oleh FastAPI).

Berlaku per 1 Des 2026 (fase 6 selesai). Kalau kode berubah, ubah juga tabel di sini dalam commit yang sama.

## Mulai cepat

```bash
# 1. Masuk, ambil token
curl -s -X POST http://localhost:8000/api/auth/masuk \
  -H 'Content-Type: application/json' \
  -d '{"email":"wahyu.contoh@banktanah.id","sandi":"contoh123"}'
# → {"token":"eyJ...","akun":{...}}

# 2. Pakai token di setiap permintaan lain
curl -s http://localhost:8000/api/kontrak -H 'Authorization: Bearer eyJ...'
```

Akun `wahyu.contoh@banktanah.id` / `contoh123` hanya ada di database pengembangan (`seed.py --contoh`).

## Aturan umum

- Semua alamat diawali `/api`. Field memakai **camelCase** Bahasa Indonesia, sama dengan `src/types/kontrak.ts`.
- Kecuali `POST /api/auth/masuk`, `GET /api/cek`, dan `GET /api/berkas/{id}`, setiap permintaan membawa
  `Authorization: Bearer <token>`. Token berlaku `JWT_MENIT` (bawaan 720 menit). Ganti sandi, reset sandi, atau
  akun dinonaktifkan langsung membatalkan token lama.
- `id` selalu **string**. Tanggal `"YYYY-MM-DD"`. Waktu kejadian ISO 8601 berzona WIB, misalnya `2026-12-01T09:30:00+07:00`.
- `nilai` berupa angka bulat rupiah, maksimal 15 digit.
- Jawaban JSON dikompresi gzip kalau browser memintanya.
- Status kontrak (berjalan, segera, lewat, selesai) **tidak** dikirim backend; website menghitungnya dari tanggal.

### Bentuk galat (sama untuk semua alamat)

```json
{ "detail": "Nomor PKS 001/CONTOH/PKS/2026 sudah dipakai kontrak lain.", "kode": "NOMOR_PKS_DIPAKAI" }
```

`detail` boleh langsung ditampilkan ke pengguna. Galat isian (422) menambah `kolom`:
`{"kolom": {"tanggalBerakhir": "Harus setelah awal kontrak."}}`.

| Status | `kode` | Kapan |
|---|---|---|
| 400 | `PERMINTAAN_RUSAK` | badan permintaan tidak bisa dibaca |
| 401 | `PERLU_MASUK` | tanpa token, token habis, atau sandi sudah diganti |
| 401 | `AKUN_TIDAK_DITEMUKAN`, `AKUN_NONAKTIF` | masuk dengan email yang tidak terdaftar atau akun nonaktif |
| 401 | `SANDI_SALAH` (+ `sisaPercobaan`) | masuk dengan sandi salah |
| 423 | `TERKUNCI` (+ `sisaDetik`) | 5 kali salah sandi; dikunci `LAMA_KUNCI_DETIK` |
| 403 | `KHUSUS_ADMIN` | pengguna biasa memanggil alamat khusus admin |
| 403 | `TAUTAN_TIDAK_BERLAKU` | tautan file kedaluwarsa atau tanda tangannya salah |
| 404 | `TIDAK_DITEMUKAN` | kontrak, dokumen, atau akun tidak ada |
| 409 | `DATA_SUDAH_BERUBAH` | `revisi` yang dikirim sudah lama (orang lain baru saja mengubah) |
| 409 | `NOMOR_PKS_DIPAKAI` | nomor PKS ganda |
| 409 | `SUDAH_SELESAI`, `BELUM_SELESAI` | tandai selesai dua kali, atau buka kembali kontrak yang belum selesai |
| 409 | `MASIH_DIPROSES` | `Idempotency-Key` yang sama sedang dikerjakan; ulangi sebentar lagi |
| 409 | `EMAIL_SUDAH_ADA`, `AKUN_SENDIRI`, `SUDAH_AKTIF`, `SUDAH_NONAKTIF`, `AKUN_MASIH_AKTIF`, `ADMIN_TERAKHIR` | kelola akun (lihat bagian Akun) |
| 413 | `BERKAS_TERLALU_BESAR` | file melebihi `MAKS_UKURAN_BERKAS_MB` |
| 422 | `ISIAN_TIDAK_SAH` (+ `kolom`) | isian salah |
| 422 | `KUNCI_DIPAKAI_ULANG` | `Idempotency-Key` yang sama dengan isi berbeda |
| 503 | `PENYIMPANAN_GAGAL` | R2 tidak bisa dihubungi saat unggah; kontrak tidak tersimpan |
| 500 | `GALAT_SERVER` | galat tak terduga; rincian hanya di log server |

### Perubahan bersamaan dan kiriman ganda

- Setiap kontrak membawa `revisi`. `PATCH`, `/pks`, dan `/adendum` wajib mengirim `revisi` terakhir yang dibaca.
  Kalau sudah berubah → 409 `DATA_SUDAH_BERUBAH`; muat ulang kontrak lalu ulangi.
- `POST /api/kontrak`, `/dokumen`, dan `/adendum` menerima header `Idempotency-Key` (dibuat sekali per pengiriman
  form). Kunci yang sama → jawaban pertama dikirim ulang, tanpa data ganda. Kunci disimpan 7 hari.

## Daftar alamat

Hak: **semua** = tanpa token, **login** = semua akun aktif, **admin** = peran admin.

### Masuk dan akun sendiri

| Metode | Alamat | Hak | Isi | Jawaban |
|---|---|---|---|---|
| POST | `/api/auth/masuk` | semua | `{email, sandi}` | `{token, akun: Akun}` |
| GET | `/api/auth/saya` | login | | `Akun` |
| PATCH | `/api/auth/saya` | login | `{nama?, jabatan?}` | `Akun` |
| POST | `/api/auth/ganti-sandi` | login | `{sandiLama, sandiBaru}` (8 karakter–72 byte) | `{token}` (token lama tidak berlaku) |

### Kontrak

| Metode | Alamat | Hak | Isi | Jawaban |
|---|---|---|---|---|
| GET | `/api/kontrak` | login | | `Kontrak[]` (semua, tanpa halaman) |
| GET | `/api/kontrak/{id}` | login | | `Kontrak` |
| POST | `/api/kontrak` | login | multipart: `data` (JSON `IsianKontrak`) + `filePks` (wajib) | 201 `Kontrak` |
| PATCH | `/api/kontrak/{id}` | login | `{revisi, ...field yang berubah}` | `Kontrak` |
| POST | `/api/kontrak/{id}/pks` | login | multipart: `data` (JSON `{revisi, ...field yang berubah}`, sama dengan `PATCH`) + `filePks` | `Kontrak` (PKS lama tetap disimpan) |
| POST | `/api/kontrak/{id}/adendum` | login | multipart: `data` (JSON `{revisi, tanggalAdendum, tanggalBerakhir, nilai}`) + `file` | `Kontrak` |
| POST | `/api/kontrak/{id}/selesai` | login | `{keterangan}` | `Kontrak` |
| POST | `/api/kontrak/{id}/buka-kembali` | login | | `Kontrak` |
| DELETE | `/api/kontrak/{id}` | login | | 204 (permanen; file ikut dihapus) |

`IsianKontrak` = `{nama, penyedia, nomorPks, tanggalPks, tanggalMulai, tanggalBerakhir, nilai, ketentuan}`.
`ketentuan` = `{pengakhiran, denda, jaminan, keterangan}` (teks, boleh kosong). `perpanjangan` hanya lewat `PATCH`:
`belum` / `proses` / `diperpanjang` / `tidak`. Catat adendum mengubah `perpanjangan` menjadi `diperpanjang`; tandai
selesai mengubah `belum`/`proses` menjadi `tidak`.

### Dokumen dan file

| Metode | Alamat | Hak | Isi | Jawaban |
|---|---|---|---|---|
| POST | `/api/kontrak/{id}/dokumen` | login | multipart: `file` + `jenis` (`PKS utama` / `Adendum` / `BAST` / `Lainnya`) | 201 `Dokumen` |
| GET | `/api/dokumen/{id}/tautan?unduh=false` | login | | `{url, berlakuSampai}` |
| GET | `/api/berkas/{id}?sampai=&unduh=&tanda=` | semua (tautan bertanda tangan) | | isi file |

- Tautan berlaku `TAUTAN_MENIT` (bawaan 10 menit). Mode disk: `url` menuju `/api/berkas/...`. Mode R2: `url` langsung ke R2.
- Hanya PDF dan gambar yang tampil langsung; jenis lain selalu diunduh. Tidak ada alamat hapus dokumen.

### Riwayat

| Metode | Alamat | Hak | Isi | Jawaban |
|---|---|---|---|---|
| GET | `/api/riwayat?kontrakId=&sebelum=&batas=20` | login | `batas` 1–100 | `{data: CatatanRiwayat[], berikutnya: string \| null}` |

Halaman berikutnya: kirim `sebelum=<berikutnya>`. Pengguna biasa tidak menerima riwayat akun (`aksi = akun`).

### Akun (admin)

| Metode | Alamat | Hak | Isi | Jawaban |
|---|---|---|---|---|
| GET | `/api/akun` | admin | | `Akun[]` |
| GET | `/api/akun/alasan-nonaktif` | admin | | `string[]` |
| POST | `/api/akun` | admin | `{nama, email, jabatan, peran, emailNotifikasi?}` | 201 `{akun, sandiSementara}` |
| POST | `/api/akun/{id}/reset-sandi` | admin | | `{sandiSementara}` |
| POST | `/api/akun/{id}/nonaktifkan` | admin | `{alasan, keterangan?}` | `Akun` |
| POST | `/api/akun/{id}/aktifkan` | admin | | `Akun` |
| DELETE | `/api/akun/{id}` | admin | | 204 (hanya akun nonaktif) |
| PUT | `/api/akun/{id}/email-notifikasi` | admin atau pemilik | `{emailNotifikasi}` (kosong = email kantor) | `Akun` |

- `sandiSementara` hanya muncul sekali dan tidak disimpan dalam bentuk asli.
- Admin tidak bisa menonaktifkan, menghapus, atau mereset sandi akunnya sendiri (`AKUN_SENDIRI`). Admin aktif
  terakhir tidak bisa dinonaktifkan (`ADMIN_TERAKHIR`). `alasan` harus dari `GET /api/akun/alasan-nonaktif`.

### Notifikasi dan Web Push

| Metode | Alamat | Hak | Isi | Jawaban |
|---|---|---|---|---|
| GET | `/api/notifikasi/dibaca` | login | | `string[]` (id notifikasi lonceng yang sudah dibaca) |
| POST | `/api/notifikasi/dibaca` | login | `{ids: string[]}` (maks 500, id 1–100 karakter) | 204 |
| GET | `/api/push/kunci-publik` | login | | `{kunci: string \| null}` (`null` = VAPID belum diisi) |
| POST | `/api/push/langganan` | login | `PushSubscription.toJSON()`: `{endpoint (https), keys: {p256dh, auth}}` | 204 |
| DELETE | `/api/push/langganan` | login | `{endpoint}` | 204 |

Isi notifikasi lonceng disusun website dari daftar kontrak; backend hanya menyimpan status dibaca per akun.
Pengiriman pengingat email dan push dilakukan `kirim_pengingat.py` (cron), bukan lewat API. Lihat README.

### Lain-lain

| Metode | Alamat | Hak | Jawaban |
|---|---|---|---|
| GET | `/api/cek` | semua | `{"status": "ok"}` (cek server hidup) |

## Bentuk data

```ts
Akun = { id, nama, email, jabatan, peran: 'pengguna' | 'admin', aktif: boolean,
         nonaktif?: { alasan, keterangan, waktu, oleh }, emailNotifikasi? }

Kontrak = { id, nama, penyedia, nomorPks, tanggalPks, tanggalMulai, tanggalBerakhir, nilai,
            ketentuan: { pengakhiran, denda, jaminan, keterangan },
            perpanjangan: 'belum' | 'proses' | 'diperpanjang' | 'tidak',
            dokumen: Dokumen[],            // urut dari yang paling lama
            ditandaiSelesai: boolean, keteranganSelesai, revisi: number }

Dokumen = { id, nama, jenis, ukuran /* byte */, tanggal, tipeIsi, versi? /* data kontrak saat dokumen ini berlaku */ }

CatatanRiwayat = { id, waktu, oleh /* nama */, aksi: 'tambah' | 'ubah' | 'hapus' | 'selesai' | 'unggah' | 'akun',
                   rincian, kontrakId? }
```

Field opsional (`?`) yang kosong tidak dikirim. Sumber kebenaran: `backend/app/schemas.py`.

## Pengaturan yang memengaruhi API

Semua di `backend/.env` (contoh di `.env.contoh`, jangan di-commit): `JWT_MENIT`, `LAMA_KUNCI_DETIK`, `ASAL_FRONTEND`
(CORS), `PENYIMPANAN` + kunci R2, `MAKS_UKURAN_BERKAS_MB`, `TAUTAN_MENIT`, `EMAIL` + `SMTP_*`, `VAPID_*`.
Penjelasan tiap kunci: `docs/RANCANGAN-BACKEND.md` bagian 7 dan `backend/README.md`.
