from datetime import date, datetime

import pytest
from sqlalchemy import select

from tests.conftest import isi_folder
from tests.pembantu_kontrak import ISIAN, buat_kontrak, kirim_kontrak


def test_format_rupiah_dan_tanggal_sama_dengan_frontend():
    from app.format import format_rupiah, format_tanggal_singkat

    assert format_rupiah(1500000000) == "Rp 1.500.000.000"
    assert format_rupiah(0) == "Rp 0"
    assert format_tanggal_singkat(date(2026, 8, 5)) == "5 Agu 2026"
    assert format_tanggal_singkat(date(2026, 12, 13)) == "13 Des 2026"


def test_tanpa_token_ditolak(klien):
    r = klien.get("/api/kontrak")
    assert r.status_code == 401 and r.json()["kode"] == "PERLU_MASUK"


def test_tambah_kontrak_dengan_pks(klien, token_wahyu, folder_berkas):
    from app.config import ZONA

    r = kirim_kontrak(klien, token_wahyu)
    assert r.status_code == 201, r.text
    k = r.json()
    assert k["id"].isdigit() and k["perpanjangan"] == "belum" and k["revisi"] == 1
    assert k["nama"] == ISIAN["nama"] and k["nilai"] == 150000000 and k["tanggalBerakhir"] == "2027-01-31"
    assert k["ditandaiSelesai"] is False and k["keteranganSelesai"] == ""
    assert k["ketentuan"] == {"pengakhiran": "", "denda": "", "jaminan": "", "keterangan": ""}
    [d] = k["dokumen"]
    assert d["jenis"] == "PKS utama" and d["nama"] == "PKS Contoh.pdf" and d["ukuran"] == 15 and "url" not in d
    assert d["id"].isdigit()
    # Tipe isi dikirim supaya website memutuskan pratinjau sama seperti server (temuan audit 26 Nov 2026).
    assert d["tipeIsi"] == "application/pdf"
    # Tanggal dokumen PKS awal = tanggal PKS (temuan tinjauan akhir), bukan hari unggah.
    assert d["tanggal"] == ISIAN["tanggalPks"] != datetime.now(ZONA).date().isoformat()
    assert d["versi"]["nomorPks"] == "001/CONTOH/PKS/2026" and d["versi"]["nilai"] == 150000000
    assert d["versi"]["ketentuan"]["denda"] == "" and d["versi"]["perpanjangan"] == "belum"
    [f] = isi_folder(folder_berkas)
    assert f.read_bytes() == b"%PDF-1.4 contoh"
    assert f.relative_to(folder_berkas).parts[:2] == ("kontrak", k["id"])


def test_isian_di_trim(klien, token_wahyu, folder_berkas):
    k = buat_kontrak(klien, token_wahyu, nama="  Jasa Contoh  ", ketentuan={"denda": "  1 persen  "})
    assert k["nama"] == "Jasa Contoh" and k["ketentuan"]["denda"] == "1 persen"


def test_tambah_mencatat_riwayat(klien, token_wahyu, db, folder_berkas):
    from app.models import Riwayat

    k = buat_kontrak(klien, token_wahyu)
    [r] = db.scalars(select(Riwayat)).all()
    assert (r.aksi, r.rincian, r.kontrak_id, r.oleh_nama) == (
        "tambah",
        'Menambah kontrak "Jasa Contoh Kebersihan"',
        int(k["id"]),
        "Wahyu Contoh",
    )


def test_daftar_dan_detail(klien, token_wahyu, folder_berkas):
    a = buat_kontrak(klien, token_wahyu, nomorPks="A/1", tanggalBerakhir="2027-06-30")
    b = buat_kontrak(klien, token_wahyu, nomorPks="B/1", tanggalBerakhir="2027-03-31")
    daftar = klien.get("/api/kontrak", headers=token_wahyu).json()
    assert [k["id"] for k in daftar] == [b["id"], a["id"]]
    assert klien.get(f"/api/kontrak/{a['id']}", headers=token_wahyu).json() == a


def test_detail_yang_tidak_ada(klien, token_wahyu):
    r = klien.get("/api/kontrak/999", headers=token_wahyu)
    assert r.status_code == 404 and r.json()["kode"] == "TIDAK_DITEMUKAN"
    assert r.json()["detail"] == "Kontrak tidak ditemukan. Mungkin sudah dihapus."
    assert klien.get("/api/kontrak/abc", headers=token_wahyu).status_code == 422


