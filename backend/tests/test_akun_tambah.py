"""Fase 5: daftar akun, alasan nonaktif, dan tambah akun (admin)."""
import re

from sqlalchemy import select

ISIAN = {"nama": "Dewi Contoh", "email": "dewi.contoh@bbt.go.id", "jabatan": "Tim Pengadaan", "peran": "pengguna"}


def _riwayat_terakhir(db):
    from app.models import Riwayat

    db.expire_all()
    return db.scalars(select(Riwayat).order_by(Riwayat.id.desc())).first()


def test_buat_sandi_sementara_10_karakter_tanpa_huruf_mirip():
    from app.security import buat_sandi_sementara

    a, b = buat_sandi_sementara(), buat_sandi_sementara()
    assert len(a) == 10 and a != b
    assert re.fullmatch(r"[ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnpqrstuvwxyz23456789]{10}", a)


def test_cek_email_notifikasi():
    from app.aturan_akun import cek_email_notifikasi

    assert cek_email_notifikasi("", "x@y.id") == ""
    assert cek_email_notifikasi("   ", "x@y.id") == ""
    assert cek_email_notifikasi("a@b", "x@y.id") == "Format email belum benar, misalnya nama.anda@gmail.com."
    assert cek_email_notifikasi("X@Y.id", "x@y.id") == "Ini sama dengan email kantor. Isi email pribadi, atau kosongkan."
    assert cek_email_notifikasi("pribadi.contoh@gmail.com", "x@y.id") == ""


def test_daftar_akun_hanya_admin(klien, token_wahyu):
    r = klien.get("/api/akun", headers=token_wahyu)
    assert r.status_code == 403 and r.json()["kode"] == "KHUSUS_ADMIN"
    assert r.json()["detail"] == "Hanya admin yang bisa mengelola akun."


def test_daftar_akun_tanpa_sandi(klien, token_admin):
    r = klien.get("/api/akun", headers=token_admin)
    assert r.status_code == 200
    [a] = r.json()
    assert a["email"] == "admin.contoh@bbt.go.id" and a["peran"] == "admin"
    assert not {"sandi", "passwordHash", "sandiSementara"} & set(a)


def test_alasan_nonaktif_sama_dengan_frontend(klien, token_admin):
    assert klien.get("/api/akun/alasan-nonaktif", headers=token_admin).json() == [
        "Pindah divisi atau unit",
        "Keluar dari kantor (resign atau pensiun)",
        "Masa kerja atau magang selesai",
        "Cuti panjang",
        "Lainnya",
    ]


def test_tambah_akun_memberi_sandi_sementara_sekali(klien, token_admin, db):
    r = klien.post("/api/akun", json={**ISIAN, "emailNotifikasi": "dewi.contoh.pribadi@gmail.com"}, headers=token_admin)
    assert r.status_code == 201, r.text
    h = r.json()
    assert len(h["sandiSementara"]) == 10 and h["akun"]["aktif"] is True and h["akun"]["peran"] == "pengguna"
    assert h["akun"]["emailNotifikasi"] == "dewi.contoh.pribadi@gmail.com"
    assert klien.post("/api/auth/masuk", json={"email": ISIAN["email"], "sandi": h["sandiSementara"]}).status_code == 200
    assert h["sandiSementara"] not in klien.get("/api/akun", headers=token_admin).text
    c = _riwayat_terakhir(db)
    # Masuk dengan sandi sementara tidak mencatat riwayat, jadi catatan terakhir tetap pembuatan akun.
    assert (c.aksi, c.rincian, c.oleh_nama) == ("akun", "Membuat akun Dewi Contoh (Pengguna)", "Admin Contoh")
    assert h["sandiSementara"] not in c.rincian


def test_tambah_admin_dicatat_sebagai_admin(klien, token_admin, db):
    r = klien.post("/api/akun", json={**ISIAN, "peran": "admin"}, headers=token_admin)
    assert r.status_code == 201 and "emailNotifikasi" not in r.json()["akun"]
    assert _riwayat_terakhir(db).rincian == "Membuat akun Dewi Contoh (Admin)"


def test_tambah_akun_email_dirapikan_dan_ganda_409(klien, token_admin):
    r = klien.post("/api/akun", json={**ISIAN, "email": "  Dewi.Contoh@BBT.go.id "}, headers=token_admin)
    assert r.status_code == 201 and r.json()["akun"]["email"] == "dewi.contoh@bbt.go.id"
    r = klien.post("/api/akun", json={**ISIAN, "email": "DEWI.contoh@bbt.go.id"}, headers=token_admin)
    assert r.status_code == 409 and r.json()["kode"] == "EMAIL_SUDAH_ADA"
    assert r.json()["kolom"]["email"] == "Email ini sudah punya akun. Pakai Reset sandi kalau pemiliknya lupa kata sandi."


def test_tambah_akun_isian_salah_422(klien, token_admin):
    r = klien.post(
        "/api/akun",
        json={**ISIAN, "nama": " ", "email": "bukan-email", "jabatan": "", "emailNotifikasi": "dewi.contoh@bbt.go.id"},
        headers=token_admin,
    )
    assert r.status_code == 422 and r.json()["kode"] == "ISIAN_TIDAK_SAH"
    assert r.json()["kolom"] == {
        "nama": "Isi nama lengkap pemilik akun.",
        "email": "Format email belum benar, misalnya nama@banktanah.id.",
        "jabatan": "Isi jabatan, misalnya Tim Pengadaan.",
    }
    r = klien.post("/api/akun", json={**ISIAN, "email": " "}, headers=token_admin)
    assert r.json()["kolom"]["email"] == "Isi email kantor, misalnya nama@banktanah.id."
    r = klien.post("/api/akun", json={**ISIAN, "emailNotifikasi": "Dewi.Contoh@bbt.go.id"}, headers=token_admin)
    assert r.json()["kolom"] == {"emailNotifikasi": "Ini sama dengan email kantor. Isi email pribadi, atau kosongkan."}


def test_tambah_akun_pengguna_biasa_403(klien, token_wahyu):
    r = klien.post("/api/akun", json=ISIAN, headers=token_wahyu)
    assert r.status_code == 403 and r.json()["kode"] == "KHUSUS_ADMIN"
