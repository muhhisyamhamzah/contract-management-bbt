"""PenyimpananR2 diuji dengan botocore Stubber: tanpa jaringan dan tanpa akun R2."""
import io
from urllib.parse import parse_qs, urlparse

import pytest
from botocore.stub import ANY, Stubber

from app.berkas_r2 import PenyimpananR2, buat_klien_r2
from app.config import Pengaturan
from app.galat import GalatApi


def _p():
    return Pengaturan(
        _env_file=None, jwt_secret="r" * 40, penyimpanan="r2", r2_account_id="akun-contoh",
        r2_access_key="kunci-contoh", r2_secret_key="rahasia-contoh", r2_bucket="bucket-contoh",
    )


@pytest.fixture
def r2():
    klien = buat_klien_r2(_p())
    with Stubber(klien) as stub:
        yield PenyimpananR2(klien, "bucket-contoh"), stub


def test_simpan_mengirim_seluruh_isi_dari_awal_dengan_jenis(r2):
    s, stub = r2
    aliran = io.BytesIO(b"%PDF-1.4 contoh")
    aliran.read(4)  # aliran sudah terbaca sebagian sebelum disimpan
    stub.add_response(
        "put_object", {}, {"Bucket": "bucket-contoh", "Key": "kontrak/1/a", "Body": ANY, "ContentType": "application/pdf"}
    )
    s.simpan("kontrak/1/a", aliran, "application/pdf")
    stub.assert_no_pending_responses()
    assert aliran.tell() == 0  # diputar ke awal sebelum dikirim (Stubber tidak membaca isinya)


def test_simpan_gagal_jadi_503_penyimpanan_gagal(r2):
    s, stub = r2
    stub.add_client_error("put_object", service_error_code="InternalError", http_status_code=500)
    with pytest.raises(GalatApi) as e:
        s.simpan("kontrak/1/a", io.BytesIO(b"x"), "application/pdf")
    assert (e.value.status, e.value.kode) == (503, "PENYIMPANAN_GAGAL")


def test_hapus_gagal_hanya_dicatat(r2, caplog):
    s, stub = r2
    stub.add_client_error("delete_object", service_error_code="InternalError", http_status_code=500)
    s.hapus("kontrak/1/a")
    assert "kontrak/1/a" in caplog.text


def test_ada(r2):
    s, stub = r2
    stub.add_response("head_object", {}, {"Bucket": "bucket-contoh", "Key": "kontrak/1/a"})
    stub.add_client_error("head_object", service_error_code="404", http_status_code=404)
    assert s.ada("kontrak/1/a") is True
    assert s.ada("kontrak/1/b") is False


def test_ada_galat_lain_dilempar(r2):
    s, stub = r2
    stub.add_client_error("head_object", service_error_code="AccessDenied", http_status_code=403)
    with pytest.raises(Exception):
        s.ada("kontrak/1/a")


def test_tautan_pdf_inline_berlaku_sesuai_detik():
    klien = buat_klien_r2(_p())
    url = PenyimpananR2(klien, "bucket-contoh").tautan_langsung("kontrak/1/a", "PKS Contoh.pdf", "application/pdf", False, 600)
    u, q = urlparse(url), parse_qs(urlparse(url).query)
    assert u.hostname == "akun-contoh.r2.cloudflarestorage.com" and u.path == "/bucket-contoh/kontrak/1/a"
    assert q["X-Amz-Expires"] == ["600"]
    assert q["response-content-type"] == ["application/pdf"]
    assert q["response-content-disposition"][0].startswith("inline")


def test_tautan_html_dipaksa_unduh_octet_stream_dengan_nama_non_ascii():
    klien = buat_klien_r2(_p())
    url = PenyimpananR2(klien, "bucket-contoh").tautan_langsung(
        "kontrak/1/a", 'Laporan "Contoh" Ü.html', "text/html", False, 600
    )
    q = parse_qs(urlparse(url).query)
    assert q["response-content-type"] == ["application/octet-stream"]
    assert q["response-content-disposition"] == [
        "attachment; filename=\"Laporan _Contoh_ _.html\"; filename*=UTF-8''Laporan%20%22Contoh%22%20%C3%9C.html"
    ]


def test_pilih_penyimpanan_r2():
    from app.berkas import pilih_penyimpanan

    s = pilih_penyimpanan(_p())
    assert isinstance(s, PenyimpananR2) and s.bucket == "bucket-contoh"


def test_hapus_memakai_klien_cepat_tanpa_ulang():
    # R2 lambat tidak boleh menahan jawaban hapus kontrak melewati batas tunggu website (15 detik).
    s = __import__("app.berkas", fromlist=["pilih_penyimpanan"]).pilih_penyimpanan(_p())
    c = s.klien_hapus.meta.config
    assert c.retries["total_max_attempts"] == 1 and c.connect_timeout == 3 and c.read_timeout == 5
    assert s.klien.meta.config.retries["total_max_attempts"] == 3  # unggah tetap boleh diulang


def test_hapus_lewat_klien_hapus():
    klien, klien_hapus = buat_klien_r2(_p()), buat_klien_r2(_p(), cepat=True)
    with Stubber(klien_hapus) as stub:
        stub.add_response("delete_object", {}, {"Bucket": "bucket-contoh", "Key": "kontrak/1/a"})
        PenyimpananR2(klien, "bucket-contoh", klien_hapus).hapus("kontrak/1/a")
        stub.assert_no_pending_responses()
