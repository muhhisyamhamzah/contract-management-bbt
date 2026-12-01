"""Format teks Indonesia untuk kalimat riwayat. Padanan src/lib/format.ts (hasilnya harus sama persis)."""
from datetime import date, datetime

from app.config import ZONA

_BULAN = (
    "Januari", "Februari", "Maret", "April", "Mei", "Juni",
    "Juli", "Agustus", "September", "Oktober", "November", "Desember",
)
_BULAN_SINGKAT = ("Jan", "Feb", "Mar", "Apr", "Mei", "Jun", "Jul", "Agu", "Sep", "Okt", "Nov", "Des")


def format_rupiah(nilai: int) -> str:
    """1500000000 -> "Rp 1.500.000.000" (sama dengan formatRupiah)."""
    return "Rp " + f"{nilai:,}".replace(",", ".")


def format_tanggal(t: date) -> str:
    """date(2026, 12, 13) -> "13 Desember 2026" (sama dengan formatTanggal)."""
    return f"{t.day} {_BULAN[t.month - 1]} {t.year}"


def format_tanggal_singkat(t: date) -> str:
    """date(2026, 12, 13) -> "13 Des 2026" (sama dengan formatTanggalSingkat)."""
    return f"{t.day} {_BULAN_SINGKAT[t.month - 1]} {t.year}"


def hari_ini() -> date:
    """Tanggal hari ini di WIB."""
    return datetime.now(ZONA).date()
