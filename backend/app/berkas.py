"""Penyimpanan file kontrak (PKS, adendum, BAST) dan tautan bertanda tangan.

Tempat file dipilih `PENYIMPANAN` di backend/.env:
- disk (bawaan): folder server `pengaturan.folder_berkas` (tidak di-commit). File dibuka lewat GET /api/berkas/{id}
  dengan tautan yang ditandatangani HMAC di modul ini.
- r2: Cloudflare R2 (app/berkas_r2.py). File dibuka langsung dari R2 lewat tautan bertanda tangan R2.
Router dan bentuk API sama di kedua mode; router hanya memanggil fungsi di modul ini.

Kunci file selalu acak (kontrak/{id}/{uuid}); nama asli file hanya disimpan di database, tidak pernah dipakai
sebagai kunci. Tautan pratinjau dan unduh berlaku sebentar (`tautan_menit`).
"""
import hashlib
import hmac
import logging
import os
import shutil
import uuid
from dataclasses import dataclass
from pathlib import Path
from typing import BinaryIO, Protocol
from urllib.parse import quote

from app.config import Pengaturan, pengaturan

log = logging.getLogger(__name__)

_FOLDER_BACKEND = Path(__file__).resolve().parent.parent
FOLDER = Path(pengaturan.folder_berkas)
if not FOLDER.is_absolute():
    FOLDER = _FOLDER_BACKEND / FOLDER
FOLDER = FOLDER.resolve()

# Kunci tanda tangan tautan /api/berkas (mode disk) diturunkan dari JWT_SECRET, tapi berbeda dari kunci token login.
_KUNCI_TAUTAN = hmac.new(pengaturan.jwt_secret.encode(), b"berkas", hashlib.sha256).digest()


# Hanya jenis ini yang boleh tampil langsung di browser. Selain itu selalu diunduh sebagai lampiran
# (application/octet-stream), supaya file HTML atau SVG tidak dijalankan.
JENIS_TAMPIL_LANGSUNG = {"application/pdf", "image/png", "image/jpeg", "image/gif", "image/webp"}


@dataclass(frozen=True)
class Tampilan:
    """Cara browser menerima file: disposisi (inline/attachment), jenis isi, dan perlu CSP sandbox atau tidak."""

    disposisi: str
    media_type: str
    sandbox: bool


def aturan_tampil(tipe_isi: str, unduh: bool) -> Tampilan:
    aman = tipe_isi in JENIS_TAMPIL_LANGSUNG
    disposisi = "inline" if aman and not unduh else "attachment"
    # Penampil PDF bawaan Chrome menolak dokumen yang di-sandbox, jadi PDF yang tampil langsung tanpa sandbox.
    # PDF tetap dikirim sebagai application/pdf dengan nosniff, jadi tidak bisa dijalankan sebagai halaman web.
    sandbox = not (disposisi == "inline" and tipe_isi == "application/pdf")
    return Tampilan(disposisi, tipe_isi if aman else "application/octet-stream", sandbox)


def disposisi_header(jenis: str, nama: str) -> str:
    """Isi Content-Disposition dengan nama asli: cadangan ASCII + filename* UTF-8 (RFC 6266)."""
    cadangan = "".join(c if 32 <= ord(c) < 127 and c not in '"\\' else "_" for c in nama)
    return f"{jenis}; filename=\"{cadangan}\"; filename*=UTF-8''{quote(nama, safe='')}"


def buat_kunci(kontrak_id: int) -> str:
    return f"kontrak/{kontrak_id}/{uuid.uuid4().hex}"


class Penyimpanan(Protocol):
    def simpan(self, kunci: str, isi: BinaryIO, tipe_isi: str) -> None: ...

    def hapus(self, kunci: str) -> None: ...

    def tautan_langsung(self, kunci: str, nama: str, tipe_isi: str, unduh: bool, detik: int) -> str | None:
        """Tautan langsung ke file, atau None kalau file dibuka lewat GET /api/berkas/{id}."""
        ...


class PenyimpananDisk:
    """File di folder server. Dipakai saat pengembangan dan sampai bucket R2 siap."""

    def __init__(self, folder: Path):
        self.folder = folder

    def _jalur(self, kunci: str) -> Path | None:
        jalur = (self.folder / kunci).resolve()
        return jalur if jalur.is_relative_to(self.folder) and jalur != self.folder else None

    def simpan(self, kunci: str, isi: BinaryIO, tipe_isi: str) -> None:
        jalur = self._jalur(kunci)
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

    def hapus(self, kunci: str) -> None:
        """Menghapus file. Diam kalau tidak ada; galat lain hanya dicatat (file yatim tidak merusak data)."""
        jalur = self._jalur(kunci)
        if jalur is None:
            return
        try:
            jalur.unlink(missing_ok=True)
        except OSError:
            log.exception("Berkas %s gagal dihapus; perlu dibersihkan manual.", kunci)

    def lokasi(self, kunci: str) -> Path | None:
        jalur = self._jalur(kunci)
        return jalur if jalur is not None and jalur.is_file() else None

    def tautan_langsung(self, kunci: str, nama: str, tipe_isi: str, unduh: bool, detik: int) -> str | None:
        return None


def pilih_penyimpanan(p: Pengaturan) -> Penyimpanan:
    if p.penyimpanan == "r2":
        # Diimpor di sini supaya mode disk (dan uji lama) tidak perlu memuat boto3.
        from app.berkas_r2 import PenyimpananR2, buat_klien_r2

        return PenyimpananR2(buat_klien_r2(p), p.r2_bucket, buat_klien_r2(p, cepat=True))
    return PenyimpananDisk(FOLDER)


penyimpanan: Penyimpanan = pilih_penyimpanan(pengaturan)


def simpan_berkas(kunci: str, isi: BinaryIO, tipe_isi: str = "application/octet-stream") -> None:
    penyimpanan.simpan(kunci, isi, tipe_isi)


def hapus_berkas(kunci: str) -> None:
    penyimpanan.hapus(kunci)


def lokasi_berkas(kunci: str) -> Path | None:
    """Jalur file di disk. None di mode R2 (file dibuka langsung dari R2, bukan lewat /api/berkas)."""
    return penyimpanan.lokasi(kunci) if isinstance(penyimpanan, PenyimpananDisk) else None


def tanda_tangan(dokumen_id: int, sampai: int, unduh: bool) -> str:
    pesan = f"{dokumen_id}:{sampai}:{int(unduh)}".encode()
    return hmac.new(_KUNCI_TAUTAN, pesan, hashlib.sha256).hexdigest()


def tanda_sah(dokumen_id: int, sampai: int, unduh: bool, tanda: str, sekarang: int) -> bool:
    # Dibandingkan sebagai byte: compare_digest menolak teks non-ASCII dengan TypeError (jadi 500, bukan 403).
    harapan = tanda_tangan(dokumen_id, sampai, unduh).encode()
    return sekarang <= sampai and hmac.compare_digest(harapan, tanda.encode("utf-8", "replace"))
