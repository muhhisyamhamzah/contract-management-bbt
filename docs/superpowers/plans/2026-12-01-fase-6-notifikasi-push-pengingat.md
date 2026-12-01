# Fase 6: Notifikasi dibaca, Web Push, dan Pengingat Harian + Email — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Status "sudah dibaca" lonceng disimpan per akun di backend, browser bisa berlangganan Web Push, dan
`kirim_pengingat.py` (cron harian) mengirim pengingat 3, 2, 1 bulan lewat email dan Web Push tepat sekali.

**Architecture:** Tiga tabel baru (migrasi 0003): `notifikasi_dibaca`, `langganan_push`, `pengingat_terkirim`.
Dua router kecil (`notifikasi.py`, `push.py`). Logika pengingat murni di `app/pengingat.py`, yaitu padanan Python dari
`susunNotifikasi` dan `jadwalPengingat`. Pengirim email ada di `app/kirim_email.py` (smtplib, bawaan mode log), dan
pengirim push di `app/kirim_push.py` (pywebpush). Skrip `kirim_pengingat.py` mengklaim baris `pengingat_terkirim`
dulu, baru mengirim. Kalau pengiriman gagal, barisnya dihapus lagi. Di website: lonceng membaca dan menulis status
dibaca lewat API, `public/sw.js` menampilkan push, dan halaman Profil punya bagian "Notifikasi di perangkat ini".

**Tech Stack:** FastAPI, SQLAlchemy 2, Alembic, Postgres (Neon), pywebpush 2.5.0 (baru, diizinkan Hisyam 1 Des 2026),
smtplib (bawaan Python), React 19 + Vite, Service Worker API.

**Spec:** `docs/RANCANGAN-BACKEND.md`: bagian 3 (tabel `pengingat_terkirim`, `notifikasi_dibaca`, `langganan_push`),
bagian 4 ("Riwayat, notifikasi, Web Push"), bagian 6 ("Pengingat 3, 2, 1 bulan"), bagian 7 (.env), dan bagian 8
langkah 6. Juga `CLAUDE.md` bagian "Status kontrak dan pengingat" dan email pengingat. Contoh isi email:
`src/components/DialogContohEmail.tsx`.

## Global Constraints

- Jangan commit atau push tanpa izin Hisyam. Commit di rencana ini dibuat saat eksekusi yang sudah diizinkan;
  **push tetap menunggu kata "push"**, dan sebelum push jalankan `git pull` dulu.
- Library baru hanya `pywebpush==2.5.0`, ditulis di `backend/requirements.txt` dengan komentar
  `# Web Push (fase 6). Diizinkan Hisyam 1 Des 2026.` Library lain (frontend maupun backend) dilarang.
- Jangan commit `.env`. Kunci VAPID dan SMTP diisi Hisyam sendiri di `backend/.env`, dan tidak pernah dicetak ke
  chat atau log.
- Data contoh selalu fiktif dan memakai kata "Contoh".
- Pengingat 3, 2, 1 bulan **kalender**. Kalau tanggalnya tidak ada di bulan itu, dipakai hari terakhir bulannya.
  Contoh: 13 Des → 13 Sep, 13 Okt, 13 Nov; 31 Mei → 28 Feb atau 29 Feb (tahun kabisat).
- Pengingat berhenti kalau kontrak ditandai selesai atau dihapus. Pengingat dikirim ke **semua akun aktif**.
- Email dikirim ke `email_notifikasi` kalau ada, kalau tidak ke email kantor, tanpa perlu izin. Web Push hanya
  dikirim ke browser yang sudah mengizinkan.
- Nama aplikasi `Contract Management BBT`. Zona waktu `Asia/Jakarta` (`app.config.ZONA`).
- Semua galat API memakai bentuk `{detail, kode, kolom?}` lewat `GalatApi`, dan semua field API memakai camelCase
  (`SkemaDasar`).
- Website: tanpa warna hex di komponen (pakai token), tanpa placeholder contoh, dan tanpa tulisan "(opsional)".
  Kalau ada isian yang salah, fokus pindah ke isian pertama yang salah.
- Uji backend memakai branch Neon "uji" (sekitar 4 menit). Jalankan di latar dan jangan jalankan dua suite
  bersamaan. Daftar tabel di `tests/conftest.py::_TABEL` wajib ditambah tabel baru.

## Review Focus

1. **Cron jalan dua kali atau bersamaan di hari yang sama**: tidak boleh ada email atau push dobel. Yang
   menentukan adalah unik `pengingat_terkirim`, bukan "cek dulu lalu kirim". Diuji di Task 6.
