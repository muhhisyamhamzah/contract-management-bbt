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


def test_galat_pengaturan_tidak_mencetak_nilai_rahasia():
    with pytest.raises(ValidationError) as e:
        Pengaturan(_env_file=None, jwt_secret=RAHASIA, penyimpanan="r2", **{**LENGKAP, "r2_secret_key": "rahasia-contoh-ujungnya", "r2_bucket": ""})
    # pydantic mencetak potongan awal dan akhir isian (input_value); rahasia tidak boleh ikut ke log server.
    assert "input_value" not in str(e.value) and "ngnya" not in str(e.value) and "rrrr" not in str(e.value)
    assert "R2_BUCKET" in str(e.value)


def test_kunci_r2_dirapikan_dari_spasi_dan_baris_baru():
    # Salin-tempel dari dashboard Cloudflare sering membawa spasi; kunci dengan spasi ditolak R2 saat unggah.
    p = Pengaturan(_env_file=None, jwt_secret=RAHASIA, penyimpanan="r2",
                   **{k: f"  {v} \n" for k, v in LENGKAP.items()})
    assert (p.r2_account_id, p.r2_access_key, p.r2_secret_key, p.r2_bucket) == tuple(LENGKAP.values())
