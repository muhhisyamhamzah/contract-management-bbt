"""Notifikasi lonceng yang sudah dibaca, per akun (rancangan bagian 4).

Isi notifikasi tetap disusun website dari daftar kontrak (susunNotifikasi). Backend hanya menyimpan id yang sudah
dibaca, supaya status dibaca sama di HP dan laptop.
"""
from fastapi import APIRouter, Depends, Response
from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.database import ambil_db
from app.deps import akun_masuk
from app.models import Akun, NotifikasiDibaca
from app.schemas import IsianDibaca

router = APIRouter(prefix="/api/notifikasi", tags=["Notifikasi"])


@router.get("/dibaca", response_model=list[str])
def daftar_dibaca(db: Session = Depends(ambil_db), akun: Akun = Depends(akun_masuk)):
    return db.scalars(select(NotifikasiDibaca.kunci).where(NotifikasiDibaca.akun_id == akun.id)).all()


@router.post("/dibaca", status_code=204)
def tandai_dibaca(isi: IsianDibaca, db: Session = Depends(ambil_db), akun: Akun = Depends(akun_masuk)):
    # Unik (akun_id, kunci) menahan kiriman ganda; id ganda dalam satu kiriman dibuang dulu.
    kunci = list(dict.fromkeys(isi.ids))
    if kunci:
        db.execute(
            insert(NotifikasiDibaca)
            .values([{"akun_id": akun.id, "kunci": k} for k in kunci])
            .on_conflict_do_nothing(index_elements=["akun_id", "kunci"])
        )
        db.commit()
    return Response(status_code=204)
