"""Aturan kelola akun (fase 5): alasan nonaktif, email pengingat, dan penjaga akun.

Pesan sama dengan frontend (`src/lib/akun.ts`, `DialogTambahAkun.tsx`), supaya pengguna melihat kalimat yang sama
baik ditolak di browser maupun di server.
"""
import re

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.galat import GalatApi
from app.models import Akun

# Pilihan alasan saat admin menonaktifkan akun (Hisyam 19 Nov 2026, [ASUMSI] daftar usulan).
# Satu-satunya daftar: frontend memintanya lewat GET /api/akun/alasan-nonaktif.
ALASAN_NONAKTIF: tuple[str, ...] = (
    "Pindah divisi atau unit",
    "Keluar dari kantor (resign atau pensiun)",
    "Masa kerja atau magang selesai",
    "Cuti panjang",
    "Lainnya",
)

POLA_EMAIL = r"^[^\s@]+@[^\s@]+\.[^\s@]+$"


def email_sah(teks: str) -> bool:
    return re.fullmatch(POLA_EMAIL, teks) is not None


def cek_email_notifikasi(teks: str, email_kantor: str) -> str:
    """Pesan kesalahan email pengingat, atau "" kalau sah. Kosong boleh (= email kantor)."""
    isi = teks.strip()
    if not isi:
        return ""
    if not email_sah(isi):
        return "Format email belum benar, misalnya nama.anda@gmail.com."
    if isi.lower() == email_kantor.strip().lower():
        return "Ini sama dengan email kantor. Isi email pribadi, atau kosongkan."
    return ""


def cari_akun(db: Session, id: int) -> Akun:
    """Akun dengan baris terkunci sampai transaksi selesai. Tidak ada: 404."""
    akun = db.get(Akun, id, with_for_update=True)
    if akun is None:
        raise GalatApi(404, "TIDAK_DITEMUKAN", "Akun tidak ditemukan. Mungkin sudah dihapus admin lain.")
    return akun


def tolak_akun_sendiri(oleh: Akun, target: Akun) -> None:
    """Admin tidak bisa menonaktifkan, menghapus, atau mereset sandi akunnya sendiri dari menu Admin."""
    if oleh.id == target.id:
        raise GalatApi(409, "AKUN_SENDIRI", "Akun Anda sendiri tidak bisa diubah dari menu ini. Pakai halaman Profil.")


def pastikan_admin_tersisa(db: Session, target: Akun) -> None:
    """Sebelum menonaktifkan admin: harus tetap ada admin aktif selain `target`.

    Baris admin aktif dikunci dulu (FOR UPDATE), jadi dua admin yang saling menonaktifkan pada saat bersamaan
    diproses bergantian, dan yang kedua melihat hasil yang pertama.
    """
    aktif = db.scalars(
        select(Akun).where(Akun.peran == "admin", Akun.aktif.is_(True)).order_by(Akun.id).with_for_update()
    ).all()
    if not any(a.id != target.id for a in aktif):
        raise GalatApi(409, "ADMIN_TERAKHIR", "Harus ada minimal satu admin aktif. Buat atau aktifkan admin lain dulu.")
