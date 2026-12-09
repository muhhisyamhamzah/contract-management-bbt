"""Pengirim email pengingat: mode log (bawaan) dan SMTP, tanpa server sungguhan."""
import pytest

from app import kirim_email as modul
from app.config import Pengaturan
from app.kirim_email import GagalKirim, kirim_email

RAHASIA = "r" * 40


def _p(**ubah):
    isi = dict(email="smtp", smtp_host="smtp.contoh.id", smtp_port=587, smtp_user="pengirim@contoh.id",
               smtp_sandi="sandi-contoh-rahasia", smtp_pengirim="pengingat@contoh.id")
    isi.update(ubah)
    return Pengaturan(_env_file=None, jwt_secret=RAHASIA, **isi)


class SmtpTiruan:
    terakhir = None

    def __init__(self, host, port, timeout=None):
        self.alamat, self.urutan, self.pesan = (host, port, timeout), [], None
        SmtpTiruan.terakhir = self

    def __enter__(self):
        return self

    def __exit__(self, *_):
        return False

    def starttls(self, context=None):
        self.urutan.append("starttls")

    def login(self, user, sandi):
        self.urutan.append("login")

    def send_message(self, pesan):
        self.urutan.append("send_message")
        self.pesan = pesan


def test_mode_log_tidak_membuka_smtp(monkeypatch, caplog):
    def dilarang(*a, **k):
        raise AssertionError("SMTP tidak boleh dibuka di mode log")

    monkeypatch.setattr(modul.smtplib, "SMTP", dilarang)
    caplog.set_level("INFO")
    kirim_email("wahyu@contoh.id", "Pengingat kontrak: 1 kontrak perlu diurus", "Halo", _p(email="log"))
    assert "wahyu@contoh.id" in caplog.text and "Pengingat kontrak" in caplog.text


def test_mode_smtp_starttls_login_kirim(monkeypatch):
    monkeypatch.setattr(modul.smtplib, "SMTP", SmtpTiruan)
    kirim_email("wahyu@contoh.id", "Subjek contoh", "Isi contoh", _p())
    t = SmtpTiruan.terakhir
    assert t.alamat == ("smtp.contoh.id", 587, 20)
    assert t.urutan == ["starttls", "login", "send_message"]
    assert t.pesan["To"] == "wahyu@contoh.id" and t.pesan["Subject"] == "Subjek contoh"
    assert t.pesan["From"] == "Contract Management BBT <pengingat@contoh.id>"
    assert t.pesan.get_content().strip() == "Isi contoh"


def test_tanpa_user_tidak_login(monkeypatch):
    monkeypatch.setattr(modul.smtplib, "SMTP", SmtpTiruan)
    kirim_email("wahyu@contoh.id", "S", "I", _p(smtp_user="", smtp_sandi=""))
    assert SmtpTiruan.terakhir.urutan == ["starttls", "send_message"]


def test_smtp_mati_jadi_gagal_kirim_tanpa_sandi(monkeypatch):
    def mati(*a, **k):
        raise OSError("koneksi ditolak")

    monkeypatch.setattr(modul.smtplib, "SMTP", mati)
    with pytest.raises(GagalKirim) as e:
        kirim_email("wahyu@contoh.id", "S", "I", _p())
    assert "sandi-contoh-rahasia" not in str(e.value)


def test_tls_memeriksa_sertifikat_server(monkeypatch):
    import ssl

    konteks = {}

    class SmtpTls(SmtpTiruan):
        def starttls(self, context=None):
            konteks["starttls"] = context
            super().starttls(context)

    monkeypatch.setattr(modul.smtplib, "SMTP", SmtpTls)
    kirim_email("wahyu@contoh.id", "S", "I", _p())
    c = konteks["starttls"]
    assert c is not None and c.verify_mode == ssl.CERT_REQUIRED and c.check_hostname

    def ssl_tiruan(host, port, timeout=None, context=None):
        konteks["ssl"] = context
        return SmtpTiruan(host, port, timeout)

    monkeypatch.setattr(modul.smtplib, "SMTP_SSL", ssl_tiruan)
    kirim_email("wahyu@contoh.id", "S", "I", _p(smtp_port=465))
    assert konteks["ssl"].verify_mode == ssl.CERT_REQUIRED


def test_html_dikirim_bersama_teks_biasa(monkeypatch):
    # Teks biasa tetap ada untuk aplikasi email yang tidak menampilkan HTML.
    monkeypatch.setattr(modul.smtplib, "SMTP", SmtpTiruan)
    kirim_email("wahyu@contoh.id", "S", "Isi teks", _p(), html="<p>Isi HTML</p>")
    pesan = SmtpTiruan.terakhir.pesan
    assert pesan.get_content_type() == "multipart/alternative"
    bagian = {b.get_content_type(): b.get_content().strip() for b in pesan.iter_parts()}
    assert bagian == {"text/plain": "Isi teks", "text/html": "<p>Isi HTML</p>"}


def test_logo_dilampirkan_kalau_html_memakai_cid(monkeypatch):
    monkeypatch.setattr(modul.smtplib, "SMTP", SmtpTiruan)
    kirim_email("wahyu@contoh.id", "S", "Isi", _p(), html='<img src="cid:logo-bbt">')
    pesan = SmtpTiruan.terakhir.pesan
    gambar = [b for b in pesan.walk() if b.get_content_type() == "image/png"]
    assert len(gambar) == 1
    assert gambar[0]["Content-ID"] == "<logo-bbt>"
    assert gambar[0].get_content()[:8] == b"\x89PNG\r\n\x1a\n"


def test_tanpa_cid_tidak_ada_lampiran(monkeypatch):
    monkeypatch.setattr(modul.smtplib, "SMTP", SmtpTiruan)
    kirim_email("wahyu@contoh.id", "S", "Isi", _p(), html="<p>tanpa logo</p>")
    assert not [b for b in SmtpTiruan.terakhir.pesan.walk() if b.get_content_maintype() == "image"]
