"""Pengirim Web Push: hasil terkirim, kedaluwarsa (404/410), atau gagal. pywebpush diganti tiruan."""
import json

import pytest
from pywebpush import WebPushException

from app import kirim_push as modul
from app.config import Pengaturan
from app.kirim_push import kirim_push
from app.models import LanggananPush

P = Pengaturan(_env_file=None, jwt_secret="r" * 40, vapid_publik="publik-contoh", vapid_privat="privat-contoh",
               vapid_kontak="mailto:it@contoh.id")
L = LanggananPush(akun_id=1, endpoint="https://push.contoh/abc", p256dh="p256dh-contoh", auth="auth-contoh")


class Jawaban:
    def __init__(self, status):
        self.status_code = status
        self.text = ""


def test_push_terkirim(monkeypatch):
    panggilan = {}

    def tiruan(**k):
        panggilan.update(k)

    monkeypatch.setattr(modul, "webpush", tiruan)
    assert kirim_push(L, "Pengingat 1 bulan", '"Jasa Contoh" habis 13 Desember 2026.', "/kontrak/7", P) == "terkirim"
    assert panggilan["subscription_info"] == {"endpoint": "https://push.contoh/abc", "keys": {"p256dh": "p256dh-contoh", "auth": "auth-contoh"}}
    assert json.loads(panggilan["data"]) == {"judul": "Pengingat 1 bulan", "isi": '"Jasa Contoh" habis 13 Desember 2026.', "url": "/kontrak/7"}
    assert panggilan["vapid_private_key"] == "privat-contoh" and panggilan["vapid_claims"] == {"sub": "mailto:it@contoh.id"}
    assert panggilan["timeout"] == 10 and panggilan["ttl"] == 86400


@pytest.mark.parametrize("status", [404, 410])
def test_push_kedaluwarsa(monkeypatch, status):
    def tiruan(**k):
        raise WebPushException("hilang", response=Jawaban(status))

    monkeypatch.setattr(modul, "webpush", tiruan)
    assert kirim_push(L, "J", "I", "/", P) == "kedaluwarsa"


def test_push_500_atau_jaringan_gagal(monkeypatch, caplog):
    def tiruan(**k):
        raise WebPushException("server", response=Jawaban(500))

    monkeypatch.setattr(modul, "webpush", tiruan)
    assert kirim_push(L, "J", "I", "/", P) == "gagal"

    def putus(**k):
        raise ConnectionError("putus")

    monkeypatch.setattr(modul, "webpush", putus)
    assert kirim_push(L, "J", "I", "/", P) == "gagal"
    assert "privat-contoh" not in caplog.text