@pytest.mark.parametrize(
    "ubah, kolom, pesan",
    [
        ({"nama": "  "}, "nama", "Isi nama kontrak sesuai dokumen PKS."),
        ({"penyedia": ""}, "penyedia", "Isi nama penyedia, misalnya nama perusahaan."),
        ({"nomorPks": " "}, "nomorPks", "Isi nomor PKS, misalnya 045/BBT/PKS/2026."),
        ({"tanggalBerakhir": "2026-02-01"}, "tanggalBerakhir", "Tanggal akhir harus setelah tanggal awal kontrak."),
        ({"nilai": 0}, "nilai", "Isi nilai kontrak dalam rupiah, lebih dari 0."),
        ({"nilai": 10**15}, "nilai", "Nilai kontrak paling banyak 15 digit."),
    ],
)
def test_isian_tidak_sah_422_dengan_kolom(klien, token_wahyu, folder_berkas, ubah, kolom, pesan):
    r = kirim_kontrak(klien, token_wahyu, {**ISIAN, **ubah})
    assert r.status_code == 422, r.text
    assert r.json()["kode"] == "ISIAN_TIDAK_SAH" and r.json()["kolom"][kolom] == pesan
    assert isi_folder(folder_berkas) == []


def test_tanggal_rusak_422(klien, token_wahyu, folder_berkas):
    r = kirim_kontrak(klien, token_wahyu, {**ISIAN, "tanggalPks": "31-12-2026"})
    assert r.status_code == 422 and "tanggalPks" in r.json()["kolom"]


def test_tanpa_file_pks_422(klien, token_wahyu):
    r = kirim_kontrak(klien, token_wahyu, file=None)
    assert r.status_code == 422 and r.json()["kolom"]["filePks"] == "Unggah file PKS sebagai bukti kontrak."


def test_file_kosong_422(klien, token_wahyu, folder_berkas):
    r = kirim_kontrak(klien, token_wahyu, file=("kosong.pdf", b"", "application/pdf"))
    assert r.status_code == 422 and r.json()["kolom"]["filePks"] == "File kosong. Pilih file yang benar."
    assert isi_folder(folder_berkas) == []


def test_data_bukan_json_400(klien, token_wahyu):
    r = kirim_kontrak(klien, token_wahyu, data_teks="{rusak")
    assert r.status_code == 400 and r.json()["kode"] == "PERMINTAAN_RUSAK"


def test_perpanjangan_di_isian_baru_diabaikan_tetap_belum(klien, token_wahyu, folder_berkas):
    assert buat_kontrak(klien, token_wahyu, perpanjangan="diperpanjang")["perpanjangan"] == "belum"


def test_nomor_pks_ganda_409(klien, token_wahyu, folder_berkas):
    buat_kontrak(klien, token_wahyu)
    r = kirim_kontrak(klien, token_wahyu, {**ISIAN, "nama": "Kontrak Contoh Lain"})
    assert r.status_code == 409 and r.json()["kode"] == "NOMOR_PKS_DIPAKAI"
    assert r.json()["kolom"]["nomorPks"] == (
        'Nomor PKS ini sudah dipakai kontrak "Jasa Contoh Kebersihan". Periksa lagi nomornya.'
    )
    assert len(isi_folder(folder_berkas)) == 1


def test_nomor_pks_beda_spasi_atau_kapital_tetap_ganda_409(klien, token_wahyu, folder_berkas):
    buat_kontrak(klien, token_wahyu)
    nomor = " " + ISIAN["nomorPks"].lower().replace("/", " / ") + " "
    r = kirim_kontrak(klien, token_wahyu, {**ISIAN, "nama": "Kontrak Contoh Lain", "nomorPks": nomor})
    assert r.status_code == 409 and r.json()["kode"] == "NOMOR_PKS_DIPAKAI"


def test_gagal_simpan_tidak_meninggalkan_berkas(klien, token_wahyu, folder_berkas, db, monkeypatch):
    from fastapi.testclient import TestClient

    from app.main import app
    from app.models import Dokumen, Kontrak
    from app.routers import kontrak as rute

    def rusak(*_, **__):
        raise RuntimeError("database putus")

    monkeypatch.setattr(rute, "catat_riwayat", rusak)
    r = kirim_kontrak(TestClient(app, raise_server_exceptions=False), token_wahyu)
    assert r.status_code == 500 and r.json()["kode"] == "GALAT_SERVER"
    db.expire_all()
    assert db.scalars(select(Kontrak)).all() == [] and db.scalars(select(Dokumen)).all() == []
    assert isi_folder(folder_berkas) == []
