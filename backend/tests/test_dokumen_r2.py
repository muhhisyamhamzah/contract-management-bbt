"""Router dokumen dan kontrak dengan penyimpanan selain disk (R2), memakai PenyimpananMemori."""
import pytest
from sqlalchemy import func, select

from app import berkas
from app.galat import GalatApi
from app.models import Dokumen, Kontrak
from tests.pembantu_berkas import PenyimpananMemori
from tests.pembantu_kontrak import buat_kontrak, kirim_kontrak


@pytest.fixture
def memori(monkeypatch):
    m = PenyimpananMemori()
    monkeypatch.setattr(berkas, "penyimpanan", m)
    return m


def test_unggah_menyimpan_ke_penyimpanan_dengan_jenis_isi(klien, token_wahyu, memori):
    buat_kontrak(klien, token_wahyu)
    (kunci,) = memori.isi
    assert memori.isi[kunci] == b"%PDF-1.4 contoh" and memori.tipe[kunci] == "application/pdf"


def test_tautan_memakai_tautan_langsung_r2(klien, token_wahyu, memori):
    k = buat_kontrak(klien, token_wahyu)
    r = klien.get(f"/api/dokumen/{k['dokumen'][0]['id']}/tautan?unduh=true", headers=token_wahyu)
    assert r.status_code == 200, r.text
    assert r.json()["url"].startswith("https://r2.contoh/kontrak/") and r.json()["url"].endswith("unduh=1&detik=600")
    assert r.json()["berlakuSampai"].endswith("+07:00")


def test_penyimpanan_gagal_503_tanpa_kontrak_tersimpan(klien, token_wahyu, memori, db):
    memori.gagal_simpan = GalatApi(503, "PENYIMPANAN_GAGAL", "File belum bisa disimpan ke penyimpanan. Coba lagi sebentar lagi.")
    r = kirim_kontrak(klien, token_wahyu)
    assert r.status_code == 503 and r.json()["kode"] == "PENYIMPANAN_GAGAL"
    assert db.scalar(select(func.count()).select_from(Kontrak)) == 0
    assert db.scalar(select(func.count()).select_from(Dokumen)) == 0


def test_transaksi_gagal_setelah_simpan_menghapus_objek(token_wahyu, memori, monkeypatch):
    from fastapi.testclient import TestClient

    from app.main import app
    from app.routers import kontrak as rute

    def rusak(*_, **__):
        raise RuntimeError("database putus")

    monkeypatch.setattr(rute, "catat_riwayat", rusak)  # gagal setelah file sudah disimpan
    r = kirim_kontrak(TestClient(app, raise_server_exceptions=False), token_wahyu)
    assert r.status_code == 500
    assert len(memori.dihapus) == 1 and memori.isi == {}


def test_ambil_berkas_lewat_backend_404_di_mode_r2(klien, token_wahyu, memori):
    from app.routers.dokumen import sekarang_detik

    k = buat_kontrak(klien, token_wahyu)
    d = int(k["dokumen"][0]["id"])
    sampai = sekarang_detik() + 60
    r = klien.get(f"/api/berkas/{d}", params={"sampai": sampai, "unduh": 0, "tanda": berkas.tanda_tangan(d, sampai, False)})
    assert r.status_code == 404
