"""app/jadwal_pengingat.py: pengingat harian dijalankan backend sendiri, tanpa cron (Hisyam, 4 Des 2026).

Jam kantor 08.30, Senin sampai Jumat: pengingat dikirim 08.30 di hari kerja saja.
"""
import asyncio
from datetime import datetime, time

import pytest
from fastapi.testclient import TestClient

from app.config import ZONA, Pengaturan
from app.jadwal_pengingat import detik_sampai_berikutnya, putaran

PUKUL = time(8, 30)


# 3 Des 2026 Kamis, 4 Jumat, 5 Sabtu, 6 Minggu, 7 Senin.
def wib(tanggal: int, jam: int, menit: int = 0) -> datetime:
    return datetime(2026, 12, tanggal, jam, menit, tzinfo=ZONA)


def test_sebelum_jam_pengingat_menunggu_sampai_hari_ini():
    assert detik_sampai_berikutnya(wib(3, 8), PUKUL) == 30 * 60


def test_lewat_jam_pengingat_menunggu_sampai_besok():
    assert detik_sampai_berikutnya(wib(3, 9, 30), PUKUL) == 23 * 3600


def test_tepat_di_jam_pengingat_menunggu_sampai_besok():
    assert detik_sampai_berikutnya(wib(3, 8, 30), PUKUL) == 24 * 3600


def test_jumat_sore_menunggu_sampai_senin():
    assert detik_sampai_berikutnya(wib(4, 9), PUKUL) == (3 * 24 - 0.5) * 3600


def test_sabtu_menunggu_sampai_senin():
    assert detik_sampai_berikutnya(wib(5, 8), PUKUL) == (2 * 24 + 0.5) * 3600


class Berhenti(Exception):
    pass


def jalankan_putaran(mulai: datetime, jumlah_tidur: int, kerja_gagal: bool = False) -> tuple[list[str], list[float]]:
    """Menjalankan putaran dengan jam dan tidur tiruan sampai `jumlah_tidur` kali tidur."""
    catatan: list[str] = []
    tidur_tercatat: list[float] = []
    jam_tiruan = [mulai]

    def kerja():
        catatan.append(jam_tiruan[0].strftime("%d %H:%M"))
        if kerja_gagal:
            raise RuntimeError("database mati")

    async def tidur(detik: float):
        tidur_tercatat.append(detik)
        if len(tidur_tercatat) > jumlah_tidur:
            raise Berhenti
        jam_tiruan[0] = jam_tiruan[0].fromtimestamp(jam_tiruan[0].timestamp() + detik, ZONA)

    with pytest.raises(Berhenti):
        asyncio.run(putaran(PUKUL, kerja=kerja, tidur=tidur, sekarang=lambda: jam_tiruan[0]))
    return catatan, tidur_tercatat


def test_hidup_pagi_buta_tidak_langsung_mengirim():
    # Backend dinyalakan Kamis 03.00: pengingat baru dikirim 08.30, lalu hari kerja berikutnya (Jumat, Senin).
    catatan, _ = jalankan_putaran(wib(3, 3), jumlah_tidur=3)
    assert catatan == ["03 08:30", "04 08:30", "07 08:30"]


def test_hidup_setelah_jam_pengingat_langsung_menyusul():
    # Backend di-restart Kamis 10.00 (misalnya sesudah update): pengingat hari ini disusulkan sekarang.
    # Aman karena tiap tahap diklaim sekali di pengingat_terkirim, jadi tidak terkirim dobel.
    catatan, _ = jalankan_putaran(wib(3, 10), jumlah_tidur=1)
    assert catatan == ["03 10:00", "04 08:30"]


def test_hidup_di_akhir_pekan_tidak_menyusul():
    # Backend di-restart Sabtu siang: tidak mengirim apa pun sampai Senin 08.30.
    catatan, _ = jalankan_putaran(wib(5, 13), jumlah_tidur=1)
    assert catatan == ["07 08:30"]


def test_gagal_sekali_tidak_menghentikan_jadwal():
    catatan, _ = jalankan_putaran(wib(3, 10), jumlah_tidur=2, kerja_gagal=True)
    assert len(catatan) == 3


def test_bawaan_mati_dan_jam_0830(monkeypatch):
    # Mati di laptop tim (database Neon dipakai bersama); dinyalakan hanya di .env server.
    monkeypatch.delenv("PENGINGAT_OTOMATIS", raising=False)
    monkeypatch.delenv("JAM_PENGINGAT", raising=False)
    p = Pengaturan(_env_file=None)
    assert p.pengingat_otomatis is False
    assert p.jam_pengingat == PUKUL


def test_jam_pengingat_bisa_diatur_dan_salah_ditolak(monkeypatch):
    monkeypatch.setenv("JAM_PENGINGAT", "07:45")
    assert Pengaturan(_env_file=None).jam_pengingat == time(7, 45)
    monkeypatch.setenv("JAM_PENGINGAT", "24:00")
    with pytest.raises(ValueError):
        Pengaturan(_env_file=None)


def test_mati_tidak_memulai_jadwal(monkeypatch):
    import app.main as utama

    dimulai = []
    monkeypatch.setattr(utama.pengaturan, "pengingat_otomatis", False)
    monkeypatch.setattr(utama, "putaran", lambda *a, **k: dimulai.append(1))
    with TestClient(utama.app):
        pass
    assert dimulai == []


def test_hidup_memulai_lalu_menghentikan_jadwal(monkeypatch):
    import app.main as utama

    status = {}

    async def putaran_tiruan(jam):
        status["jam"] = jam
        try:
            await asyncio.sleep(3600)
        except asyncio.CancelledError:
            status["dihentikan"] = True
            raise

    monkeypatch.setattr(utama.pengaturan, "pengingat_otomatis", True)
    monkeypatch.setattr(utama, "putaran", putaran_tiruan)
    with TestClient(utama.app):
        pass
    assert status == {"jam": PUKUL, "dihentikan": True}


# --- Log pengingat terlihat di journalctl (temuan cek server 8 Des 2026) ---
# Tanpa pengaturan log, Python membuang pesan tingkat INFO: baris "Pengingat <tanggal>: …" dan email mode log tidak
# pernah muncul di `journalctl -u kontrak`. Dijalankan di proses terpisah supaya pengaturan log pytest tidak ikut.
SKRIP_LOG = """
import logging
import app.main, app.main  # impor dua kali: handler tidak boleh dobel
logging.getLogger("jadwal_pengingat").info("PENGINGAT-UJI")
logging.getLogger("app.kirim_email").info("EMAIL-UJI")
logging.getLogger("galat").info("GALAT-UJI")
logging.getLogger("httpx").info("PIHAK-KETIGA-UJI")
"""


def test_log_info_aplikasi_muncul_tapi_pihak_ketiga_tidak():
    import subprocess
    import sys
    from pathlib import Path

    hasil = subprocess.run(
        [sys.executable, "-c", SKRIP_LOG], capture_output=True, text=True, timeout=60,
        cwd=Path(__file__).resolve().parents[1],
    )
    keluaran = hasil.stdout + hasil.stderr
    assert hasil.returncode == 0, keluaran
    for teks in ("PENGINGAT-UJI", "EMAIL-UJI", "GALAT-UJI"):
        assert keluaran.count(teks) == 1, (teks, keluaran)
    assert "PIHAK-KETIGA-UJI" not in keluaran
