import json
from datetime import date

from sqlalchemy import select

from tests.conftest import isi_folder
from tests.pembantu_kontrak import ISIAN, buat_kontrak

from app.format import format_tanggal_singkat


def _riwayat(db):
    from app.models import Riwayat

    db.expire_all()
    return db.scalars(select(Riwayat).order_by(Riwayat.id)).all()


def _patch(klien, token, id, isi):
    return klien.patch(f"/api/kontrak/{id}", json=isi, headers=token)


def _ganti_pks(klien, token, id, data, file=("PKS Pengganti Contoh.pdf", b"%PDF-1.4 baru", "application/pdf")):
    return klien.post(
        f"/api/kontrak/{id}/pks", data={"data": json.dumps(data)}, files={"filePks": file}, headers=token
    )


def test_patch_mengubah_field_yang_dikirim_saja(klien, token_wahyu, db, folder_berkas):
    k = buat_kontrak(klien, token_wahyu)
    r = _patch(klien, token_wahyu, k["id"], {"revisi": 1, "nilai": 200000000, "perpanjangan": "proses"})
    assert r.status_code == 200, r.text
    b = r.json()
    assert b["nilai"] == 200000000 and b["perpanjangan"] == "proses" and b["nama"] == ISIAN["nama"]
    assert b["revisi"] == 2
    assert [(x.aksi, x.rincian) for x in _riwayat(db)][-1] == (
        "ubah",
        'Mengubah kontrak "Jasa Contoh Kebersihan": status adendum Belum diproses menjadi Sedang diproses, '
        "nilai Rp 150.000.000 menjadi Rp 200.000.000",
    )


def test_riwayat_ubah_menyebut_nama_lama_tanggal_dan_ketentuan(klien, token_wahyu, db, folder_berkas):
    k = buat_kontrak(klien, token_wahyu)
    ket = {"pengakhiran": "", "denda": "Contoh denda", "jaminan": "", "keterangan": "Contoh"}
    isi = {"revisi": 1, "nama": "Jasa Contoh Baru", "tanggalBerakhir": "2027-12-31", "ketentuan": ket}
    assert _patch(klien, token_wahyu, k["id"], isi).status_code == 200
    assert _riwayat(db)[-1].rincian == (
        'Mengubah kontrak "Jasa Contoh Baru": nama "Jasa Contoh Kebersihan" menjadi "Jasa Contoh Baru", '
        f"akhir kontrak {format_tanggal_singkat(date.fromisoformat(k['tanggalBerakhir']))} menjadi 31 Des 2027, "
        "ketentuan kontrak (Denda, Keterangan)"
    )


def test_patch_ketentuan_di_trim(klien, token_wahyu, folder_berkas):
    k = buat_kontrak(klien, token_wahyu)
    ket = {"pengakhiran": " a ", "denda": "b", "jaminan": "", "keterangan": ""}
    b = _patch(klien, token_wahyu, k["id"], {"revisi": 1, "ketentuan": ket}).json()
    assert b["ketentuan"]["pengakhiran"] == "a" and b["ketentuan"]["denda"] == "b"


def test_patch_tanpa_perubahan_tidak_menaikkan_revisi_dan_tidak_mencatat(klien, token_wahyu, db, folder_berkas):
    k = buat_kontrak(klien, token_wahyu)
    b = _patch(klien, token_wahyu, k["id"], {"revisi": 1, "nilai": ISIAN["nilai"], "nama": " Jasa Contoh Kebersihan "})
    assert b.status_code == 200 and b.json()["revisi"] == 1
    assert len(_riwayat(db)) == 1


def test_patch_revisi_lama_409_dan_data_tetap(klien, token_wahyu, folder_berkas):
    k = buat_kontrak(klien, token_wahyu)
    assert _patch(klien, token_wahyu, k["id"], {"revisi": 1, "nama": "Nama A Contoh"}).status_code == 200
    r = _patch(klien, token_wahyu, k["id"], {"revisi": 1, "nama": "Nama B Contoh"})
    assert r.status_code == 409 and r.json()["kode"] == "DATA_SUDAH_BERUBAH"
    assert r.json()["detail"] == "Kontrak ini baru saja diubah orang lain. Muat ulang untuk melihat data terbaru."
    assert klien.get(f"/api/kontrak/{k['id']}", headers=token_wahyu).json()["nama"] == "Nama A Contoh"


def test_patch_tanpa_revisi_422(klien, token_wahyu, folder_berkas):
    k = buat_kontrak(klien, token_wahyu)
    r = _patch(klien, token_wahyu, k["id"], {"nama": "Lain"})
    assert r.status_code == 422 and "revisi" in r.json()["kolom"]


def test_patch_validasi_memakai_gabungan_data_lama_dan_baru(klien, token_wahyu, folder_berkas):
    k = buat_kontrak(klien, token_wahyu)
    r = _patch(klien, token_wahyu, k["id"], {"revisi": 1, "tanggalBerakhir": "2026-01-15"})
    assert r.status_code == 422
    assert r.json()["kolom"]["tanggalBerakhir"] == "Tanggal akhir harus setelah tanggal awal kontrak."
    r = _patch(klien, token_wahyu, k["id"], {"revisi": 1, "nama": "  "})
    assert r.json()["kolom"]["nama"] == "Isi nama kontrak sesuai dokumen PKS."


