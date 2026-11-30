"""Pengaturan penyimpanan berkas: disk (bawaan) atau Cloudflare R2."""
import pytest
from pydantic import ValidationError

from app.config import Pengaturan

RAHASIA = "r" * 40
LENGKAP = dict(
    r2_account_id="akun-contoh", r2_access_key="kunci-contoh", r2_secret_key="rahasia-contoh", r2_bucket="bucket-contoh"
)


def test_bawaan_disk_tanpa_kunci_r2():
    p = Pengaturan(_env_file=None, jwt_secret=RAHASIA)
    assert p.penyimpanan == "disk"


def test_r2_lengkap_diterima():
    p = Pengaturan(_env_file=None, jwt_secret=RAHASIA, penyimpanan="r2", **LENGKAP)
    assert p.r2_bucket == "bucket-contoh"


@pytest.mark.parametrize("kosong", ["r2_account_id", "r2_access_key", "r2_secret_key", "r2_bucket"])
def test_r2_tanpa_salah_satu_kunci_ditolak_dengan_nama_kuncinya(kosong):
    with pytest.raises(ValidationError) as e:
        Pengaturan(_env_file=None, jwt_secret=RAHASIA, penyimpanan="r2", **{**LENGKAP, kosong: " "})
    assert kosong.upper() in str(e.value)


def test_penyimpanan_lain_ditolak():
    with pytest.raises(ValidationError):
        Pengaturan(_env_file=None, jwt_secret=RAHASIA, penyimpanan="s3")
