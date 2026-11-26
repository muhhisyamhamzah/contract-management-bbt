"""Uji untuk temuan tinjauan akhir fase 3A (ditulis gagal dulu, lalu diperbaiki)."""
import json
import threading
from datetime import timedelta

from fastapi.testclient import TestClient
from sqlalchemy import func, select

from tests.conftest import isi_folder
from tests.pembantu_kontrak import ISIAN, buat_kontrak, kirim_kontrak


def _klien_tanpa_raise():
    from app.main import app

    return TestClient(app, raise_server_exceptions=False)


# Temuan 1: unggahan chunked (tanpa Content-Length) juga dibatasi.
def test_unggahan_chunked_lebih_dari_batas_ditolak_413(klien, monkeypatch):
    from app.config import pengaturan

    monkeypatch.setattr(pengaturan, "maks_ukuran_berkas_mb", 1)

    # Multipart tanpa Content-Length (generator = chunked), tanpa token: harus dihentikan saat dibaca.
    def potongan():
        yield b'--b\r\nContent-Disposition: form-data; name="filePks"; filename="a.pdf"\r\nContent-Type: application/pdf\r\n\r\n'
        for _ in range(3):
            yield b"x" * (1024 * 1024)
        yield b"\r\n--b--\r\n"

    r = klien.post(
        "/api/kontrak",
        content=potongan(),
        headers={"Content-Type": "multipart/form-data; boundary=b", "Origin": "http://localhost:5173"},
    )
    assert "content-length" not in r.request.headers
    assert r.status_code == 413 and r.json()["kode"] == "BERKAS_TERLALU_BESAR"
    assert r.headers["access-control-allow-origin"] == "http://localhost:5173"


# Temuan 2: tanggal dokumen PKS awal = tanggal PKS; tanggal adendum tidak boleh mundur atau di masa depan.
def test_pks_awal_bertanggal_tanggal_pks(klien, token_wahyu, folder_berkas):
    k = buat_kontrak(klien, token_wahyu)
    assert k["dokumen"][0]["tanggal"] == ISIAN["tanggalPks"]


def _adendum(klien, token, id, tanggal, revisi=1):
    data = {"revisi": revisi, "tanggalAdendum": tanggal, "tanggalBerakhir": "2027-12-31", "nilai": 180000000}
    return klien.post(
        f"/api/kontrak/{id}/adendum",
        data={"data": json.dumps(data)},
        files={"file": ("Adendum Contoh.pdf", b"%PDF adendum", "application/pdf")},
        headers=token,
    )


def test_adendum_bertanggal_sebelum_hari_unggah_tetap_setelah_pks(klien, token_wahyu, folder_berkas):
    k = buat_kontrak(klien, token_wahyu)
    r = _adendum(klien, token_wahyu, k["id"], "2026-03-15")
    assert r.status_code == 200, r.text
    assert [d["jenis"] for d in r.json()["dokumen"]] == ["PKS utama", "Adendum"]


def test_adendum_sebelum_dokumen_terakhir_422(klien, token_wahyu, folder_berkas):
    k = buat_kontrak(klien, token_wahyu)
    r = _adendum(klien, token_wahyu, k["id"], "2026-01-09")
    assert r.status_code == 422
    assert r.json()["kolom"]["tanggalAdendum"] == (
        "Tanggal adendum tidak boleh sebelum PKS atau adendum terakhir (10 Jan 2026)."
    )
    assert len(isi_folder(folder_berkas)) == 1


def test_adendum_di_masa_depan_422(klien, token_wahyu, folder_berkas):
    from app.format import hari_ini

    k = buat_kontrak(klien, token_wahyu)
    r = _adendum(klien, token_wahyu, k["id"], (hari_ini() + timedelta(days=1)).isoformat())
    assert r.status_code == 422
    assert r.json()["kolom"]["tanggalAdendum"] == "Tanggal adendum tidak boleh setelah hari ini."


# Temuan 3: klaim yang tertinggal "berjalan" (server mati) diambil alih setelah beberapa menit.
def test_klaim_berjalan_yang_basi_diambil_alih(klien, token_wahyu, db, folder_berkas):
    from app.idempotensi import BASI_MENIT, hash_permintaan
    from app.models import Akun, KunciIdempotensi

    akun = db.scalars(select(Akun)).first()
    hash_ = hash_permintaan("POST", "/api/kontrak", json.dumps(ISIAN), __import__("hashlib").sha256(b"%PDF-1.4 contoh").hexdigest())
    db.add(KunciIdempotensi(akun_id=akun.id, kunci="tertinggal", hash_permintaan=hash_, keadaan="berjalan"))
    db.commit()
    db.execute(
        __import__("sqlalchemy").text(
            "UPDATE kunci_idempotensi SET dibuat_pada = now() - make_interval(mins => :m) WHERE kunci = 'tertinggal'"
        ),
        {"m": BASI_MENIT + 1},
    )
    db.commit()
    r = kirim_kontrak(klien, token_wahyu, kunci="tertinggal")
    assert r.status_code == 201, r.text


def test_klaim_berjalan_yang_masih_baru_tetap_409(klien, token_wahyu, db, folder_berkas):
    from app.models import Akun, KunciIdempotensi

    akun = db.scalars(select(Akun)).first()
    db.add(KunciIdempotensi(akun_id=akun.id, kunci="baru", hash_permintaan="0" * 64, keadaan="berjalan"))
    db.commit()
    r = kirim_kontrak(klien, token_wahyu, kunci="baru")
    assert r.status_code in (409, 422)


