"""Pengaturan email pengingat (log atau SMTP) dan kunci VAPID Web Push."""
import pytest
from pydantic import ValidationError

from app.config import Pengaturan

RAHASIA = "r" * 40


def test_bawaan_email_log_dan_push_mati():
    p = Pengaturan(_env_file=None, jwt_secret=RAHASIA)
    assert p.email == "log" and p.push_aktif is False


def test_smtp_tanpa_host_atau_pengirim_ditolak_dengan_nama_kuncinya():
    with pytest.raises(ValidationError) as e:
        Pengaturan(_env_file=None, jwt_secret=RAHASIA, email="smtp", smtp_host=" ")
    assert "SMTP_HOST" in str(e.value) and "SMTP_PENGIRIM" in str(e.value)


def test_smtp_lengkap_diterima_dan_dirapikan():
    p = Pengaturan(_env_file=None, jwt_secret=RAHASIA, email="smtp", smtp_host=" smtp.contoh.id ", smtp_pengirim="pengingat@contoh.id\n")
    assert (p.smtp_host, p.smtp_pengirim) == ("smtp.contoh.id", "pengingat@contoh.id")


def test_vapid_setengah_ditolak():
    with pytest.raises(ValidationError) as e:
        Pengaturan(_env_file=None, jwt_secret=RAHASIA, vapid_publik="publik-contoh")
    assert "VAPID_PRIVAT" in str(e.value) and "VAPID_KONTAK" in str(e.value)


def test_vapid_lengkap_push_aktif():
    p = Pengaturan(_env_file=None, jwt_secret=RAHASIA, vapid_publik="publik-contoh", vapid_privat="privat-contoh", vapid_kontak="mailto:it@contoh.id")
    assert p.push_aktif is True


def test_galat_tidak_mencetak_sandi_smtp():
    with pytest.raises(ValidationError) as e:
        Pengaturan(_env_file=None, jwt_secret=RAHASIA, email="smtp", smtp_sandi="sandi-contoh-ujungnya")
    assert "ngnya" not in str(e.value) and "input_value" not in str(e.value)
