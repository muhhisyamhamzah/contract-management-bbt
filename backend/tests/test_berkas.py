import io

from tests.conftest import isi_folder


def test_simpan_lalu_lokasi_lalu_hapus(folder_berkas):
    from app import berkas

    kunci = berkas.buat_kunci(7)
    assert kunci.startswith("kontrak/7/") and len(kunci.split("/")[-1]) == 32
    berkas.simpan_berkas(kunci, io.BytesIO(b"isi contoh"))
    assert berkas.lokasi_berkas(kunci).read_bytes() == b"isi contoh"
    berkas.hapus_berkas(kunci)
    assert berkas.lokasi_berkas(kunci) is None
    assert isi_folder(folder_berkas) == []


def test_hapus_berkas_yang_tidak_ada_diam_saja(folder_berkas):
    from app import berkas

    berkas.hapus_berkas("kontrak/1/tidak-ada")


def test_lokasi_menolak_kunci_yang_keluar_dari_folder(folder_berkas):
    from app import berkas

    (folder_berkas.parent / "rahasia.txt").write_text("jangan")
    assert berkas.lokasi_berkas("../rahasia.txt") is None
    assert berkas.lokasi_berkas("../../etc/passwd") is None
    assert berkas.lokasi_berkas("/etc/passwd") is None


def test_tanda_tangan_sah_sampai_batas_waktu():
    from app import berkas

    t = berkas.tanda_tangan(5, 1000, False)
    assert len(t) == 64
    assert berkas.tanda_sah(5, 1000, False, t, sekarang=1000)
    assert not berkas.tanda_sah(5, 1000, False, t, sekarang=1001)


def test_tanda_tangan_terikat_pada_dokumen_waktu_dan_unduh():
    from app import berkas

    t = berkas.tanda_tangan(5, 1000, False)
    assert not berkas.tanda_sah(6, 1000, False, t, sekarang=0)
    assert not berkas.tanda_sah(5, 2000, False, t, sekarang=0)
    assert not berkas.tanda_sah(5, 1000, True, t, sekarang=0)
    assert not berkas.tanda_sah(5, 1000, False, "0" * 64, sekarang=0)
    assert not berkas.tanda_sah(5, 1000, False, "bukan-hex", sekarang=0)


def test_permintaan_lebih_besar_dari_batas_ditolak_413_sebelum_dibaca(klien, monkeypatch):
    from app.config import pengaturan

    monkeypatch.setattr(pengaturan, "maks_ukuran_berkas_mb", 1)
    r = klien.post(
        "/api/kontrak",
        content=b"x" * (2 * 1024 * 1024 + 1),
        headers={"Origin": "http://localhost:5173", "Content-Type": "application/octet-stream"},
    )
    assert r.status_code == 413
    assert r.json() == {"detail": "Ukuran file melebihi 1 MB.", "kode": "BERKAS_TERLALU_BESAR"}
    assert r.headers["access-control-allow-origin"] == "http://localhost:5173"
