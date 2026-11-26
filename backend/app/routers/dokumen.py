"""Tautan file dokumen (pratinjau dan unduh), meniru tautan bertanda tangan Cloudflare R2.

GET /api/dokumen/{id}/tautan (perlu masuk) membuat tautan yang berlaku `tautan_menit` menit.
GET /api/berkas/{id} (tanpa token, karena dibuka browser lewat <iframe>/<a>) hanya melayani tautan yang tanda
tangannya sah dan belum kedaluwarsa.

Semua jenis file boleh diunggah, tapi hanya PDF dan gambar biasa yang boleh tampil langsung di browser. Selain itu
selalu diunduh sebagai lampiran (application/octet-stream), supaya file HTML atau SVG tidak dijalankan.
"""
import time
from datetime import datetime
from urllib.parse import quote

from fastapi import APIRouter, Depends, Request
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from app import berkas
from app.config import ZONA, pengaturan
from app.database import ambil_db
from app.deps import akun_masuk
from app.galat import GalatApi
from app.models import Akun, Dokumen
from app.schemas import TautanKeluar

router = APIRouter(tags=["Dokumen"])

JENIS_TAMPIL_LANGSUNG = {"application/pdf", "image/png", "image/jpeg", "image/gif", "image/webp"}

_TIDAK_ADA = "File tidak ditemukan. Mungkin kontraknya sudah dihapus."


def sekarang_detik() -> int:
    return int(time.time())


@router.get("/api/dokumen/{id}/tautan", response_model=TautanKeluar)
def tautan(id: int, request: Request, unduh: bool = False, db: Session = Depends(ambil_db), _: Akun = Depends(akun_masuk)):
    if db.get(Dokumen, id) is None:
        raise GalatApi(404, "TIDAK_DITEMUKAN", _TIDAK_ADA)
    sampai = sekarang_detik() + pengaturan.tautan_menit * 60
    tanda = berkas.tanda_tangan(id, sampai, unduh)
    url = request.url_for("ambil_berkas", dokumen_id=id).include_query_params(
        sampai=sampai, unduh=int(unduh), tanda=tanda
    )
    return TautanKeluar(url=str(url), berlaku_sampai=datetime.fromtimestamp(sampai, ZONA).isoformat())


def _disposisi(jenis: str, nama: str) -> str:
    cadangan = "".join(c if 32 <= ord(c) < 127 and c not in '"\\' else "_" for c in nama)
    return f"{jenis}; filename=\"{cadangan}\"; filename*=UTF-8''{quote(nama, safe='')}"


@router.get("/api/berkas/{dokumen_id}", name="ambil_berkas")
def ambil_berkas(dokumen_id: int, sampai: int = 0, unduh: int = 0, tanda: str = "", db: Session = Depends(ambil_db)):
    if not berkas.tanda_sah(dokumen_id, sampai, bool(unduh), tanda, sekarang_detik()):
        raise GalatApi(
            403, "TAUTAN_TIDAK_BERLAKU", "Tautan file sudah kedaluwarsa atau tidak sah. Buka lagi dari halaman kontrak."
        )
    d = db.get(Dokumen, dokumen_id)
    lokasi = berkas.lokasi_berkas(d.kunci_berkas) if d else None
    if d is None or lokasi is None:
        raise GalatApi(404, "TIDAK_DITEMUKAN", _TIDAK_ADA)
    aman = d.tipe_isi in JENIS_TAMPIL_LANGSUNG
    disposisi = "inline" if aman and not unduh else "attachment"
    headers = {
        "Content-Disposition": _disposisi(disposisi, d.nama),
        "X-Content-Type-Options": "nosniff",
        "Cache-Control": "private, no-store",
    }
    # Penampil PDF bawaan Chrome menolak dokumen yang di-sandbox, jadi PDF yang tampil langsung tanpa CSP sandbox.
    # PDF tetap dikirim sebagai application/pdf dengan nosniff, jadi tidak bisa dijalankan sebagai halaman web.
    if not (disposisi == "inline" and d.tipe_isi == "application/pdf"):
        headers["Content-Security-Policy"] = "sandbox"
    return FileResponse(lokasi, media_type=d.tipe_isi if aman else "application/octet-stream", headers=headers)
