"""Kelola akun oleh admin (fase 5). Rancangan: docs/RANCANGAN-BACKEND.md bagian 4 "Akun (admin)".

Setiap perubahan dicatat di riwayat dengan aksi "akun" (hanya terlihat admin). Kata sandi sementara hanya ada di
jawaban tambah akun dan reset sandi; tidak pernah di riwayat, log, atau daftar akun.
"""
from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.aturan_akun import ALASAN_NONAKTIF, cek_email_notifikasi, email_sah
from app.database import ambil_db
from app.deps import wajib_admin
from app.galat import GalatApi
from app.models import Akun
from app.riwayat import catat_riwayat
from app.schemas import AkunKeluar, HasilAkunBaru, IsianAkunBaru
from app.security import acak_sandi, buat_sandi_sementara
from app.tampil import ke_akun
from app.unggahan import galat_isian

router = APIRouter(prefix="/api/akun", tags=["Akun"])

PESAN_EMAIL_ADA = "Email ini sudah punya akun. Pakai Reset sandi kalau pemiliknya lupa kata sandi."


def _email_sudah_ada() -> GalatApi:
    return GalatApi(409, "EMAIL_SUDAH_ADA", PESAN_EMAIL_ADA, kolom={"email": PESAN_EMAIL_ADA})


def _sebutan_peran(peran: str) -> str:
    return "Admin" if peran == "admin" else "Pengguna"


@router.get("", response_model=list[AkunKeluar], response_model_exclude_none=True)
def daftar(db: Session = Depends(ambil_db), _: Akun = Depends(wajib_admin)):
    return [ke_akun(a) for a in db.scalars(select(Akun).order_by(Akun.id))]


@router.get("/alasan-nonaktif", response_model=list[str])
def alasan_nonaktif(_: Akun = Depends(wajib_admin)):
    return list(ALASAN_NONAKTIF)


@router.post("", status_code=201, response_model=HasilAkunBaru, response_model_exclude_none=True)
def tambah(isi: IsianAkunBaru, db: Session = Depends(ambil_db), oleh: Akun = Depends(wajib_admin)):
    nama, jabatan = isi.nama.strip(), isi.jabatan.strip()
    email = isi.email.strip().lower()
    email_pengingat = (isi.email_notifikasi or "").strip()

    kolom: dict[str, str] = {}
    if not nama:
        kolom["nama"] = "Isi nama lengkap pemilik akun."
    if not email:
        kolom["email"] = "Isi email kantor, misalnya nama@banktanah.id."
    elif not email_sah(email):
        kolom["email"] = "Format email belum benar, misalnya nama@banktanah.id."
    if not jabatan:
        kolom["jabatan"] = "Isi jabatan, misalnya Tim Pengadaan."
    if email and email_sah(email) and (pesan := cek_email_notifikasi(email_pengingat, email)):
        kolom["emailNotifikasi"] = pesan
    if kolom:
        raise galat_isian(kolom)

    if db.scalar(select(func.count()).select_from(Akun).where(Akun.email == email)):
        raise _email_sudah_ada()

    sandi = buat_sandi_sementara()
    akun = Akun(
        nama=nama,
        email=email,
        jabatan=jabatan,
        peran=isi.peran,
        email_notifikasi=email_pengingat or None,
        password_hash=acak_sandi(sandi),
    )
    db.add(akun)
    catat_riwayat(db, oleh, "akun", f"Membuat akun {nama} ({_sebutan_peran(isi.peran)})")
    try:
        db.commit()
    except IntegrityError as e:
        # Dua admin membuat email yang sama bersamaan: unik di database yang menentukan.
        db.rollback()
        if "uq_akun_email" in str(e.orig):
            raise _email_sudah_ada() from None
        raise
    db.refresh(akun)
    return HasilAkunBaru(akun=ke_akun(akun), sandi_sementara=sandi)