2. **Adendum memindahkan tanggal berakhir**: tahap untuk tanggal baru dikirim lagi, dan tahap tanggal lama tidak
   dikirim ulang. Diuji di Task 6.
3. **SMTP mati**: baris email hari itu dihapus lagi, jadi besok dicoba ulang, dan push tetap terkirim. Diuji di
   Task 6.
4. **Langganan push kedaluwarsa (404/410)**: langganan dihapus, akun lain dan email tetap jalan, dan baris push
   akun itu tidak menghalangi push di browser barunya nanti. Diuji di Task 5 dan Task 6.
5. **Akun nonaktif, kontrak selesai, dan pemasangan pertama**: akun nonaktif tidak menerima apa pun. Kontrak
   selesai tidak diingatkan. Pada jalan pertama, setiap kontrak hanya dikirimi tahap **terbaru**, tidak menumpuk
   3+2+1, dan kalau tahap barunya lebih dari 3, akun itu menerima satu push ringkasan. Diuji di Task 4 dan Task 6.

---

### Task 1: Tabel, pengaturan, dan pywebpush

**Files:**
- Create: `backend/alembic/versions/0003_notifikasi_push_pengingat.py`
- Modify: `backend/app/models.py` (tiga model baru di akhir file), `backend/app/config.py`, `backend/requirements.txt`,
  `backend/.env.contoh`, `backend/tests/conftest.py` (`_TABEL`)
- Test: `backend/tests/test_tabel_fase6.py`, `backend/tests/test_config_pengingat.py`

**Interfaces:**
- Produces (models):
  - `NotifikasiDibaca(akun_id FK akun CASCADE, kunci String(100), waktu timestamptz now())`: PK (akun_id, kunci).
  - `LanggananPush(id, akun_id FK akun CASCADE, endpoint Text, p256dh String(200), auth String(100), dibuat_pada)`:
    `UniqueConstraint("endpoint", name="uq_langganan_push_endpoint")`, `Index("ix_langganan_push_akun_id")`.
  - `PengingatTerkirim(id, kontrak_id FK kontrak CASCADE, tahap SmallInteger, tanggal_berakhir Date,
    kanal String(10), akun_id FK akun CASCADE, waktu)`: `UniqueConstraint("kontrak_id", "tahap",
    "tanggal_berakhir", "kanal", "akun_id", name="uq_pengingat_terkirim")`, CHECK `tahap IN (1, 2, 3)` dan
    `kanal IN ('email', 'push')`.
- Produces (Pengaturan): `email: Literal["log", "smtp"] = "log"`, `smtp_host: str = ""`, `smtp_port: int = 587`,
  `smtp_user: str = ""`, `smtp_sandi: str = ""`, `smtp_pengirim: str = ""`, `vapid_publik: str = ""`,
  `vapid_privat: str = ""`, `vapid_kontak: str = ""`, dan properti `push_aktif: bool` (ketiga kunci VAPID terisi).
  Isian SMTP dan VAPID dirapikan dari spasi seperti kunci R2.

- [ ] **Step 1: Tulis uji yang gagal**

```python
# tests/test_config_pengingat.py
def test_bawaan_email_log_dan_push_mati():
    p = Pengaturan(_env_file=None, jwt_secret=RAHASIA)
    assert p.email == "log" and p.push_aktif is False

def test_smtp_tanpa_host_atau_pengirim_ditolak_dengan_nama_kuncinya():
    with pytest.raises(ValidationError) as e:
        Pengaturan(_env_file=None, jwt_secret=RAHASIA, email="smtp", smtp_host=" ")
    assert "SMTP_HOST" in str(e.value) and "SMTP_PENGIRIM" in str(e.value)

def test_vapid_setengah_ditolak():
    with pytest.raises(ValidationError) as e:
        Pengaturan(_env_file=None, jwt_secret=RAHASIA, vapid_publik="publik-contoh")
    assert "VAPID_PRIVAT" in str(e.value) and "VAPID_KONTAK" in str(e.value)

def test_galat_tidak_mencetak_sandi_smtp():
    with pytest.raises(ValidationError) as e:
        Pengaturan(_env_file=None, jwt_secret=RAHASIA, email="smtp", smtp_sandi="sandi-contoh-ujungnya")
    assert "ngnya" not in str(e.value)

# tests/test_tabel_fase6.py (memakai fixture db, buat_akun)
def test_pengingat_terkirim_unik_per_tahap_tanggal_kanal_akun(db, buat_akun): ...
    # INSERT dua baris identik → IntegrityError; beda kanal atau tanggal_berakhir → boleh.
def test_langganan_push_endpoint_unik(db, buat_akun): ...
def test_hapus_akun_menghapus_dibaca_dan_langganan(db, buat_akun): ...
```

