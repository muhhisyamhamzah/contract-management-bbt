"""Fase 5: reset sandi, nonaktifkan, aktifkan, dan hapus akun (admin)."""
import pytest
from sqlalchemy import select

from app.galat import GalatApi
from tests.conftest import SANDI_CONTOH


def _riwayat_terakhir(db):
    from app.models import Riwayat

    db.expire_all()
    return db.scalars(select(Riwayat).order_by(Riwayat.id.desc())).first()


def _wahyu_id(klien, token_admin):
    return next(a["id"] for a in klien.get("/api/akun", headers=token_admin).json() if a["email"] == "wahyu.contoh@bbt.go.id")


def _nonaktifkan(klien, token, id_, alasan="Cuti panjang", keterangan=""):
    return klien.post(f"/api/akun/{id_}/nonaktifkan", json={"alasan": alasan, "keterangan": keterangan}, headers=token)


def test_reset_sandi_membatalkan_sesi_lama(klien, token_admin, token_wahyu, db):
    id_ = _wahyu_id(klien, token_admin)
    r = klien.post(f"/api/akun/{id_}/reset-sandi", headers=token_admin)
    assert r.status_code == 200 and len(r.json()["sandiSementara"]) == 10
    assert klien.get("/api/kontrak", headers=token_wahyu).status_code == 401
    masuk = klien.post("/api/auth/masuk", json={"email": "wahyu.contoh@bbt.go.id", "sandi": r.json()["sandiSementara"]})
    assert masuk.status_code == 200
    c = _riwayat_terakhir(db)
    assert (c.aksi, c.rincian) == ("akun", "Mereset kata sandi Wahyu Contoh")
    assert r.json()["sandiSementara"] not in c.rincian


def test_nonaktifkan_wajib_alasan_dari_daftar(klien, token_admin, token_wahyu):
    r = _nonaktifkan(klien, token_admin, _wahyu_id(klien, token_admin), alasan="Bosan")
    assert r.status_code == 422 and r.json()["kolom"]["alasan"] == "Pilih alasan dari daftar."


def test_nonaktifkan_mencatat_alasan_dan_menutup_sesi(klien, token_admin, token_wahyu, db):
    id_ = _wahyu_id(klien, token_admin)
    r = _nonaktifkan(klien, token_admin, id_, keterangan="  Contoh cuti 3 bulan ")
    assert r.status_code == 200, r.text
    a = r.json()
    assert a["aktif"] is False and a["nonaktif"]["alasan"] == "Cuti panjang"
    assert a["nonaktif"]["keterangan"] == "Contoh cuti 3 bulan" and a["nonaktif"]["oleh"] == "Admin Contoh"
    assert a["nonaktif"]["waktu"].endswith("+07:00")
    assert klien.get("/api/kontrak", headers=token_wahyu).status_code == 401
    assert _riwayat_terakhir(db).rincian == "Menonaktifkan akun Wahyu Contoh. Alasan: Cuti panjang (Contoh cuti 3 bulan)"
    r = _nonaktifkan(klien, token_admin, id_)
    assert r.status_code == 409 and r.json()["kode"] == "SUDAH_NONAKTIF"


def test_nonaktifkan_tanpa_keterangan(klien, token_admin, token_wahyu, db):
    r = _nonaktifkan(klien, token_admin, _wahyu_id(klien, token_admin), alasan="Lainnya")
    assert r.status_code == 200 and r.json()["nonaktif"]["keterangan"] == ""
    assert _riwayat_terakhir(db).rincian == "Menonaktifkan akun Wahyu Contoh. Alasan: Lainnya"


def test_aktifkan_mengosongkan_catatan_nonaktif(klien, token_admin, token_wahyu, db):
    id_ = _wahyu_id(klien, token_admin)
    _nonaktifkan(klien, token_admin, id_)
    r = klien.post(f"/api/akun/{id_}/aktifkan", headers=token_admin)
    assert r.status_code == 200 and r.json()["aktif"] is True and "nonaktif" not in r.json()
    assert _riwayat_terakhir(db).rincian == "Mengaktifkan akun Wahyu Contoh"
    assert klien.post("/api/auth/masuk", json={"email": "wahyu.contoh@bbt.go.id", "sandi": SANDI_CONTOH}).status_code == 200
    r = klien.post(f"/api/akun/{id_}/aktifkan", headers=token_admin)
    assert r.status_code == 409 and r.json()["kode"] == "SUDAH_AKTIF"


