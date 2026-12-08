"""Kelola akun oleh admin (fase 5). Rancangan: docs/RANCANGAN-BACKEND.md bagian 4 "Akun (admin)".

Setiap perubahan dicatat di riwayat dengan aksi "akun" (hanya terlihat admin). Kata sandi sementara hanya ada di
jawaban tambah akun dan reset sandi; tidak pernah di riwayat, log, atau daftar akun.
"""
from datetime import datetime

from fastapi import APIRouter, Depends, Response
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.aturan_akun import (
    ALASAN_NONAKTIF,
    cari_akun,
    cek_email_notifikasi,
    email_sah,
    kunci_admin_aktif,
    pastikan_admin_tersisa,
    tolak_akun_sendiri,
)
from app.batas_masuk import buka_kunci
from app.config import ZONA
from app.database import ambil_db
from app.deps import akun_masuk, wajib_admin
from app.galat import GalatApi
from app.models import Akun
from app.riwayat import catat_riwayat
from app.schemas import AkunKeluar, HasilAkunBaru, IsianAkunBaru, IsianEmailNotifikasi, IsianNonaktif, SandiSementara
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


@router.post("/{id}/reset-sandi", response_model=SandiSementara)
def reset_sandi(id: int, db: Session = Depends(ambil_db), oleh: Akun = Depends(wajib_admin)):
    """Kata sandi sementara baru. Token lama pemilik akun langsung tidak berlaku (sidik sandi berubah).
    Akun yang terkunci karena salah sandi ikut dibuka, supaya kata sandi sementara bisa langsung dipakai."""
    akun = cari_akun(db, id)
    tolak_akun_sendiri(oleh, akun)
    sandi = buat_sandi_sementara()
    akun.password_hash = acak_sandi(sandi)
    buka_kunci(db, akun)
    catat_riwayat(db, oleh, "akun", f"Mereset kata sandi {akun.nama}")
    db.commit()
    return SandiSementara(sandi_sementara=sandi)


@router.post("/{id}/nonaktifkan", response_model=AkunKeluar, response_model_exclude_none=True)
def nonaktifkan(id: int, isi: IsianNonaktif, db: Session = Depends(ambil_db), oleh: Akun = Depends(wajib_admin)):
    # Urutan kunci: semua admin aktif dulu (berurutan id), baru akun target. Lihat kunci_admin_aktif.
    kunci_admin_aktif(db)
    akun = cari_akun(db, id)
    tolak_akun_sendiri(oleh, akun)
    if isi.alasan not in ALASAN_NONAKTIF:
        raise galat_isian({"alasan": "Pilih alasan dari daftar."})
    if not akun.aktif:
        raise GalatApi(409, "SUDAH_NONAKTIF", "Akun ini sudah nonaktif.")
    if akun.peran == "admin":
        pastikan_admin_tersisa(db, akun)
    keterangan = isi.keterangan.strip()
    akun.aktif = False
    akun.nonaktif_alasan = isi.alasan
    akun.nonaktif_keterangan = keterangan or None
    akun.nonaktif_waktu = datetime.now(ZONA)
    akun.nonaktif_oleh = oleh.nama
    tambahan = f" ({keterangan})" if keterangan else ""
    catat_riwayat(db, oleh, "akun", f"Menonaktifkan akun {akun.nama}. Alasan: {isi.alasan}{tambahan}")
    db.commit()
    db.refresh(akun)
    return ke_akun(akun)


@router.post("/{id}/aktifkan", response_model=AkunKeluar, response_model_exclude_none=True)
def aktifkan(id: int, db: Session = Depends(ambil_db), oleh: Akun = Depends(wajib_admin)):
    akun = cari_akun(db, id)
    if akun.aktif:
        raise GalatApi(409, "SUDAH_AKTIF", "Akun ini sudah aktif.")
    akun.aktif = True
    # Catatan nonaktif dikosongkan; jejaknya tetap ada di riwayat.
    akun.nonaktif_alasan = akun.nonaktif_keterangan = akun.nonaktif_oleh = None
    akun.nonaktif_waktu = None
    catat_riwayat(db, oleh, "akun", f"Mengaktifkan akun {akun.nama}")
    db.commit()
    db.refresh(akun)
    return ke_akun(akun)


@router.delete("/{id}", status_code=204)
def hapus(id: int, db: Session = Depends(ambil_db), oleh: Akun = Depends(wajib_admin)):
    """Hapus permanen, hanya akun nonaktif. Sudah tidak ada: tetap 204, supaya aman diulang.

    Riwayat lama milik akun ini tetap ada: nama disimpan sebagai teks, oleh_id menjadi NULL (ON DELETE SET NULL).
    """
    akun = db.get(Akun, id, with_for_update=True)
    if akun is None:
        return Response(status_code=204)
    tolak_akun_sendiri(oleh, akun)
    if akun.aktif:
        raise GalatApi(409, "AKUN_MASIH_AKTIF", "Nonaktifkan akun ini dulu sebelum menghapusnya.")
    alasan = f" Alasan nonaktif: {akun.nonaktif_alasan}." if akun.nonaktif_alasan else ""
    catat_riwayat(db, oleh, "akun", f"Menghapus akun {akun.nama} ({akun.email}).{alasan}")
    db.delete(akun)
    db.commit()
    return Response(status_code=204)


@router.put("/{id}/email-notifikasi", response_model=AkunKeluar, response_model_exclude_none=True)
def ubah_email_notifikasi(
    id: int, isi: IsianEmailNotifikasi, db: Session = Depends(ambil_db), oleh: Akun = Depends(akun_masuk)
):
    """Email pengingat diatur pemilik akun (Profil) atau admin. Perubahan dicatat di riwayat."""
    if oleh.peran != "admin" and oleh.id != id:
        raise GalatApi(403, "KHUSUS_ADMIN", "Hanya admin yang bisa mengatur email pengingat akun lain.")
    akun = cari_akun(db, id)
    baru = isi.email_notifikasi.strip()
    if pesan := cek_email_notifikasi(baru, akun.email):
        raise galat_isian({"emailNotifikasi": pesan})
    if (akun.email_notifikasi or "") != baru:
        akun.email_notifikasi = baru or None
        rincian = (
            f"Mengatur email pengingat {akun.nama} ke {baru}"
            if baru
            else f"Mengembalikan email pengingat {akun.nama} ke email kantor"
        )
        catat_riwayat(db, oleh, "akun", rincian)
        db.commit()
        db.refresh(akun)
    return ke_akun(akun)