Pesan validator SMTP: `"EMAIL=smtp tetapi kunci ini kosong di backend/.env: SMTP_HOST, SMTP_PENGIRIM. Isi semuanya,
atau pakai EMAIL=log."` Pesan VAPID: `"Kunci VAPID harus diisi ketiganya atau dikosongkan ketiganya. Yang kosong:
VAPID_PRIVAT, VAPID_KONTAK. Buat kuncinya dengan: python buat_kunci_vapid.py"`.

- [ ] **Step 2: Jalankan, pastikan gagal**

Run: `cd backend && .venv/bin/python -m pytest tests/test_config_pengingat.py tests/test_tabel_fase6.py -q`
Expected: FAIL (field `email` tidak ada, dan tabel tidak ada).

- [ ] **Step 3: Buat model, migrasi 0003 (`down_revision="0002"`, downgrade menghapus ketiga tabel), dan pengaturan.
  Tambah `notifikasi_dibaca, langganan_push, pengingat_terkirim` ke `_TABEL`. Tambah `pywebpush==2.5.0` beserta
  komentar izinnya ke requirements, lalu `.venv/bin/pip install -r requirements.txt`. Isi `.env.contoh` dengan blok
  EMAIL/SMTP dan VAPID yang dikomentari dan memakai nilai contoh.**

- [ ] **Step 4: Jalankan, pastikan lulus**

Run: perintah Step 2, lalu `.venv/bin/python -m pytest tests/test_tabel.py tests/test_kerangka.py -q`
Expected: semua PASS.

- [ ] **Step 5: Commit**

```bash
git add backend/alembic/versions/0003_notifikasi_push_pengingat.py backend/app/models.py backend/app/config.py \
  backend/requirements.txt backend/.env.contoh backend/tests/conftest.py backend/tests/test_tabel_fase6.py \
  backend/tests/test_config_pengingat.py
git commit -m "fase 6: tabel notifikasi dibaca, langganan push, pengingat terkirim; pengaturan email dan VAPID"
```

### Task 2: API notifikasi dibaca

**Files:**
- Create: `backend/app/routers/notifikasi.py`
- Modify: `backend/app/main.py` (include_router), `backend/app/schemas.py`
- Test: `backend/tests/test_notifikasi_dibaca.py`

**Interfaces:**
- Consumes: `NotifikasiDibaca` (Task 1).
- Produces: `GET /api/notifikasi/dibaca` → `string[]` (kunci milik akun ini, urutan bebas).
  `POST /api/notifikasi/dibaca` body `IsianDibaca{ids: list[str]}` → 204. Batas: maksimal 500 id, setiap id 1–100
  karakter. Kalau melebihi, hasilnya 422 `ISIAN_TIDAK_SAH` lewat validasi biasa.

- [ ] **Step 1: Tulis uji yang gagal**

```python
def test_dibaca_kosong_untuk_akun_baru(klien, token_wahyu):
    assert klien.get("/api/notifikasi/dibaca", headers=token_wahyu).json() == []

def test_tandai_lalu_baca_tanpa_ganda(klien, token_wahyu):
    for _ in range(2):  # dikirim dua kali (klik ganda) tetap 204
        r = klien.post("/api/notifikasi/dibaca", json={"ids": ["1-tahap-3-2027-01-31", "2-lewat-2026-11-01"]}, headers=token_wahyu)
        assert r.status_code == 204
    assert sorted(klien.get("/api/notifikasi/dibaca", headers=token_wahyu).json()) == ["1-tahap-3-2027-01-31", "2-lewat-2026-11-01"]

def test_dibaca_per_akun(klien, token_wahyu, token_admin): ...  # milik admin tidak terlihat oleh wahyu

def test_ids_terlalu_banyak_atau_terlalu_panjang_422(klien, token_wahyu): ...  # 501 id; satu id 101 karakter

def test_perlu_masuk(klien):
    assert klien.get("/api/notifikasi/dibaca").status_code == 401
```

- [ ] **Step 2: Jalankan, pastikan gagal.** Run: `.venv/bin/python -m pytest tests/test_notifikasi_dibaca.py -q`.
  Expected: 404 pada semua uji.
