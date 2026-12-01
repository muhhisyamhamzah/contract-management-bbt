"""Langganan Web Push (rancangan bagian 4). Pengirimannya ada di app/kirim_push.py dan kirim_pengingat.py.

Satu baris per browser (endpoint unik). Browser yang sama dipakai akun lain: langganannya dipindah ke akun yang
sedang masuk, supaya pengingat tidak muncul untuk akun yang sudah keluar dari browser itu.
"""
from fastapi import APIRouter, Depends, Response
from sqlalchemy import delete
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app import config
from app.database import ambil_db
from app.deps import akun_masuk
from app.models import Akun, LanggananPush
from app.schemas import IsianHapusLangganan, IsianLangganan, KunciPublikKeluar

router = APIRouter(prefix="/api/push", tags=["Web Push"])


@router.get("/kunci-publik", response_model=KunciPublikKeluar)
def kunci_publik(_: Akun = Depends(akun_masuk)):
    p = config.pengaturan
    return KunciPublikKeluar(kunci=p.vapid_publik if p.push_aktif else None)


@router.post("/langganan", status_code=204)
def simpan_langganan(isi: IsianLangganan, db: Session = Depends(ambil_db), akun: Akun = Depends(akun_masuk)):
    baru = {"akun_id": akun.id, "endpoint": isi.endpoint, "p256dh": isi.keys.p256dh, "auth": isi.keys.auth}
    q = insert(LanggananPush).values(**baru)
    db.execute(
        q.on_conflict_do_update(
            index_elements=["endpoint"],
            set_={"akun_id": q.excluded.akun_id, "p256dh": q.excluded.p256dh, "auth": q.excluded.auth},
        )
    )
    db.commit()
    return Response(status_code=204)


@router.delete("/langganan", status_code=204)
def hapus_langganan(isi: IsianHapusLangganan, db: Session = Depends(ambil_db), akun: Akun = Depends(akun_masuk)):
    db.execute(delete(LanggananPush).where(LanggananPush.endpoint == isi.endpoint, LanggananPush.akun_id == akun.id))
    db.commit()
    return Response(status_code=204)
