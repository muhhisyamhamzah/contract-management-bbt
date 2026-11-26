"""Fase 5: email pengingat diatur pemilik akun (Profil) atau admin (menu Admin)."""
from sqlalchemy import func, select


def _riwayat(db):
    from app.models import Riwayat

    db.expire_all()
    return db.scalars(select(Riwayat).order_by(Riwayat.id.desc())).first(), db.scalar(select(func.count()).select_from(Riwayat))


def _atur(klien, token, id_, email):
    return klien.put(f"/api/akun/{id_}/email-notifikasi", json={"emailNotifikasi": email}, headers=token)


def test_pemilik_mengatur_email_pengingat_sendiri(klien, token_wahyu, db):
    saya = klien.get("/api/auth/saya", headers=token_wahyu).json()
    r = _atur(klien, token_wahyu, saya["id"], " wahyu.contoh.pribadi@gmail.com ")
    assert r.status_code == 200, r.text
    assert r.json()["emailNotifikasi"] == "wahyu.contoh.pribadi@gmail.com"
    assert _riwayat(db)[0].rincian == "Mengatur email pengingat Wahyu Contoh ke wahyu.contoh.pribadi@gmail.com"
    r = _atur(klien, token_wahyu, saya["id"], "")
    assert r.status_code == 200 and "emailNotifikasi" not in r.json()
    assert _riwayat(db)[0].rincian == "Mengembalikan email pengingat Wahyu Contoh ke email kantor"
    # Tersimpan: terbaca lagi dari server.
    assert "emailNotifikasi" not in klien.get("/api/auth/saya", headers=token_wahyu).json()


def test_pengguna_tidak_bisa_mengatur_email_orang_lain(klien, token_wahyu, token_admin):
    id_admin = next(a["id"] for a in klien.get("/api/akun", headers=token_admin).json() if a["peran"] == "admin")
    r = _atur(klien, token_wahyu, id_admin, "")
    assert r.status_code == 403 and r.json()["kode"] == "KHUSUS_ADMIN"


def test_admin_mengatur_email_pengingat_akun_lain_dan_isian_salah(klien, token_admin, token_wahyu, db):
    id_ = next(a["id"] for a in klien.get("/api/akun", headers=token_admin).json() if a["email"] == "wahyu.contoh@bbt.go.id")
    r = _atur(klien, token_admin, id_, "wahyu.contoh.pribadi@gmail.com")
    assert r.status_code == 200 and r.json()["emailNotifikasi"] == "wahyu.contoh.pribadi@gmail.com"
    catatan, jumlah = _riwayat(db)
    assert catatan.oleh_nama == "Admin Contoh"
    r = _atur(klien, token_admin, id_, "Wahyu.Contoh@bbt.go.id")
    assert r.status_code == 422
    assert r.json()["kolom"]["emailNotifikasi"] == "Ini sama dengan email kantor. Isi email pribadi, atau kosongkan."
    r = _atur(klien, token_admin, id_, "bukan-email")
    assert r.json()["kolom"]["emailNotifikasi"] == "Format email belum benar, misalnya nama.anda@gmail.com."
    # Alamat sama dengan yang tersimpan: 200, tanpa riwayat baru.
    r = _atur(klien, token_admin, id_, "wahyu.contoh.pribadi@gmail.com")
    assert r.status_code == 200 and _riwayat(db)[1] == jumlah


def test_email_pengingat_akun_tidak_ada_404(klien, token_admin):
    r = _atur(klien, token_admin, 999, "")
    assert r.status_code == 404 and r.json()["kode"] == "TIDAK_DITEMUKAN"
