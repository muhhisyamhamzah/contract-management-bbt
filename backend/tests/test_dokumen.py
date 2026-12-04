from urllib.parse import parse_qs, urlparse

from sqlalchemy import select

from tests.conftest import isi_folder
from tests.pembantu_kontrak import buat_kontrak


def _riwayat_terakhir(db):
    from app.models import Riwayat

    db.expire_all()
    return db.scalars(select(Riwayat).order_by(Riwayat.id.desc())).first()


def _selesai(klien, token, id, keterangan="Pekerjaan contoh selesai"):
    return klien.post(f"/api/kontrak/{id}/selesai", json={"keterangan": keterangan}, headers=token)


def _unggah(klien, token, id, nama="BAST Contoh.pdf", isi=b"%PDF-1.4 bast", tipe="application/pdf", jenis="BAST"):
    return klien.post(
        f"/api/kontrak/{id}/dokumen", data={"jenis": jenis}, files={"file": (nama, isi, tipe)}, headers=token
    )


# --- selesai dan buka kembali ---


def test_selesai_mengubah_perpanjangan_belum_menjadi_tidak(klien, token_wahyu, db, folder_berkas):
    k = buat_kontrak(klien, token_wahyu)
    r = _selesai(klien, token_wahyu, k["id"])
    assert r.status_code == 200, r.text
    b = r.json()
    assert b["ditandaiSelesai"] is True and b["keteranganSelesai"] == "Pekerjaan contoh selesai"
    assert b["perpanjangan"] == "tidak" and b["revisi"] == 2
    c = _riwayat_terakhir(db)
    assert (c.aksi, c.rincian) == (
        "selesai",
        'Menandai selesai "Jasa Contoh Kebersihan". Keterangan: Pekerjaan contoh selesai. '
        "Status adendum menjadi Tidak diperpanjang.",
    )


def test_selesai_saat_diperpanjang_tetap_diperpanjang_tanpa_kalimat_tambahan(klien, token_wahyu, db, folder_berkas):
    k = buat_kontrak(klien, token_wahyu)
    klien.patch(f"/api/kontrak/{k['id']}", json={"revisi": 1, "perpanjangan": "diperpanjang"}, headers=token_wahyu)
    b = _selesai(klien, token_wahyu, k["id"]).json()
    assert b["perpanjangan"] == "diperpanjang"
    assert _riwayat_terakhir(db).rincian == (
        'Menandai selesai "Jasa Contoh Kebersihan". Keterangan: Pekerjaan contoh selesai.'
    )


def test_selesai_dua_kali_409_sudah_selesai(klien, token_wahyu, folder_berkas):
    k = buat_kontrak(klien, token_wahyu)
    _selesai(klien, token_wahyu, k["id"])
    r = _selesai(klien, token_wahyu, k["id"])
    assert r.status_code == 409 and r.json()["kode"] == "SUDAH_SELESAI"


def test_selesai_tanpa_keterangan_422(klien, token_wahyu, folder_berkas):
    k = buat_kontrak(klien, token_wahyu)
    r = _selesai(klien, token_wahyu, k["id"], keterangan="   ")
    assert r.status_code == 422
    assert r.json()["kolom"]["keterangan"] == (
        "Isi keterangan, misalnya pekerjaan sudah selesai dan BAST sudah diterima."
    )


def test_buka_kembali(klien, token_wahyu, db, folder_berkas):
    k = buat_kontrak(klien, token_wahyu)
    _selesai(klien, token_wahyu, k["id"])
    r = klien.post(f"/api/kontrak/{k['id']}/buka-kembali", headers=token_wahyu)
    assert r.status_code == 200
    b = r.json()
    assert b["ditandaiSelesai"] is False and b["keteranganSelesai"] == "" and b["perpanjangan"] == "belum"
    assert b["revisi"] == 3
    c = _riwayat_terakhir(db)
    assert (c.aksi, c.rincian) == (
        "ubah",
        'Membuka kembali kontrak "Jasa Contoh Kebersihan" yang sudah ditandai selesai',
    )


def test_buka_kembali_yang_belum_selesai_409_belum_selesai(klien, token_wahyu, folder_berkas):
    k = buat_kontrak(klien, token_wahyu)
    r = klien.post(f"/api/kontrak/{k['id']}/buka-kembali", headers=token_wahyu)
    assert r.status_code == 409 and r.json()["kode"] == "BELUM_SELESAI"