def test_lepas_yang_gagal_tidak_menutupi_galat_asli(monkeypatch):
    import pytest

    from app import idempotensi

    def rusak(*_):
        raise ConnectionError("database tidak terjangkau")

    monkeypatch.setattr(idempotensi, "lepas", rusak)
    with pytest.raises(ValueError, match="galat asli"):
        with idempotensi.dijaga(1, "k"):
            raise ValueError("galat asli")


# Temuan 4: file yang gagal ditulis setengah jalan tidak tertinggal.
def test_tulis_berkas_gagal_tidak_meninggalkan_sisa(folder_berkas, monkeypatch):
    import io
    import shutil

    import pytest

    from app import berkas

    def setengah(sumber, tujuan, *_):
        tujuan.write(b"sebagian")
        raise OSError("disk penuh")

    monkeypatch.setattr(shutil, "copyfileobj", setengah)
    with pytest.raises(OSError):
        berkas.simpan_berkas(berkas.buat_kunci(1), io.BytesIO(b"isi"))
    assert isi_folder(folder_berkas) == []


# Temuan 5: tanda berisi huruf non-ASCII ditolak 403, bukan 500.
def test_tanda_non_ascii_403(folder_berkas):
    r = _klien_tanpa_raise().get("/api/berkas/1", params={"sampai": 9999999999, "unduh": 0, "tanda": "é"})
    assert r.status_code == 403 and r.json()["kode"] == "TAUTAN_TIDAK_BERLAKU"


# Temuan 6: PDF yang tampil langsung tidak diberi CSP sandbox (penampil PDF Chrome menolaknya).
def test_pdf_inline_tanpa_csp_sandbox_lampiran_tetap_sandbox(klien, token_wahyu, folder_berkas):
    k = buat_kontrak(klien, token_wahyu)
    did = k["dokumen"][0]["id"]
    url = klien.get(f"/api/dokumen/{did}/tautan", headers=token_wahyu).json()["url"]
    r = klien.get(url)
    assert r.headers["content-disposition"].startswith("inline") and "content-security-policy" not in r.headers
    assert r.headers["x-content-type-options"] == "nosniff"
    unduh = klien.get(f"/api/dokumen/{did}/tautan", params={"unduh": "true"}, headers=token_wahyu).json()["url"]
    assert klien.get(unduh).headers["content-security-policy"] == "sandbox"


# Temuan 7: penjaga file yatim di rute yang menulis file setelah mengunci kontrak.
def _gagalkan_riwayat(monkeypatch):
    from app.routers import kontrak as rute

    def rusak(*_, **__):
        raise RuntimeError("database putus")

    monkeypatch.setattr(rute, "catat_riwayat", rusak)


def test_ganti_pks_gagal_tidak_meninggalkan_berkas(klien, token_wahyu, db, folder_berkas, monkeypatch):
    from app.models import Dokumen

    k = buat_kontrak(klien, token_wahyu)
    _gagalkan_riwayat(monkeypatch)
    r = _klien_tanpa_raise().post(
        f"/api/kontrak/{k['id']}/pks",
        data={"data": json.dumps({"revisi": 1})},
        files={"filePks": ("PKS Baru.pdf", b"%PDF baru", "application/pdf")},
        headers=token_wahyu,
    )
    assert r.status_code == 500
    db.expire_all()
    assert db.scalar(select(func.count()).select_from(Dokumen)) == 1 and len(isi_folder(folder_berkas)) == 1


def test_unggah_dokumen_gagal_tidak_meninggalkan_berkas(klien, token_wahyu, db, folder_berkas, monkeypatch):
    from app.models import Dokumen

    k = buat_kontrak(klien, token_wahyu)
    _gagalkan_riwayat(monkeypatch)
    r = _klien_tanpa_raise().post(
        f"/api/kontrak/{k['id']}/dokumen",
        data={"jenis": "BAST"},
        files={"file": ("BAST.pdf", b"%PDF bast", "application/pdf")},
        headers=token_wahyu,
    )
    assert r.status_code == 500
    db.expire_all()
    assert db.scalar(select(func.count()).select_from(Dokumen)) == 1 and len(isi_folder(folder_berkas)) == 1


def test_adendum_gagal_tidak_meninggalkan_berkas(klien, token_wahyu, db, folder_berkas, monkeypatch):
    from app.models import Dokumen

    k = buat_kontrak(klien, token_wahyu)
    _gagalkan_riwayat(monkeypatch)
    r = _adendum(_klien_tanpa_raise(), token_wahyu, k["id"], ISIAN["tanggalPks"])
    assert r.status_code == 500
    db.expire_all()
    assert db.scalar(select(func.count()).select_from(Dokumen)) == 1 and len(isi_folder(folder_berkas)) == 1


def test_nomor_pks_bentrok_bersamaan_satu_409(token_wahyu, db, folder_berkas):
    from app.main import app
    from app.models import Kontrak

    hasil: list = []
    pagar = threading.Barrier(2)

    def kirim(nama):
        k = TestClient(app)
        pagar.wait()
        hasil.append(kirim_kontrak(k, token_wahyu, {**ISIAN, "nama": nama}))

    utas = [threading.Thread(target=kirim, args=(n,)) for n in ("Kontrak Contoh A", "Kontrak Contoh B")]
    for u in utas:
        u.start()
    for u in utas:
        u.join()
    assert sorted(r.status_code for r in hasil) == [201, 409]
    assert next(r for r in hasil if r.status_code == 409).json()["kode"] == "NOMOR_PKS_DIPAKAI"
    db.expire_all()
    assert db.scalar(select(func.count()).select_from(Kontrak)) == 1 and len(isi_folder(folder_berkas)) == 1
