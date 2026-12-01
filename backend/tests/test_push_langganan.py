"""API langganan Web Push (rancangan bagian 4)."""
import pytest
from sqlalchemy import select

from app.config import pengaturan
from app.models import LanggananPush

LANGGANAN = {"endpoint": "https://push.contoh/abc", "keys": {"p256dh": "p256dh-contoh", "auth": "auth-contoh"}}


@pytest.fixture
def vapid(monkeypatch):
    monkeypatch.setattr(pengaturan, "vapid_publik", "publik-contoh")
    monkeypatch.setattr(pengaturan, "vapid_privat", "privat-contoh")
    monkeypatch.setattr(pengaturan, "vapid_kontak", "mailto:it@contoh.id")


def _langganan(db):
    db.expire_all()
    return db.scalars(select(LanggananPush)).all()


def test_kunci_publik_null_kalau_vapid_kosong(klien, token_wahyu, monkeypatch):
    monkeypatch.setattr(pengaturan, "vapid_publik", "")
    r = klien.get("/api/push/kunci-publik", headers=token_wahyu)
    assert r.status_code == 200 and r.json() == {"kunci": None}


def test_kunci_publik_terisi(klien, token_wahyu, vapid):
    assert klien.get("/api/push/kunci-publik", headers=token_wahyu).json() == {"kunci": "publik-contoh"}


def test_langganan_disimpan_lalu_dihapus(klien, token_wahyu, db):
    r = klien.post("/api/push/langganan", json=LANGGANAN, headers=token_wahyu)
    assert r.status_code == 204, r.text
    (l,) = _langganan(db)
    assert (l.endpoint, l.p256dh, l.auth) == ("https://push.contoh/abc", "p256dh-contoh", "auth-contoh")
    r = klien.request("DELETE", "/api/push/langganan", json={"endpoint": LANGGANAN["endpoint"]}, headers=token_wahyu)
    assert r.status_code == 204
    assert _langganan(db) == []
    # Sudah tidak ada: tetap 204.
    r = klien.request("DELETE", "/api/push/langganan", json={"endpoint": LANGGANAN["endpoint"]}, headers=token_wahyu)
    assert r.status_code == 204


def test_endpoint_sama_dipindah_ke_akun_yang_masuk(klien, token_wahyu, token_admin, db):
    klien.post("/api/push/langganan", json=LANGGANAN, headers=token_wahyu)
    baru = {**LANGGANAN, "keys": {"p256dh": "p256dh-baru", "auth": "auth-baru"}}
    assert klien.post("/api/push/langganan", json=baru, headers=token_admin).status_code == 204
    (l,) = _langganan(db)
    from app.models import Akun

    assert db.get(Akun, l.akun_id).peran == "admin" and l.p256dh == "p256dh-baru"


def test_hapus_langganan_akun_lain_tidak_berpengaruh(klien, token_wahyu, token_admin, db):
    klien.post("/api/push/langganan", json=LANGGANAN, headers=token_wahyu)
    r = klien.request("DELETE", "/api/push/langganan", json={"endpoint": LANGGANAN["endpoint"]}, headers=token_admin)
    assert r.status_code == 204
    assert len(_langganan(db)) == 1


def test_endpoint_bukan_https_422(klien, token_wahyu):
    r = klien.post("/api/push/langganan", json={**LANGGANAN, "endpoint": "http://push.contoh/abc"}, headers=token_wahyu)
    assert r.status_code == 422 and "endpoint" in r.json()["kolom"]


def test_perlu_masuk(klien):
    assert klien.get("/api/push/kunci-publik").status_code == 401
    assert klien.post("/api/push/langganan", json=LANGGANAN).status_code == 401
