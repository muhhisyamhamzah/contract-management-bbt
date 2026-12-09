"""Pengiriman email pengingat (rancangan bagian 6), dengan smtplib bawaan Python, tanpa library tambahan.

- EMAIL=log (bawaan): email hanya ditulis ke log server. Dipakai selama layanan email belum dipilih tim IT.
- EMAIL=smtp: dikirim lewat SMTP_HOST. Port 465 memakai SSL langsung; port lain memakai STARTTLS.
Galat apa pun menjadi GagalKirim, supaya kirim_pengingat.py bisa mencoba lagi besok.
"""
import logging
import smtplib
import ssl
from email.message import EmailMessage
from email.utils import formataddr
from pathlib import Path

from app.config import Pengaturan, pengaturan

log = logging.getLogger(__name__)

# Salinan kecil public/logo-bbt.png (240x96) untuk email HTML.
LOGO = Path(__file__).parent / "aset" / "logo-email.png"

NAMA_PENGIRIM = "Contract Management BBT"


class GagalKirim(Exception):
    """Email tidak terkirim. Pesannya tidak memuat sandi SMTP."""


def kirim_email(ke: str, subjek: str, isi: str, p: Pengaturan = pengaturan, *, html: str | None = None) -> None:
    """`html` diisi: dikirim sebagai versi tampilan, `isi` tetap ikut sebagai teks biasa (multipart/alternative)."""
    if p.email == "log":
        log.info("Email (mode log) ke %s: %s", ke, subjek)
        return
    pesan = EmailMessage()
    pesan["From"] = formataddr((NAMA_PENGIRIM, p.smtp_pengirim))
    pesan["To"] = ke
    pesan["Subject"] = subjek
    pesan.set_content(isi)
    if html:
        pesan.add_alternative(html, subtype="html")
        if "cid:logo-bbt" in html:
            # Logo ikut di dalam email, jadi tampil walau aplikasi email memblokir gambar dari internet.
            pesan.get_payload()[1].add_related(LOGO.read_bytes(), "image", "png", cid="<logo-bbt>")
    # Sertifikat server SMTP wajib diperiksa. Bawaan smtplib TIDAK memeriksanya, sehingga sandi SMTP bisa dicuri
    # siapa pun yang menyamar sebagai server di jaringan.
    konteks = ssl.create_default_context()
    try:
        if p.smtp_port == 465:
            koneksi = smtplib.SMTP_SSL(p.smtp_host, p.smtp_port, timeout=20, context=konteks)
        else:
            koneksi = smtplib.SMTP(p.smtp_host, p.smtp_port, timeout=20)
        with koneksi as smtp:
            if p.smtp_port != 465:
                smtp.starttls(context=konteks)
            if p.smtp_user:
                smtp.login(p.smtp_user, p.smtp_sandi)
            smtp.send_message(pesan)
    except Exception as e:
        # Hanya nama jenis galat dan alamat tujuan; jangan ikutkan isi galat yang bisa memuat data login.
        raise GagalKirim(f"Email ke {ke} gagal dikirim ({type(e).__name__}).") from None
