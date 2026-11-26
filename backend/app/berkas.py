"""Penyimpanan file kontrak (PKS, adendum, BAST) dan tautan bertanda tangan.

Sampai fase 4 file disimpan di folder server (pengaturan.folder_berkas, tidak di-commit). Fase 4 mengganti isi
modul ini dengan Cloudflare R2; router dan bentuk API tidak berubah.

Kunci file selalu acak (kontrak/{id}/{uuid}); nama asli file hanya disimpan di database, tidak pernah dipakai
sebagai nama di disk. Tautan pratinjau dan unduh ditandatangani HMAC dan berlaku sebentar (meniru tautan R2).
"""
import hashlib
import hmac
import logging
import os
import shutil
import uuid
from pathlib import Path
from typing import BinaryIO

from app.config import pengaturan

log = logging.getLogger(__name__)

_FOLDER_BACKEND = Path(__file__).resolve().parent.parent
FOLDER = Path(pengaturan.folder_berkas)
if not FOLDER.is_absolute():
    FOLDER = _FOLDER_BACKEND / FOLDER
FOLDER = FOLDER.resolve()

# Kunci tanda tangan tautan diturunkan dari JWT_SECRET, tapi berbeda dari kunci token login.
_KUNCI_TAUTAN = hmac.new(pengaturan.jwt_secret.encode(), b"berkas", hashlib.sha256).digest()


def buat_kunci(kontrak_id: int) -> str:
    return f"kontrak/{kontrak_id}/{uuid.uuid4().hex}"


def _jalur(kunci: str) -> Path | None:
    jalur = (FOLDER / kunci).resolve()
    return jalur if jalur.is_relative_to(FOLDER) and jalur != FOLDER else None


def simpan_berkas(kunci: str, isi: BinaryIO) -> None:
    jalur = _jalur(kunci)
    if jalur is None:
        raise ValueError("Kunci berkas tidak sah.")
    jalur.parent.mkdir(parents=True, exist_ok=True)
    # Ditulis ke file sementara dulu: kalau gagal di tengah (disk penuh), tidak ada file setengah jadi tertinggal.
    sementara = jalur.with_name(jalur.name + ".tmp")
    try:
        with sementara.open("wb") as tujuan:
            shutil.copyfileobj(isi, tujuan)
        os.replace(sementara, jalur)
    except BaseException:
        sementara.unlink(missing_ok=True)
        raise


def hapus_berkas(kunci: str) -> None:
    """Menghapus file. Diam kalau tidak ada; galat lain hanya dicatat (file yatim tidak merusak data)."""
    jalur = _jalur(kunci)
    if jalur is None:
        return
    try:
        jalur.unlink(missing_ok=True)
    except OSError:
        log.exception("Berkas %s gagal dihapus; perlu dibersihkan manual.", kunci)


def lokasi_berkas(kunci: str) -> Path | None:
    jalur = _jalur(kunci)
    return jalur if jalur is not None and jalur.is_file() else None


def tanda_tangan(dokumen_id: int, sampai: int, unduh: bool) -> str:
    pesan = f"{dokumen_id}:{sampai}:{int(unduh)}".encode()
    return hmac.new(_KUNCI_TAUTAN, pesan, hashlib.sha256).hexdigest()


def tanda_sah(dokumen_id: int, sampai: int, unduh: bool, tanda: str, sekarang: int) -> bool:
    # Dibandingkan sebagai byte: compare_digest menolak teks non-ASCII dengan TypeError (jadi 500, bukan 403).
    harapan = tanda_tangan(dokumen_id, sampai, unduh).encode()
    return sekarang <= sampai and hmac.compare_digest(harapan, tanda.encode("utf-8", "replace"))
