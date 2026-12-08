"""Riwayat perubahan, terbaru dulu, per halaman dengan kursor (rancangan bagian 4 "Riwayat").

Pengguna biasa hanya menerima riwayat kontrak; riwayat akun (aksi "akun") hanya untuk admin (keputusan tim).
"""
from fastapi import APIRouter, Depends, Query
from fastapi.responses import JSONResponse
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import ZONA
from app.database import ambil_db
from app.deps import akun_masuk
from app.models import Akun, Riwayat
from app.schemas import CatatanRiwayatKeluar, HalamanRiwayat

router = APIRouter(prefix="/api/riwayat", tags=["Riwayat"])


def ke_catatan(r: Riwayat) -> CatatanRiwayatKeluar:
    return CatatanRiwayatKeluar(
        id=str(r.id),
        waktu=r.waktu.astimezone(ZONA).isoformat(),
        oleh=r.oleh_nama,
        aksi=r.aksi,
        rincian=r.rincian,
        kontrak_id=str(r.kontrak_id) if r.kontrak_id is not None else None,
    )


@router.get("", response_model=HalamanRiwayat)
def daftar(
    kontrak_id: int | None = Query(None, alias="kontrakId"),
    sebelum: int | None = None,
    batas: int = Query(20, ge=1, le=100),
    db: Session = Depends(ambil_db),
    akun: Akun = Depends(akun_masuk),
):
    q = select(Riwayat).order_by(Riwayat.id.desc()).limit(batas + 1)
    if kontrak_id is not None:
        q = q.where(Riwayat.kontrak_id == kontrak_id)
    if sebelum is not None:
        q = q.where(Riwayat.id < sebelum)
    if akun.peran != "admin":
        q = q.where(Riwayat.aksi != "akun")
    baris = db.scalars(q).all()
    halaman = baris[:batas]
    berikutnya = str(halaman[-1].id) if len(baris) > batas else None
    isi = HalamanRiwayat(data=[ke_catatan(r) for r in halaman], berikutnya=berikutnya)
    # kontrakId yang kosong tidak dikirim, tapi `berikutnya: null` tetap dikirim.
    badan = isi.model_dump(mode="json", by_alias=True)
    for c in badan["data"]:
        if c["kontrakId"] is None:
            del c["kontrakId"]
    return JSONResponse(badan)
