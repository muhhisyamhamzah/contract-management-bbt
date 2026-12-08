"""Pengaturan log aplikasi, supaya pesan INFO terlihat di `journalctl -u kontrak` (temuan cek server 8 Des 2026).

Tanpa ini Python membuang pesan INFO: baris "Pengingat <tanggal>: …" (app/jadwal_pengingat.py) dan email mode log
(app/kirim_email.py) tidak pernah tercatat. Hanya logger aplikasi yang dinaikkan ke INFO; pustaka pihak ketiga
(httpx, pywebpush, dan lain-lain) tetap WARNING supaya log tidak penuh.
"""
import logging

LOGGER_APLIKASI = ("app", "galat", "jadwal_pengingat")


def atur_log() -> None:
    akar = logging.getLogger()
    if not any(getattr(h, "_catatan_kontrak", False) for h in akar.handlers):
        penangan = logging.StreamHandler()
        penangan.setLevel(logging.INFO)
        penangan.setFormatter(logging.Formatter("%(levelname)s:     %(name)s: %(message)s"))
        penangan._catatan_kontrak = True  # penanda supaya tidak dipasang dua kali
        akar.addHandler(penangan)
    for nama in LOGGER_APLIKASI:
        logging.getLogger(nama).setLevel(logging.INFO)