- [ ] **Step 3: Buat router.** POST memakai `insert(...).on_conflict_do_nothing(index_elements=["akun_id", "kunci"])`
  dari `sqlalchemy.dialects.postgresql`. Id ganda dalam satu kiriman dibuang dulu dengan `dict.fromkeys`.
- [ ] **Step 4: Jalankan, pastikan lulus.**
- [ ] **Step 5: Commit** `fase 6: API notifikasi dibaca per akun`.

### Task 3: API langganan Web Push

**Files:**
- Create: `backend/app/routers/push.py`
- Modify: `backend/app/main.py`, `backend/app/schemas.py`
- Test: `backend/tests/test_push_langganan.py`

**Interfaces:**
- Consumes: `LanggananPush`, `pengaturan.push_aktif`, `pengaturan.vapid_publik` (Task 1).
- Produces:
  - `GET /api/push/kunci-publik` → `{"kunci": str | null}`. Nilainya `null` kalau VAPID belum diatur; website lalu
    menulis "Notifikasi perangkat belum diaktifkan di server."
  - `POST /api/push/langganan` body `IsianLangganan{endpoint: str (https, ≤ 2000), keys: {p256dh: str ≤ 200,
    auth: str ≤ 100}}` → 204. Bentuk ini sama dengan `PushSubscription.toJSON()`. Endpoint yang sudah ada
    **dipindah** ke akun yang sedang masuk dan kuncinya diperbarui. Ini kasus satu browser dipakai bergantian.
    Upsert memakai `on_conflict_do_update(index_elements=["endpoint"])`.
  - `DELETE /api/push/langganan` body `{endpoint}` → 204, hanya menghapus milik akun ini. Kalau tidak ada,
    jawabannya tetap 204.
  - Endpoint yang bukan `https://` → 422 dengan kolom `endpoint`.

- [ ] **Step 1: Tulis uji yang gagal**

```python
def test_kunci_publik_null_kalau_vapid_kosong(klien, token_wahyu, monkeypatch): ...
def test_kunci_publik_terisi(klien, token_wahyu, monkeypatch):  # monkeypatch pengaturan.vapid_publik dan push_aktif
    assert r.json() == {"kunci": "publik-contoh"}
def test_langganan_disimpan_lalu_dihapus(klien, token_wahyu, db): ...
def test_endpoint_sama_dipindah_ke_akun_yang_masuk(klien, token_wahyu, token_admin, db): ...  # satu baris, akun_id admin
def test_hapus_langganan_akun_lain_tidak_berpengaruh(klien, token_wahyu, token_admin, db): ...
def test_endpoint_bukan_https_422(klien, token_wahyu): ...
```

- [ ] **Step 2–4:** Jalankan dan pastikan gagal, buat router, lalu jalankan lagi dan pastikan lulus. Run:
  `.venv/bin/python -m pytest tests/test_push_langganan.py -q`.
- [ ] **Step 5: Commit** `fase 6: API langganan Web Push`.

### Task 4: Jadwal dan isi pengingat (fungsi murni)

**Files:**
- Create: `backend/app/pengingat.py`
- Test: `backend/tests/test_pengingat_jadwal.py` (tanpa database)

**Interfaces:**
- Produces:
  - `geser_bulan(t: date, bulan: int) -> date`: sama dengan `geserBulan` di `src/lib/format.ts`.
  - `TAHAP = (3, 2, 1)`, `BATAS_HARI_NOTIFIKASI = 120`.
  - `@dataclass(frozen=True) class Notifikasi: id: str; judul: str; isi: str; tanggal: date; kontrak_id: int;
    jenis: Literal["pengingat", "lewat"]; tahap: int | None; tanggal_berakhir: date`.
  - `susun_notifikasi(daftar: Iterable[Kontrak], hari_ini: date) -> list[Notifikasi]`: padanan persis
    `susunNotifikasi` (`src/lib/notifikasi.ts`), dengan id, judul, isi, aturan 120 hari, dan urutan yang sama.
    Tanggal di `isi` diformat seperti `formatTanggal`, yaitu "31 Januari 2027". Pakai `app/format.py` kalau sudah
    ada fungsinya; kalau belum, tambahkan `format_tanggal(date) -> str` di sana.
  - `susun_email(nama: str, daftar: list[Notifikasi]) -> tuple[str, str]` (subjek, isi teks), dengan teks persis
    seperti `DialogContohEmail`:
    - subjek: `Pengingat kontrak: {n} kontrak perlu diurus`;
    - badan: `Halo {nama},` / `Kontrak berikut perlu diperpanjang, diadendum, atau ditandai selesai:` /
      `- {judul} ({tanggal}): {isi}` / `Buka Contract Management BBT dan masuk dengan email kantor untuk melihat
      rinciannya.`, diikuti baris alamat website `pengaturan.daftar_asal[0]`.