def test_hapus_hanya_akun_nonaktif(klien, token_admin, token_wahyu, db):
    from app.models import Riwayat

    id_ = _wahyu_id(klien, token_admin)
    # Wahyu mengubah profilnya dulu, supaya ada riwayat atas namanya.
    klien.patch("/api/auth/saya", json={"jabatan": "Tim Contoh Baru"}, headers=token_wahyu)
    r = klien.delete(f"/api/akun/{id_}", headers=token_admin)
    assert r.status_code == 409 and r.json()["kode"] == "AKUN_MASIH_AKTIF"
    _nonaktifkan(klien, token_admin, id_, alasan="Lainnya")
    assert klien.delete(f"/api/akun/{id_}", headers=token_admin).status_code == 204
    assert _riwayat_terakhir(db).rincian == "Menghapus akun Wahyu Contoh (wahyu.contoh@bbt.go.id). Alasan nonaktif: Lainnya."
    assert klien.delete(f"/api/akun/{id_}", headers=token_admin).status_code == 204  # aman diulang
    lama = db.scalars(select(Riwayat).where(Riwayat.oleh_nama == "Wahyu Contoh")).all()
    assert lama and all(r.oleh_id is None for r in lama)
    assert all(a["email"] != "wahyu.contoh@bbt.go.id" for a in klien.get("/api/akun", headers=token_admin).json())


def test_tidak_bisa_mengubah_akun_sendiri(klien, token_admin):
    id_ = klien.get("/api/akun", headers=token_admin).json()[0]["id"]
    for r in (
        _nonaktifkan(klien, token_admin, id_, alasan="Lainnya"),
        klien.post(f"/api/akun/{id_}/reset-sandi", headers=token_admin),
        klien.delete(f"/api/akun/{id_}", headers=token_admin),
    ):
        assert r.status_code == 409 and r.json()["kode"] == "AKUN_SENDIRI"


def test_admin_lain_boleh_dinonaktifkan_kalau_masih_ada_admin(klien, token_admin, buat_akun):
    lain = buat_akun(nama="Admin Lain Contoh", email="admin.lain@bbt.go.id", peran="admin")
    assert _nonaktifkan(klien, token_admin, lain.id, alasan="Lainnya").status_code == 200


def test_penjaga_admin_tersisa_saat_pelaku_sudah_nonaktif(db, buat_akun):
    from app.aturan_akun import pastikan_admin_tersisa

    a = buat_akun(nama="Admin Satu Contoh", email="admin1.contoh@bbt.go.id", peran="admin")
    b = buat_akun(nama="Admin Dua Contoh", email="admin2.contoh@bbt.go.id", peran="admin")
    a.aktif = False
    db.commit()  # admin lain sudah dinonaktifkan oleh permintaan yang menang lebih dulu
    with pytest.raises(GalatApi) as e:
        pastikan_admin_tersisa(db, b)
    assert e.value.kode == "ADMIN_TERAKHIR" and e.value.status == 409


def test_akun_tidak_ada_404(klien, token_admin):
    for r in (
        klien.post("/api/akun/999/reset-sandi", headers=token_admin),
        klien.post("/api/akun/999/aktifkan", headers=token_admin),
        _nonaktifkan(klien, token_admin, 999),
    ):
        assert r.status_code == 404 and r.json()["kode"] == "TIDAK_DITEMUKAN"
    assert klien.delete("/api/akun/999", headers=token_admin).status_code == 204


def test_pengguna_biasa_tidak_bisa_mengubah_akun(klien, token_wahyu, token_admin):
    id_admin = klien.get("/api/akun", headers=token_admin).json()[0]["id"]
    for r in (
        klien.post(f"/api/akun/{id_admin}/reset-sandi", headers=token_wahyu),
        klien.delete(f"/api/akun/{id_admin}", headers=token_wahyu),
    ):
        assert r.status_code == 403 and r.json()["kode"] == "KHUSUS_ADMIN"