# --- unggah dokumen ---


def test_unggah_bast_tidak_membuat_versi(klien, token_wahyu, db, folder_berkas):
    k = buat_kontrak(klien, token_wahyu)
    r = _unggah(klien, token_wahyu, k["id"])
    assert r.status_code == 201, r.text
    d = r.json()
    assert d["jenis"] == "BAST" and d["nama"] == "BAST Contoh.pdf" and "versi" not in d and "url" not in d
    assert klien.get(f"/api/kontrak/{k['id']}", headers=token_wahyu).json()["revisi"] == 2
    c = _riwayat_terakhir(db)
    assert (c.aksi, c.rincian, c.kontrak_id) == ("unggah", 'Mengunggah BAST Contoh.pdf ke "Jasa Contoh Kebersihan"', int(k["id"]))
    assert len(isi_folder(folder_berkas)) == 2


def test_unggah_adendum_lewat_detail_membuat_versi_dengan_data_sekarang(klien, token_wahyu, db, folder_berkas):
    from app.models import Dokumen

    k = buat_kontrak(klien, token_wahyu)
    db.get(Dokumen, int(k["dokumen"][0]["id"])).versi = None
    db.commit()
    d = _unggah(klien, token_wahyu, k["id"], nama="Adendum Contoh.pdf", jenis="Adendum").json()
    assert d["versi"]["nilai"] == 150000000
    pks = klien.get(f"/api/kontrak/{k['id']}", headers=token_wahyu).json()["dokumen"][0]
    assert pks["versi"]["nilai"] == 150000000


def test_unggah_jenis_tidak_dikenal_422(klien, token_wahyu, folder_berkas):
    k = buat_kontrak(klien, token_wahyu)
    r = _unggah(klien, token_wahyu, k["id"], jenis="Foto")
    assert r.status_code == 422 and "jenis" in r.json()["kolom"]
    assert len(isi_folder(folder_berkas)) == 1


def test_unggah_ke_kontrak_yang_tidak_ada_404_tanpa_berkas_tersimpan(klien, token_wahyu, folder_berkas):
    r = _unggah(klien, token_wahyu, 999)
    assert r.status_code == 404
    assert isi_folder(folder_berkas) == []


def test_nama_file_dibersihkan(klien, token_wahyu, folder_berkas):
    k = buat_kontrak(klien, token_wahyu)
    # Klien uji (httpx) mengubah karakter kendali di nama menjadi %XX, jadi yang lewat endpoint hanya folder.
    d = _unggah(klien, token_wahyu, k["id"], nama="../../etc/passwd.pdf").json()
    assert d["nama"] == "passwd.pdf"
    for f in isi_folder(folder_berkas):
        bagian = f.relative_to(folder_berkas).parts
        assert bagian[:2] == ("kontrak", k["id"]) and len(bagian[2]) == 32


def test_bersihkan_nama_membuang_folder_dan_karakter_kendali():
    from app.unggahan import bersihkan_nama

    assert bersihkan_nama("../../etc/pass\x00wd.pdf") == "passwd.pdf"
    assert bersihkan_nama("C:\\Users\\a\\laporan\x1f.pdf") == "laporan.pdf"
    assert bersihkan_nama("   ") == "berkas" and bersihkan_nama(None) == "berkas"
    assert len(bersihkan_nama("a" * 300 + ".pdf")) == 255


def test_berkas_lebih_dari_batas_413(klien, token_wahyu, folder_berkas, monkeypatch):
    from app.config import pengaturan

    k = buat_kontrak(klien, token_wahyu)
    monkeypatch.setattr(pengaturan, "maks_ukuran_berkas_mb", 1)
    r = _unggah(klien, token_wahyu, k["id"], isi=b"x" * (1024 * 1024 + 1))
    assert r.status_code == 413 and r.json()["kode"] == "BERKAS_TERLALU_BESAR"
    assert len(isi_folder(folder_berkas)) == 1


# --- tautan dan unduh ---


def _tautan(klien, token, dokumen_id, unduh=False):
    r = klien.get(f"/api/dokumen/{dokumen_id}/tautan", params={"unduh": str(unduh).lower()}, headers=token)
    assert r.status_code == 200, r.text
    return r.json()