- [ ] **Step 1: Tulis uji yang gagal**

```python
@pytest.mark.parametrize("akhir,harap", [
    (date(2026, 12, 13), [date(2026, 9, 13), date(2026, 10, 13), date(2026, 11, 13)]),
    (date(2027, 5, 31), [date(2027, 2, 28), date(2027, 3, 31), date(2027, 4, 30)]),
    (date(2028, 5, 31), [date(2028, 2, 29), date(2028, 3, 31), date(2028, 4, 30)]),
])
def test_tanggal_tahap_bulan_kalender(akhir, harap):
    assert [geser_bulan(akhir, -b) for b in TAHAP] == harap

def test_satu_notifikasi_per_kontrak_tahap_terbaru():
    # akhir 13 Des 2026, hari ini 20 Nov 2026 → hanya "Pengingat 1 bulan", id "7-tahap-1-2026-12-13"
def test_kontrak_lewat_jadi_notifikasi_lewat(): ...       # id "7-lewat-2026-11-01", judul "Kontrak sudah lewat"
def test_kontrak_selesai_dan_lewat_lebih_120_hari_dibuang(): ...
def test_tahap_hari_ini_sudah_terkirim(): ...             # tanggal tahap == hari_ini ikut
def test_urut_terbaru_dulu(): ...
def test_isi_email_sama_dengan_contoh_di_website():
    subjek, isi = susun_email("Wahyu Contoh", [notifikasi_contoh])
    assert subjek == "Pengingat kontrak: 1 kontrak perlu diurus"
    assert isi.startswith("Halo Wahyu Contoh,\n") and '"Jasa Contoh Kebersihan" habis 13 Desember 2026.' in isi
```

Kontrak di uji ini cukup berupa objek `Kontrak(...)` tanpa sesi database, dengan atribut `id`, `nama`,
`tanggal_berakhir`, dan `ditandai_selesai`.

- [ ] **Step 2–4:** Jalankan dan pastikan gagal, buat modul, lalu jalankan lagi dan pastikan lulus. Run:
  `.venv/bin/python -m pytest tests/test_pengingat_jadwal.py -q`.
- [ ] **Step 5: Commit** `fase 6: jadwal dan isi pengingat di backend (padanan susunNotifikasi)`.

### Task 5: Pengirim email dan push

**Files:**
- Create: `backend/app/kirim_email.py`, `backend/app/kirim_push.py`
- Test: `backend/tests/test_kirim_email.py`, `backend/tests/test_kirim_push.py`

**Interfaces:**
- Produces:
  - `kirim_email(ke: str, subjek: str, isi: str, p: Pengaturan = pengaturan) -> None`.
    - Mode `log`: menulis `log.info("Email (mode log) ke %s: %s", ke, subjek)` dan tidak membuka koneksi.
    - Mode `smtp`: `smtplib.SMTP(host, port, timeout=20)`, lalu `starttls()` kalau port 587, `login` kalau
      `smtp_user` terisi, lalu `send_message` dengan `EmailMessage`. Pengirim:
      `formataddr(("Contract Management BBT", smtp_pengirim))`.
    - Galat apa pun dilempar sebagai `GagalKirim(Exception)`. Pesannya tanpa sandi.
  - `HasilPush = Literal["terkirim", "kedaluwarsa", "gagal"]`.
  - `kirim_push(langganan: LanggananPush, judul: str, isi: str, url: str, p: Pengaturan = pengaturan) -> HasilPush`.
    Memanggil `pywebpush.webpush(subscription_info={"endpoint", "keys": {p256dh, auth}},
    data=json.dumps({"judul", "isi", "url"}), vapid_private_key=p.vapid_privat,
    vapid_claims={"sub": p.vapid_kontak}, timeout=10, ttl=86400)`.
    - `WebPushException` dengan status 404/410 → `"kedaluwarsa"`.
    - Galat lain → `"gagal"` (dicatat di log tanpa kunci).

- [ ] **Step 1: Tulis uji yang gagal**

