"""Membaca isian multipart: bagian `data` (JSON) dan file, dengan batas ukuran."""
import hashlib
import re
from dataclasses import dataclass
from typing import BinaryIO, TypeVar

from fastapi import UploadFile
from pydantic import BaseModel, ValidationError

from app.config import pengaturan
from app.galat import GalatApi, kolom_dari_galat

T = TypeVar("T", bound=BaseModel)

_KENDALI = re.compile(r"[\x00-\x1f\x7f]")


def galat_isian(kolom: dict[str, str]) -> GalatApi:
    return GalatApi(422, "ISIAN_TIDAK_SAH", "Periksa lagi isian yang ditandai.", kolom=kolom)


def baca_data(teks: str | None, model: type[T]) -> T:
    """Bagian `data` berisi JSON. Rusak atau kosong: 400. Tidak lolos skema: 422 dengan kolom camelCase."""
    if not teks:
        raise GalatApi(400, "PERMINTAAN_RUSAK", "Isian data tidak ada atau kosong.")
    try:
        return model.model_validate_json(teks)
    except ValidationError as e:
        galat = e.errors()
        if any(g["type"] == "json_invalid" for g in galat):
            raise GalatApi(400, "PERMINTAAN_RUSAK", "Isi permintaan bukan JSON yang sah.") from None
        raise galat_isian(kolom_dari_galat(galat)) from None


@dataclass
class BerkasMasuk:
    nama: str
    tipe_isi: str
    ukuran: int
    sha256: str
    aliran: BinaryIO


def bersihkan_nama(nama: str | None) -> str:
    """Nama file untuk tampilan: tanpa folder, tanpa karakter kendali, paling panjang 255."""
    bersih = _KENDALI.sub("", re.split(r"[/\\]", nama or "")[-1]).strip()[:255]
    return bersih or "berkas"


def baca_berkas(file: UploadFile | None, kolom: str, wajib_pesan: str) -> BerkasMasuk:
    if file is None or (not file.filename and file.size in (None, 0)):
        raise galat_isian({kolom: wajib_pesan})
    maks = pengaturan.maks_ukuran_berkas_mb
    batas = maks * 1024 * 1024
    sidik = hashlib.sha256()
    ukuran = 0
    file.file.seek(0)
    while potongan := file.file.read(1024 * 1024):
        ukuran += len(potongan)
        if ukuran > batas:
            raise GalatApi(413, "BERKAS_TERLALU_BESAR", f"Ukuran file melebihi {maks} MB.")
        sidik.update(potongan)
    if ukuran == 0:
        raise galat_isian({kolom: "File kosong. Pilih file yang benar."})
    file.file.seek(0)
    tipe = (file.content_type or "application/octet-stream")[:150]
    return BerkasMasuk(bersihkan_nama(file.filename), tipe, ukuran, sidik.hexdigest(), file.file)
