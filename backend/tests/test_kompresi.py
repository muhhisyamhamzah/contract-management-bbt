"""Kompresi gzip jawaban JSON (impeccable optimize, 26 Nov 2026).

Daftar kontrak membawa data versi setiap dokumen, jadi dengan ratusan kontrak asli jawabannya ratusan KB.
JSON dikompresi (sekitar 6 kali lebih kecil); file dokumen (/api/berkas) tidak, karena PDF dan gambar sudah
terkompresi dan penampil PDF butuh ukuran asli.
"""
from tests.pembantu_kontrak import buat_kontrak

GZIP = {"Accept-Encoding": "gzip"}


def test_daftar_kontrak_dikompresi_gzip(klien, token_wahyu, folder_berkas):
    buat_kontrak(klien, token_wahyu)
    r = klien.get("/api/kontrak", headers={**token_wahyu, **GZIP})
    assert r.status_code == 200
    assert r.headers.get("content-encoding") == "gzip"
    assert r.json()[0]["dokumen"][0]["tipeIsi"] == "application/pdf"  # httpx membuka gzip sendiri


def test_tanpa_accept_encoding_tidak_dikompresi(klien, token_wahyu, folder_berkas):
    buat_kontrak(klien, token_wahyu)
    r = klien.get("/api/kontrak", headers={**token_wahyu, "Accept-Encoding": "identity"})
    assert r.status_code == 200 and "content-encoding" not in r.headers


def test_berkas_dokumen_tidak_dikompresi(klien, token_wahyu, folder_berkas):
    k = buat_kontrak(klien, token_wahyu)
    isi = b"%PDF-1.4 " + b"contoh " * 2000  # besar dan mudah dikompresi: tetap tidak boleh di-gzip
    r = klien.post(
        f"/api/kontrak/{k['id']}/dokumen",
        data={"jenis": "BAST"},
        files={"file": ("BAST Contoh.pdf", isi, "application/pdf")},
        headers=token_wahyu,
    )
    assert r.status_code == 201, r.text
    dokumen_id = r.json()["id"]
    t = klien.get(f"/api/dokumen/{dokumen_id}/tautan", params={"unduh": "false"}, headers=token_wahyu).json()
    b = klien.get(t["url"], headers=GZIP)
    assert b.status_code == 200 and b.content == isi
    assert "content-encoding" not in b.headers
    assert b.headers["content-length"] == str(len(isi))