```python
def test_mode_log_tidak_membuka_smtp(monkeypatch, caplog):  # smtplib.SMTP dipatch jadi lempar AssertionError
def test_mode_smtp_starttls_login_kirim(monkeypatch):       # SMTP tiruan mencatat urutan: starttls, login, send_message
    assert tiruan.urutan == ["starttls", "login", "send_message"] and tiruan.pesan["To"] == "wahyu@contoh.id"
def test_smtp_mati_jadi_gagal_kirim(monkeypatch):           # SMTP tiruan lempar OSError → GagalKirim
def test_push_terkirim(monkeypatch):                        # webpush tiruan menerima data JSON {judul, isi, url}
def test_push_410_kedaluwarsa(monkeypatch): ...
def test_push_500_gagal(monkeypatch): ...
```

- [ ] **Step 2–4:** Jalankan dan pastikan gagal, buat modul, lalu jalankan lagi dan pastikan lulus. Run:
  `.venv/bin/python -m pytest tests/test_kirim_email.py tests/test_kirim_push.py -q`.
- [ ] **Step 5: Commit** `fase 6: pengirim email (smtplib, mode log) dan Web Push`.

### Task 6: Skrip `kirim_pengingat.py` dan `buat_kunci_vapid.py`

**Files:**
- Create: `backend/kirim_pengingat.py`, `backend/buat_kunci_vapid.py`
- Modify: `backend/README.md` (bagian baru "Pengingat harian (cron)"), `docs/RANCANGAN-BACKEND.md` (bagian 6 dan 8
  langkah 6)
- Test: `backend/tests/test_kirim_pengingat.py`

**Interfaces:**
- Consumes: `susun_notifikasi`, `susun_email` (Task 4), `kirim_email`, `GagalKirim`, `kirim_push` (Task 5), dan
  model-model Task 1.
- Produces: `@dataclass class Laporan: email: int; push: int; gagal: int; langganan_dihapus: int` dan
  `jalankan(db: Session, hari_ini: date, kirim_email=kirim_email, kirim_push=kirim_push) -> Laporan`.
  `main()` memakai `datetime.now(ZONA).date()` lalu mencetak laporan.

Algoritma `jalankan` (ditulis di sini karena signature dan uji belum menentukannya):

```
notif = [n for n in susun_notifikasi(kontrak semua, hari_ini) if n.jenis == "pengingat"]
for akun in akun aktif (urut id):
    # Email: klaim semua tahap baru dulu; satu email per akun berisi SELURUH isi lonceng hari ini.
    baru = klaim(akun, notif, "email")  # INSERT ... ON CONFLICT DO NOTHING RETURNING; commit per klaim
    if baru:
        try: kirim_email(alamat akun, *susun_email(akun.nama, susun_notifikasi(...)))  → email += 1
        except GagalKirim: hapus baris klaim `baru`; gagal += 1
    # Push: hanya kalau akun punya langganan. Tanpa langganan tidak diklaim.
    langganan = langganan akun
    if langganan:
        baru = klaim(akun, notif, "push")
        pesan = [(n.judul, n.isi, f"/kontrak/{n.kontrak_id}") for n in baru]
        if len(baru) > 3: pesan = [("Pengingat kontrak", f"{len(baru)} kontrak perlu diurus", "/")]
        hasil per langganan per pesan; "kedaluwarsa" → hapus langganan, langganan_dihapus += 1
        kalau tidak ada satu pun "terkirim": hapus baris klaim `baru`; gagal += 1  (kedaluwarsa semua = tidak diklaim)
        else push += len(pesan)
```

Klaim di-commit sebelum pengiriman. Itu sebabnya cron kedua yang berjalan bersamaan tidak bisa mengklaim baris yang
sama.

- [ ] **Step 1: Tulis uji yang gagal** (memakai db, buat_akun, dan kontrak yang dibuat langsung lewat model, dengan
  email dan push tiruan yang mencatat panggilan)

