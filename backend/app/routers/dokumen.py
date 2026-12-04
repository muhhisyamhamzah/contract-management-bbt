"""Tautan file dokumen (pratinjau dan unduh).

GET /api/dokumen/{id}/tautan (perlu masuk) membuat tautan yang berlaku `tautan_menit` menit.
GET /api/berkas/{id} (mode disk; tanpa token, karena dibuka browser lewat <iframe>/<a>) hanya melayani tautan yang
tanda tangannya sah dan belum kedaluwarsa. Di mode R2 tautan langsung menuju R2, dan /api/berkas menjawab 404.

Semua jenis file boleh diunggah, tapi hanya PDF dan gambar biasa yang boleh tampil langsung di browser
(aturannya di berkas.aturan_tampil, dipakai juga untuk tautan R2).
"""
import time
from datetime import datetime
from urllib.parse import urlencode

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

_TIDAK_ADA = "File tidak ditemukan. Mungkin kontraknya sudah dihapus."


def sekarang_detik() -> int:
    return int(time.time())


@router.get("/api/dokumen/{id}/tautan", response_model=TautanKeluar)
def tautan(id: int, request: Request, unduh: bool = False, db: Session = Depends(ambil_db), _: Akun = Depends(akun_masuk)):
    d = db.get(Dokumen, id)
    if d is None:
        raise GalatApi(404, "TIDAK_DITEMUKAN", _TIDAK_ADA)
    detik = pengaturan.tautan_menit * 60
    sampai = sekarang_detik() + detik
    # Mode R2: tautan langsung ke R2. Mode disk: tautan ke GET /api/berkas yang ditandatangani di sini.
    url = berkas.penyimpanan.tautan_langsung(d.kunci_berkas, d.nama, d.tipe_isi, unduh, detik)
    if url is None:
        tanda = berkas.tanda_tangan(id, sampai, unduh)
        # Jalur relatif, bukan alamat lengkap (4 Des 2026): di server, Nginx meneruskan ke 127.0.0.1:8000, jadi
        # request.url_for bisa menghasilkan alamat internal. Frontend menambahkan alamatnya (alamatTautan di api.ts).
        jalur = request.app.url_path_for("ambil_berkas", dokumen_id=id)
        url = f"{jalur}?{urlencode({'sampai': sampai, 'unduh': int(unduh), 'tanda': tanda})}"
    return TautanKeluar(url=url, berlaku_sampai=datetime.fromtimestamp(sampai, ZONA).isoformat())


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
    tampilan = berkas.aturan_tampil(d.tipe_isi, bool(unduh))
    headers = {
        "Content-Disposition": berkas.disposisi_header(tampilan.disposisi, d.nama),
        "X-Content-Type-Options": "nosniff",
        "Cache-Control": "private, no-store",
    }
    if tampilan.sandbox:
        headers["Content-Security-Policy"] = "sandbox"
    return FileResponse(lokasi, media_type=tampilan.media_type, headers=headers)
