"""Pengingat harian dijalankan backend sendiri, tanpa cron (Hisyam, 4 Des 2026).

Server kantor dipakai bersama Sismon, dan Sismon tidak memakai cron. Supaya tidak perlu meminta jadwal ke tim IT,
backend menjalankan kirim_pengingat.py sendiri pukul JAM_PENGINGAT (bawaan 08.30 WIB, jam masuk kantor), HANYA di
hari kerja Senin sampai Jumat. Pengingat yang jatuh di akhir pekan terkirim Senin pagi: tahapnya belum diklaim,
jadi ikut terkirim pada jalan berikutnya. [ASUMSI] Hari libur nasional belum dikecualikan.

- Hanya berjalan kalau PENGINGAT_OTOMATIS=true di backend/.env. Bawaannya mati, supaya backend di laptop tim
  (database Neon dipakai bersama) tidak ikut mengirim pengingat.
- Backend yang baru hidup SETELAH jam pengingat di hari kerja (misalnya di-restart sesudah update) langsung
  menyusulkan pengingat hari itu. Aman: tiap tahap diklaim sekali di tabel pengingat_terkirim, jadi tidak ada kiriman dobel,
  juga kalau backend dijalankan dengan beberapa worker.
- Backend yang hidup sebelum jam pengingat atau di akhir pekan menunggu sampai jam pengingat hari kerja berikutnya,
  supaya push tidak masuk tengah malam atau saat libur.
- Gagal sekali (database atau SMTP mati) dicatat di log, lalu dicoba lagi keesokan harinya.
- Cara manual tetap ada: .venv/bin/python kirim_pengingat.py
"""
import asyncio
import logging
from collections.abc import Awaitable, Callable
from datetime import datetime, time, timedelta

from app.config import ZONA

log = logging.getLogger("jadwal_pengingat")


# weekday(): Senin = 0 sampai Jumat = 4.
JUMAT = 4


def hari_kerja(t: datetime) -> bool:
    return t.weekday() <= JUMAT


def detik_sampai_berikutnya(sekarang: datetime, pukul: time) -> float:
    """Detik dari `sekarang` sampai `pukul` di hari kerja berikutnya. Tepat di jam itu dihitung ke hari berikutnya."""
    tujuan = sekarang.replace(hour=pukul.hour, minute=pukul.minute, second=0, microsecond=0)
    if tujuan <= sekarang:
        tujuan += timedelta(days=1)
    while not hari_kerja(tujuan):
        tujuan += timedelta(days=1)
    return (tujuan - sekarang).total_seconds()


def jalankan_sekali() -> None:
    """Satu kali kirim pengingat, sama dengan menjalankan kirim_pengingat.py."""
    from app.database import SesiLokal
    from app.format import hari_ini
    from kirim_pengingat import jalankan

    with SesiLokal() as db:
        lap = jalankan(db, hari_ini())
    log.info(
        "Pengingat %s: email %s, push %s, gagal %s, langganan kedaluwarsa dihapus %s.",
        hari_ini().isoformat(), lap.email, lap.push, lap.gagal, lap.langganan_dihapus,
    )


async def _sekali(kerja: Callable[[], None]) -> None:
    try:
        # Di thread lain: kirim email dan push menunggu jaringan, jangan sampai menahan permintaan API.
        await asyncio.to_thread(kerja)
    except Exception:
        log.exception("Pengingat harian gagal, dicoba lagi besok.")


async def putaran(
    pukul: time,
    kerja: Callable[[], None] = jalankan_sekali,
    tidur: Callable[[float], Awaitable[None]] = asyncio.sleep,
    sekarang: Callable[[], datetime] = lambda: datetime.now(ZONA),
) -> None:
    """Berjalan selama backend hidup. Dihentikan (cancel) saat backend dimatikan."""
    awal = sekarang()
    if hari_kerja(awal) and awal.time() >= pukul:
        await _sekali(kerja)
    while True:
        await tidur(detik_sampai_berikutnya(sekarang(), pukul))
        await _sekali(kerja)