def test_tautan_lalu_ambil_pdf_tampil_langsung(klien, token_wahyu, folder_berkas):
    k = buat_kontrak(klien, token_wahyu)
    t = _tautan(klien, token_wahyu, k["dokumen"][0]["id"])
    assert t["berlakuSampai"].endswith("+07:00")
    u = urlparse(t["url"])
    # Jalur relatif (4 Des 2026): di server, Nginx meneruskan ke 127.0.0.1:8000, jadi alamat lengkap dari backend
    # bisa menunjuk alamat internal. Frontend menambahkan alamatnya sendiri (alamatTautan di src/lib/api.ts).
    assert u.scheme == "" and u.netloc == "" and u.path == f"/api/berkas/{k['dokumen'][0]['id']}"
    assert set(parse_qs(u.query)) == {"sampai", "unduh", "tanda"}
    r = klien.get(t["url"])  # tanpa token
    assert r.status_code == 200 and r.content == b"%PDF-1.4 contoh"
    assert r.headers["content-type"] == "application/pdf"
    assert r.headers["content-disposition"].startswith("inline")
    assert r.headers["x-content-type-options"] == "nosniff"
    assert "content-security-policy" not in r.headers  # penampil PDF Chrome menolak dokumen ber-sandbox


def test_tautan_unduh_selalu_attachment_dengan_nama_asli(klien, token_wahyu, folder_berkas):
    k = buat_kontrak(klien, token_wahyu)
    d = _unggah(klien, token_wahyu, k["id"], nama="BAST Contoh Ü.pdf").json()
    r = klien.get(_tautan(klien, token_wahyu, d["id"], unduh=True)["url"])
    cd = r.headers["content-disposition"]
    assert cd.startswith("attachment") and "filename*=UTF-8''BAST%20Contoh%20%C3%9C.pdf" in cd


def test_html_berlabel_apa_pun_selalu_attachment_octet_stream(klien, token_wahyu, folder_berkas):
    k = buat_kontrak(klien, token_wahyu)
    d = _unggah(klien, token_wahyu, k["id"], nama="laporan.html", isi=b"<script>alert(1)</script>", tipe="text/html").json()
    r = klien.get(_tautan(klien, token_wahyu, d["id"])["url"])
    assert r.headers["content-type"] == "application/octet-stream"
    assert r.headers["content-disposition"].startswith("attachment")


def test_tautan_kedaluwarsa_403(klien, token_wahyu, folder_berkas, monkeypatch):
    from app.config import pengaturan
    from app.routers import dokumen as rute

    k = buat_kontrak(klien, token_wahyu)
    url = _tautan(klien, token_wahyu, k["dokumen"][0]["id"])["url"]
    sekarang = rute.sekarang_detik()
    monkeypatch.setattr(rute, "sekarang_detik", lambda: sekarang + pengaturan.tautan_menit * 60 + 1)
    r = klien.get(url)
    assert r.status_code == 403 and r.json()["kode"] == "TAUTAN_TIDAK_BERLAKU"
    assert r.json()["detail"] == "Tautan file sudah kedaluwarsa atau tidak sah. Buka lagi dari halaman kontrak."


def test_tanda_diubah_403(klien, token_wahyu, folder_berkas):
    k = buat_kontrak(klien, token_wahyu)
    url = _tautan(klien, token_wahyu, k["dokumen"][0]["id"])["url"]
    assert klien.get(url.replace("unduh=0", "unduh=1")).status_code == 403
    assert klien.get(url[:-4] + "0000").status_code == 403


def test_tautan_dokumen_yang_sudah_dihapus_404(klien, token_wahyu, folder_berkas):
    k = buat_kontrak(klien, token_wahyu)
    url = _tautan(klien, token_wahyu, k["dokumen"][0]["id"])["url"]
    klien.delete(f"/api/kontrak/{k['id']}", headers=token_wahyu)
    assert klien.get(url).status_code == 404


def test_tautan_perlu_masuk_dan_dokumen_harus_ada(klien, token_wahyu, folder_berkas):
    k = buat_kontrak(klien, token_wahyu)
    assert klien.get(f"/api/dokumen/{k['dokumen'][0]['id']}/tautan").status_code == 401
    assert klien.get("/api/dokumen/999/tautan", headers=token_wahyu).status_code == 404