```python
def test_tahap_terbaru_dikirim_sekali_ke_semua_akun_aktif(db, buat_akun): ...
    # 2 akun aktif + 1 nonaktif, satu kontrak tahap 1 bulan → 2 email; nonaktif tidak menerima
def test_jalan_kedua_hari_sama_tidak_dobel(db, buat_akun): ...      # Laporan(email=0, push=0, ...)
def test_email_ke_email_notifikasi_kalau_ada(db, buat_akun): ...
def test_kontrak_selesai_tidak_diingatkan(db, buat_akun): ...
def test_adendum_tanggal_baru_dikirim_lagi(db, buat_akun): ...      # ubah tanggal_berakhir → tahap baru terkirim
def test_tahap_berikutnya_dikirim_bulan_depan(db, buat_akun): ...   # hari_ini maju dari tahap 2 ke tahap 1 → email lagi
def test_smtp_gagal_klaim_dihapus_besok_dicoba_lagi(db, buat_akun): ...
def test_push_kedaluwarsa_langganan_dihapus_email_tetap(db, buat_akun): ...
def test_tanpa_langganan_push_tidak_diklaim(db, buat_akun): ...
def test_lebih_dari_3_tahap_baru_satu_push_ringkasan(db, buat_akun): ...
def test_kontrak_yang_dihapus_tidak_menyisakan_klaim(db, buat_akun): ...  # CASCADE
```

- [ ] **Step 2: Jalankan dan pastikan gagal.** Run: `.venv/bin/python -m pytest tests/test_kirim_pengingat.py -q`.
  Expected: ImportError.
- [ ] **Step 3: Buat `kirim_pengingat.py`.** Buat juga `buat_kunci_vapid.py`, yang memakai `py_vapid.Vapid01`
  (ikut terpasang bersama pywebpush) untuk membuat pasangan kunci. Skrip itu mencetak tiga baris `.env`
  (`VAPID_PUBLIK=` application server key base64url, `VAPID_PRIVAT=` kunci privat base64url DER, dan
  `VAPID_KONTAK=mailto:`) dengan pesan "Salin sendiri ke backend/.env; jangan dibagikan." Skrip ini tidak menulis
  file. README mendapat bagian baru yang menjelaskan:
  - crontab `0 7 * * * cd /jalur/backend && .venv/bin/python kirim_pengingat.py >> pengingat.log 2>&1`
    (zona server WIB, atau `CRON_TZ=Asia/Jakarta`);
  - cara mencoba tanpa SMTP (`EMAIL=log`);
  - cara membuat kunci VAPID.

  Di RANCANGAN-BACKEND bagian 6, catat tiga keputusan: tahap terbaru saja, push ringkasan untuk lebih dari 3, dan
  akun tanpa langganan tidak diklaim. Tandai bagian 8 langkah 6 sebagai "Sudah (… Des 2026)".
- [ ] **Step 4: Jalankan dan pastikan lulus.** Lalu jalankan seluruh suite di latar:
  `.venv/bin/python -m pytest -q > hasil.txt 2>&1`. Expected: semua PASS.
- [ ] **Step 5: Commit** `fase 6: skrip pengingat harian (email + Web Push) dan pembuat kunci VAPID`.

### Task 7: Website: status dibaca lewat API

**Files:**
- Create: `src/lib/notifikasiApi.ts`, `src/lib/notifikasiApi.test.ts`
- Modify: `src/components/PenyediaData.tsx` (muat dibaca setelah masuk, kosongkan saat keluar, `tandaiDibaca`
  mengirim POST), `src/lib/notifikasi.ts` (hapus komentar "Belum ada backend")

**Interfaces:**
- Consumes: `GET/POST /api/notifikasi/dibaca` (Task 2).
- Produces: `idBaru(lama: ReadonlySet<string>, ids: string[]): string[]`, yaitu id yang belum ada di `lama`, tanpa
  duplikat. Kalau hasilnya kosong, `tandaiDibaca` tidak mengirim permintaan apa pun.
- Perilaku:
  - `tandaiDibaca` langsung mengubah tampilan dulu, baru mengirim. Kalau gagal, tampilan **tidak** dikembalikan
    dan tidak ada toast. Status dibaca sifatnya ringan; saat dimuat ulang, server yang benar. Keputusan ini dicatat
    di komentar.
  - Status dibaca dimuat bersamaan dengan daftar kontrak, dengan pola `batal` yang sama. Saat keluar atau sesi
    habis, isinya dikosongkan.

- [ ] **Step 1: Tulis uji yang gagal**

```ts
it('hanya id yang belum dibaca, tanpa ganda', () => {
  expect(idBaru(new Set(['a']), ['a', 'b', 'b', 'c'])).toEqual(['b', 'c'])
})
it('kosong kalau semua sudah dibaca', () => { expect(idBaru(new Set(['a']), ['a'])).toEqual([]) })
```

- [ ] **Step 2–4:** Jalankan `npm test -- notifikasiApi` dan pastikan gagal. Buat kodenya. Lalu jalankan `npm test`,
  `npm run lint`, dan `npm run build`, dan pastikan semua lulus.
