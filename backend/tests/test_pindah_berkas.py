"""Skrip pindah_berkas_ke_r2: menyalin file lama dari disk ke penyimpanan tujuan (R2), aman diulang."""
from app import berkas
from app.models import Dokumen
from pindah_berkas_ke_r2 import pindahkan
from tests.pembantu_berkas import PenyimpananMemori
from tests.pembantu_kontrak import buat_kontrak


def _tiga_kontrak(klien, token):
    for i in range(3):
        buat_kontrak(klien, token, nomorPks=f"PKS/CONTOH/PINDAH/{i}")


def _kunci(db):
    return [d.kunci_berkas for d in db.query(Dokumen).order_by(Dokumen.id)]


def test_pindahkan_menyalin_melewati_yang_ada_dan_melaporkan_yang_hilang(klien, token_wahyu, db, folder_berkas):
    _tiga_kontrak(klien, token_wahyu)
    k0, k1, k2 = _kunci(db)
    disk = berkas.PenyimpananDisk(folder_berkas)
    disk.lokasi(k1).unlink()  # file hilang dari disk
    memori = PenyimpananMemori()
    memori.isi[k2], memori.tipe[k2] = b"lama", "application/pdf"  # sudah ada di tujuan
    lap = pindahkan(db, disk, memori)
    assert (lap.dipindah, lap.sudah_ada, lap.hilang) == (1, 1, [k1])
    assert memori.isi[k0] == b"%PDF-1.4 contoh" and memori.tipe[k0] == "application/pdf"
    assert memori.isi[k2] == b"lama"
    assert disk.lokasi(k0) is not None  # file disk tidak dihapus


def test_pindahkan_dua_kali_tidak_menyalin_ulang(klien, token_wahyu, db, folder_berkas):
    _tiga_kontrak(klien, token_wahyu)
    disk, memori = berkas.PenyimpananDisk(folder_berkas), PenyimpananMemori()
    pindahkan(db, disk, memori)
    lap = pindahkan(db, disk, memori)
    assert (lap.dipindah, lap.sudah_ada, lap.hilang) == (0, 3, [])
