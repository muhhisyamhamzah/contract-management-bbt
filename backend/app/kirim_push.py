"""Pengiriman Web Push satu pesan ke satu langganan browser (pywebpush, diizinkan Hisyam 1 Des 2026).

Isi pesan {judul, isi, url} dibaca public/sw.js di website. Langganan yang dijawab 404/410 oleh layanan push
sudah tidak berlaku (izin dicabut, browser dihapus) dan harus dihapus pemanggil.
"""
import json
import logging
from typing import Literal

from pywebpush import WebPushException, webpush

from app.config import Pengaturan, pengaturan
from app.models import LanggananPush

log = logging.getLogger(__name__)

HasilPush = Literal["terkirim", "kedaluwarsa", "gagal"]

# Pesan disimpan layanan push paling lama sehari kalau perangkat sedang mati.
TTL_DETIK = 86400


def kirim_push(langganan: LanggananPush, judul: str, isi: str, url: str, p: Pengaturan = pengaturan) -> HasilPush:
    try:
        webpush(
            subscription_info={"endpoint": langganan.endpoint, "keys": {"p256dh": langganan.p256dh, "auth": langganan.auth}},
            data=json.dumps({"judul": judul, "isi": isi, "url": url}),
            vapid_private_key=p.vapid_privat,
            vapid_claims={"sub": p.vapid_kontak},
            timeout=10,
            ttl=TTL_DETIK,
        )
    except WebPushException as e:
        if e.status_code in (404, 410):
            return "kedaluwarsa"
        log.warning("Web Push ke langganan %s gagal (status %s).", langganan.id, e.status_code)
        return "gagal"
    except Exception as e:
        log.warning("Web Push ke langganan %s gagal (%s).", langganan.id, type(e).__name__)
        return "gagal"
    return "terkirim"
