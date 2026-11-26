"""Aturan kelola akun (fase 5): alasan nonaktif, email pengingat, dan penjaga akun.

Pesan sama dengan frontend (`src/lib/akun.ts`, `DialogTambahAkun.tsx`), supaya pengguna melihat kalimat yang sama
baik ditolak di browser maupun di server.
"""
import re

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
