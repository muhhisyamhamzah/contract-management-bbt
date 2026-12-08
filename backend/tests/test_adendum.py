import json

import pytest
from sqlalchemy import select

from tests.conftest import isi_folder
from tests.pembantu_kontrak import buat_kontrak

from app.format import hari_ini

# Tanggal adendum = hari ini, sama dengan tanggal unggah PKS di uji, supaya urutan dokumen (tanggal, id) jelas.
# Catatan: adendum bertanggal SEBELUM tanggal unggah PKS akan tampil sebelum PKS (urutan sama dengan frontend).
HARI_INI = hari_ini().isoformat()
DATA = {"revisi": 1, "tanggalAdendum": HARI_INI, "tanggalBerakhir": "2027-12-31", "nilai": 180000000}
FILE = ("Adendum 1 Contoh.pdf", b"%PDF-1.4 adendum", "application/pdf")


def _adendum(klien, token, id, data=DATA, file=FILE):
    files = {"file": file} if file is not None else None
    return klien.post(f"/api/kontrak/{id}/adendum", data={"data": json.dumps(data)}, files=files, headers=token)


def _rincian_terakhir(db):
    from app.models import Riwayat

    db.expire_all()
    return db.scalars(select(Riwayat).order_by(Riwayat.id.desc())).first()


def test_adendum_satu_langkah(klien, token_wahyu, db, folder_berkas):
    k = buat_kontrak(klien, token_wahyu)
    r = _adendum(klien, token_wahyu, k["id"])
    assert r.status_code == 200, r.text
    b = r.json()
    assert b["tanggalBerakhir"] == "2027-12-31" and b["nilai"] == 180000000
    assert b["perpanjangan"] == "diperpanjang" and b["revisi"] == 2
    pks, adendum = b["dokumen"]
    assert pks["jenis"] == "PKS utama" and pks["versi"]["tanggalBerakhir"] == "2027-01-31"
    assert adendum["jenis"] == "Adendum" and adendum["tanggal"] == HARI_INI
    assert adendum["versi"]["tanggalBerakhir"] == "2027-12-31" and adendum["versi"]["perpanjangan"] == "diperpanjang"
    assert len(isi_folder(folder_berkas)) == 2
    c = _rincian_terakhir(db)
    assert (c.aksi, c.rincian) == (
        "ubah",
        'Mencatat adendum ke-1 "Jasa Contoh Kebersihan": akhir kontrak 31 Jan 2027 menjadi 31 Des 2027, '
        "nilai Rp 150.000.000 menjadi Rp 180.000.000",
    )


def test_adendum_nilai_sama_tanpa_kalimat_nilai(klien, token_wahyu, db, folder_berkas):
    k = buat_kontrak(klien, token_wahyu)
    _adendum(klien, token_wahyu, k["id"], {**DATA, "nilai": 150000000})
    assert _rincian_terakhir(db).rincian.endswith("akhir kontrak 31 Jan 2027 menjadi 31 Des 2027")


def test_adendum_kontrak_selesai_409_tanpa_berkas(klien, token_wahyu, folder_berkas):
    k = buat_kontrak(klien, token_wahyu)
    s = klien.post(f"/api/kontrak/{k['id']}/selesai", json={"keterangan": "Contoh"}, headers=token_wahyu)
    assert s.status_code == 200
    r = _adendum(klien, token_wahyu, k["id"], data={**DATA, "revisi": s.json()["revisi"]})
    assert r.status_code == 409 and r.json()["kode"] == "SUDAH_SELESAI"
    assert len(isi_folder(folder_berkas)) == 1


def test_adendum_kedua_bernomor_ke_2(klien, token_wahyu, db, folder_berkas):
    k = buat_kontrak(klien, token_wahyu)
    klien.post(
        f"/api/kontrak/{k['id']}/dokumen",
        data={"jenis": "Adendum"},
        files={"file": ("Adendum Tanpa Perpanjangan.pdf", b"x", "application/pdf")},
        headers=token_wahyu,
    )
    r = _adendum(klien, token_wahyu, k["id"], {**DATA, "revisi": 2})
    assert r.status_code == 200, r.text
    assert _rincian_terakhir(db).rincian.startswith('Mencatat adendum ke-2 "Jasa Contoh Kebersihan"')


def test_akhir_baru_tidak_setelah_akhir_sekarang_422(klien, token_wahyu, folder_berkas):
    k = buat_kontrak(klien, token_wahyu)
    r = _adendum(klien, token_wahyu, k["id"], {**DATA, "tanggalBerakhir": "2027-01-31"})
    assert r.status_code == 422
    assert r.json()["kolom"]["tanggalBerakhir"] == (
        "Harus setelah akhir kontrak sekarang (31 Jan 2027). Kalau adendum tidak memperpanjang, "
        "unggah filenya lewat kartu Dokumen di halaman detail."
    )
    assert len(isi_folder(folder_berkas)) == 1


def test_adendum_revisi_lama_409_tanpa_berkas_tersimpan(klien, token_wahyu, folder_berkas):
    k = buat_kontrak(klien, token_wahyu)
    r = _adendum(klien, token_wahyu, k["id"], {**DATA, "revisi": 5})
    assert r.status_code == 409 and r.json()["kode"] == "DATA_SUDAH_BERUBAH"
    assert len(isi_folder(folder_berkas)) == 1


def test_adendum_tanpa_file_422(klien, token_wahyu, folder_berkas):
    k = buat_kontrak(klien, token_wahyu)
    r = _adendum(klien, token_wahyu, k["id"], file=None)
    assert r.status_code == 422 and r.json()["kolom"]["file"] == "Unggah file adendum."


@pytest.mark.parametrize(
    "nilai, pesan",
    [(0, "Isi nilai kontrak dalam rupiah, lebih dari 0."), (10**15, "Nilai kontrak paling banyak 15 digit.")],
)
def test_adendum_nilai_tidak_sah_422(klien, token_wahyu, folder_berkas, nilai, pesan):
    k = buat_kontrak(klien, token_wahyu)
    r = _adendum(klien, token_wahyu, k["id"], {**DATA, "nilai": nilai})
    assert r.status_code == 422 and r.json()["kolom"]["nilai"] == pesan


def test_adendum_tanpa_tanggal_adendum_422(klien, token_wahyu, folder_berkas):
    k = buat_kontrak(klien, token_wahyu)
    data = {key: v for key, v in DATA.items() if key != "tanggalAdendum"}
    r = _adendum(klien, token_wahyu, k["id"], data)
    assert r.status_code == 422 and "tanggalAdendum" in r.json()["kolom"]