- [ ] **Step 5: Cek di browser** (backend menyala): masuk, tandai satu notifikasi dibaca, muat ulang halaman.
  Notifikasi itu harus tetap dibaca. Masuk di jendela privat dengan akun yang sama, dan statusnya harus sama.
- [ ] **Step 6: Commit** `fase 6: status dibaca lonceng disimpan di backend`.

### Task 8: Website: izinkan notifikasi perangkat (Web Push)

**Files:**
- Create: `public/sw.js`, `src/lib/push.ts`, `src/lib/push.test.ts`, `src/components/KartuNotifikasiPerangkat.tsx`
- Modify: `src/pages/Profil.tsx` (kartu baru di bawah "Email pengingat"), `src/components/PenyediaData.tsx`
  (`keluar()` memanggil `matikanPush()` dulu, menunggu paling lama 3 detik, baru `hapusToken()`)

**Interfaces:**
- Consumes: `/api/push/kunci-publik`, `/api/push/langganan` (Task 3). Payload push `{judul, isi, url}` (Task 5).
- Produces (`src/lib/push.ts`):
  - `kunciKeBytes(base64url: string): Uint8Array` (fungsi murni, diuji).
  - `type KeadaanPush = 'tidak-didukung' | 'server-belum' | 'ditolak' | 'mati' | 'aktif'`.
  - `bacaKeadaanPush(): Promise<KeadaanPush>`, `aktifkanPush(): Promise<KeadaanPush>`, `matikanPush(): Promise<void>`.
    Ketiganya memakai `navigator.serviceWorker.register('/sw.js')`, `pushManager.subscribe({userVisibleOnly: true,
    applicationServerKey})`, dan API backend. `matikanPush` tidak pernah melempar galat.
- `public/sw.js`:
  - `push`: tampilkan `showNotification(judul, {body: isi, icon: '/favicon.png', data: {url}})`.
  - `notificationclick`: fokus ke tab website yang sudah terbuka lalu `navigate(url)`; kalau tidak ada, `openWindow(url)`.
- Teks kartu "Notifikasi di perangkat ini", per keadaan:
  - `aktif`: "Aktif. Pengingat kontrak muncul di perangkat ini walau website tertutup." + tombol "Matikan".
  - `mati`: "Belum aktif." + tombol utama "Izinkan notifikasi".
  - `ditolak`: "Browser menolak notifikasi. Izinkan dari pengaturan situs di browser, lalu muat ulang halaman ini."
  - `tidak-didukung`: "Browser ini belum mendukung notifikasi. Di iPhone, tambahkan website ke Layar Utama dulu."
  - `server-belum`: "Notifikasi perangkat belum diaktifkan di server."
  - Selama proses, tombol memakai `TombolProses`. Galat ditampilkan lewat toast dengan `pesanGalat`.

- [ ] **Step 1: Tulis uji yang gagal**

```ts
it('base64url tanpa padding jadi byte', () => {
  expect(Array.from(kunciKeBytes('AQID_-8'))).toEqual([1, 2, 3, 255, 239])
})
```

- [ ] **Step 2–4:** Jalankan `npm test -- push` dan pastikan gagal. Buat kodenya. Lalu jalankan `npm test`,
  `npm run lint`, dan `npm run build`, dan pastikan semua lulus.
- [ ] **Step 5: Cek di browser.**
  - Isi kunci VAPID di `.env`, nyalakan ulang backend, buka Profil, klik "Izinkan notifikasi", lalu izinkan.
    Keadaan harus menjadi aktif, dan baris `langganan_push` bertambah.
  - Jalankan `kirim_pengingat.py` dengan data seed yang punya tahap jatuh tempo. Notifikasinya harus muncul, dan
    mengkliknya harus membuka Detail kontrak.
  - Klik "Matikan": barisnya harus terhapus.
  - Kalau Hisyam belum mengisi VAPID, cukup cek keadaan `server-belum`, lalu catat di ledger.
- [ ] **Step 6: Commit** `fase 6: izinkan notifikasi perangkat (service worker + Web Push)`.

---

**Catatan untuk Hisyam setelah selesai:**
- Arifky perlu menjalankan `pip install -r requirements.txt` (pywebpush) dan `alembic upgrade head` (migrasi 0003).
- Kunci VAPID dibuat dengan `python buat_kunci_vapid.py`, lalu diisi sendiri ke `.env`.
- Akun SMTP menunggu tim IT. Sampai saat itu email hanya ditulis ke log.
