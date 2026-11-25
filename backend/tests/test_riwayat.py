from tests.conftest import SANDI_CONTOH
from tests.pembantu_kontrak import buat_kontrak


def _isi(db, akun, jumlah, aksi="ubah", kontrak_id=None):
    from app.models import Riwayat

    for i in range(jumlah):
        db.add(Riwayat(oleh_id=akun.id, oleh_nama=akun.nama, aksi=aksi, rincian=f"Catatan contoh {i}", kontrak_id=kontrak_id))
    db.commit()


def _akun(db):
    from sqlalchemy import select

    from app.models import Akun

    return db.scalars(select(Akun)).first()


def test_urut_terbaru_dulu_dengan_kursor(klien, token_wahyu, db):
    _isi(db, _akun(db), 25)
    h1 = klien.get("/api/riwayat", headers=token_wahyu).json()
    ids = [int(c["id"]) for c in h1["data"]]
    assert len(ids) == 20 and ids == sorted(ids, reverse=True)
    assert h1["berikutnya"] == str(ids[-1])
    h2 = klien.get("/api/riwayat", params={"sebelum": h1["berikutnya"]}, headers=token_wahyu).json()
    assert len(h2["data"]) == 5 and h2["berikutnya"] is None
    assert int(h2["data"][0]["id"]) < ids[-1]


def test_batas_halaman(klien, token_wahyu, db):
    _isi(db, _akun(db), 3)
    h = klien.get("/api/riwayat", params={"batas": 3}, headers=token_wahyu).json()
    assert len(h["data"]) == 3 and h["berikutnya"] is None


def test_saring_per_kontrak(klien, token_wahyu, db, folder_berkas):
    a = buat_kontrak(klien, token_wahyu)
    buat_kontrak(klien, token_wahyu, nomorPks="002/CONTOH", nama="Kontrak Contoh Dua")
    h = klien.get("/api/riwayat", params={"kontrakId": a["id"]}, headers=token_wahyu).json()
    assert [c["rincian"] for c in h["data"]] == ['Menambah kontrak "Jasa Contoh Kebersihan"']


def test_pengguna_tidak_melihat_riwayat_akun(klien, token_wahyu, db):
    _isi(db, _akun(db), 2, aksi="akun")
    _isi(db, _akun(db), 1, aksi="ubah")
    h = klien.get("/api/riwayat", headers=token_wahyu).json()
    assert [c["aksi"] for c in h["data"]] == ["ubah"]


def test_admin_melihat_riwayat_akun(klien, buat_akun, db):
    admin = buat_akun(email="admin.contoh@bbt.go.id", nama="Admin Contoh", peran="admin")
    _isi(db, admin, 2, aksi="akun")
    t = klien.post("/api/auth/masuk", json={"email": "admin.contoh@bbt.go.id", "sandi": SANDI_CONTOH}).json()["token"]
    h = klien.get("/api/riwayat", headers={"Authorization": f"Bearer {t}"}).json()
    assert [c["aksi"] for c in h["data"]] == ["akun", "akun"]


def test_bentuk_catatan(klien, token_wahyu, db, folder_berkas):
    from app.models import Riwayat

    k = buat_kontrak(klien, token_wahyu)
    db.add(Riwayat(oleh_id=None, oleh_nama="Akun Contoh Terhapus", aksi="ubah", rincian="Tanpa kontrak", kontrak_id=None))
    db.commit()
    terbaru, tambah = klien.get("/api/riwayat", headers=token_wahyu).json()["data"]
    assert terbaru["oleh"] == "Akun Contoh Terhapus" and "kontrakId" not in terbaru
    assert terbaru["waktu"].endswith("+07:00")
    assert tambah == {
        "id": tambah["id"],
        "waktu": tambah["waktu"],
        "oleh": "Wahyu Contoh",
        "aksi": "tambah",
        "rincian": 'Menambah kontrak "Jasa Contoh Kebersihan"',
        "kontrakId": k["id"],
    }


def test_batas_di_luar_rentang_422(klien, token_wahyu):
    for batas in (0, 101):
        assert klien.get("/api/riwayat", params={"batas": batas}, headers=token_wahyu).status_code == 422


def test_tanpa_token_401(klien):
    assert klien.get("/api/riwayat").status_code == 401