def test_patch_nomor_pks_milik_kontrak_lain_409(klien, token_wahyu, folder_berkas):
    buat_kontrak(klien, token_wahyu)
    b = buat_kontrak(klien, token_wahyu, nomorPks="002/CONTOH/PKS/2026", nama="Kontrak Contoh Dua")
    r = _patch(klien, token_wahyu, b["id"], {"revisi": 1, "nomorPks": ISIAN["nomorPks"]})
    assert r.status_code == 409 and r.json()["kode"] == "NOMOR_PKS_DIPAKAI"


def test_patch_nomor_pks_sendiri_boleh(klien, token_wahyu, folder_berkas):
    k = buat_kontrak(klien, token_wahyu)
    r = _patch(klien, token_wahyu, k["id"], {"revisi": 1, "nomorPks": ISIAN["nomorPks"], "nilai": 5})
    assert r.status_code == 200 and r.json()["nilai"] == 5


def test_patch_perpanjangan_tidak_dikenal_422(klien, token_wahyu, folder_berkas):
    k = buat_kontrak(klien, token_wahyu)
    r = _patch(klien, token_wahyu, k["id"], {"revisi": 1, "perpanjangan": "mungkin"})
    assert r.status_code == 422 and "perpanjangan" in r.json()["kolom"]


def test_patch_kontrak_yang_tidak_ada_404(klien, token_wahyu):
    assert _patch(klien, token_wahyu, 999, {"revisi": 1}).status_code == 404


def test_ganti_pks_menyimpan_versi_lama_dan_pks_baru_berversi(klien, token_wahyu, db, folder_berkas):
    from app.models import Dokumen

    k = buat_kontrak(klien, token_wahyu)
    # Meniru data lama yang PKS-nya belum punya versi, supaya simpan_versi_berlaku teruji.
    pks = db.get(Dokumen, int(k["dokumen"][0]["id"]))
    pks.versi = None
    db.commit()

    r = _ganti_pks(klien, token_wahyu, k["id"], {"revisi": 1, "nilai": 300000000})
    assert r.status_code == 200, r.text
    b = r.json()
    assert b["nilai"] == 300000000 and b["revisi"] == 2
    lama, baru = b["dokumen"]
    assert lama["id"] == k["dokumen"][0]["id"] and lama["versi"]["nilai"] == 150000000
    assert baru["jenis"] == "PKS utama" and baru["nama"] == "PKS Pengganti Contoh.pdf"
    assert baru["versi"]["nilai"] == 300000000
    assert len(isi_folder(folder_berkas)) == 2
    assert _riwayat(db)[-1].rincian == (
        'Mengubah kontrak "Jasa Contoh Kebersihan": nilai Rp 150.000.000 menjadi Rp 300.000.000. '
        "Mengganti file PKS dengan PKS Pengganti Contoh.pdf"
    )


def test_ganti_pks_revisi_lama_409_tanpa_berkas_tersimpan(klien, token_wahyu, folder_berkas):
    k = buat_kontrak(klien, token_wahyu)
    r = _ganti_pks(klien, token_wahyu, k["id"], {"revisi": 7, "nilai": 300000000})
    assert r.status_code == 409 and r.json()["kode"] == "DATA_SUDAH_BERUBAH"
    assert len(isi_folder(folder_berkas)) == 1


def test_ganti_pks_tanpa_file_422(klien, token_wahyu, folder_berkas):
    k = buat_kontrak(klien, token_wahyu)
    r = klien.post(f"/api/kontrak/{k['id']}/pks", data={"data": json.dumps({"revisi": 1})}, headers=token_wahyu)
    assert r.status_code == 422 and r.json()["kolom"]["filePks"] == "Unggah file PKS pengganti."


def test_hapus_kontrak(klien, token_wahyu, db, folder_berkas):
    from app.models import Dokumen

    k = buat_kontrak(klien, token_wahyu)
    r = klien.delete(f"/api/kontrak/{k['id']}", headers=token_wahyu)
    assert r.status_code == 204 and r.content == b""
    assert klien.get(f"/api/kontrak/{k['id']}", headers=token_wahyu).status_code == 404
    db.expire_all()
    assert db.scalars(select(Dokumen)).all() == []
    assert isi_folder(folder_berkas) == []
    tambah, hapus = _riwayat(db)
    assert (hapus.aksi, hapus.rincian, hapus.kontrak_id) == (
        "hapus",
        'Menghapus kontrak "Jasa Contoh Kebersihan" (001/CONTOH/PKS/2026)',
        None,
    )
    assert tambah.kontrak_id is None


def test_hapus_dua_kali_tetap_204_dan_riwayat_satu(klien, token_wahyu, db, folder_berkas):
    k = buat_kontrak(klien, token_wahyu)
    assert klien.delete(f"/api/kontrak/{k['id']}", headers=token_wahyu).status_code == 204
    assert klien.delete(f"/api/kontrak/{k['id']}", headers=token_wahyu).status_code == 204
    assert [x.aksi for x in _riwayat(db)] == ["tambah", "hapus"]


def test_hapus_tetap_berhasil_walau_berkas_gagal_dihapus(klien, token_wahyu, folder_berkas, monkeypatch):
    from app import berkas

    k = buat_kontrak(klien, token_wahyu)

    def rusak(_):
        raise OSError("disk terkunci")

    monkeypatch.setattr(berkas, "hapus_berkas", rusak)
    assert klien.delete(f"/api/kontrak/{k['id']}", headers=token_wahyu).status_code == 204
    assert klien.get(f"/api/kontrak/{k['id']}", headers=token_wahyu).status_code == 404
