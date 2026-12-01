"""Jadwal dan isi pengingat 3, 2, 1 bulan di backend (rancangan bagian 6).

Padanan persis dari website: geser_bulan = geserBulan (src/lib/format.ts), susun_notifikasi = susunNotifikasi
(src/lib/notifikasi.ts), dan susun_email = DialogContohEmail. Id notifikasi harus sama, karena status dibaca disimpan
per id dan website memakai id yang sama.
"""
import calendar
from collections.abc import Iterable
from dataclasses import dataclass
from datetime import date
from typing import Literal

from app.config import pengaturan
from app.format import format_tanggal
from app.models import Kontrak

# Tahap pengingat (bulan kalender sebelum kontrak habis), dari yang paling awal. Sama dengan TAHAP_PENGINGAT_BULAN.
TAHAP = (3, 2, 1)
# Berapa hari ke belakang notifikasi masih ditampilkan. Sama dengan BATAS_HARI_NOTIFIKASI.
BATAS_HARI_NOTIFIKASI = 120
NAMA_APLIKASI = "Contract Management BBT"


@dataclass(frozen=True)
class Notifikasi:
    id: str
    judul: str
    isi: str
    tanggal: date
    kontrak_id: int
    jenis: Literal["pengingat", "lewat"]
    tahap: int | None
    tanggal_berakhir: date


def geser_bulan(t: date, bulan: int) -> date:
    """Geser sekian bulan kalender. Tanggal yang tidak ada di bulan tujuan menjadi hari terakhir bulan itu."""
    indeks = t.year * 12 + (t.month - 1) + bulan
    tahun, bulan_tujuan = divmod(indeks, 12)
    hari_terakhir = calendar.monthrange(tahun, bulan_tujuan + 1)[1]
    return date(tahun, bulan_tujuan + 1, min(t.day, hari_terakhir))


def susun_notifikasi(daftar: Iterable[Kontrak], hari_ini: date) -> list[Notifikasi]:
    """Satu notifikasi per kontrak: "sudah lewat", atau tahap pengingat terbaru yang tanggalnya sudah tiba."""
    hasil: list[Notifikasi] = []
    for k in daftar:
        if k.ditandai_selesai:
            continue
        akhir = k.tanggal_berakhir
        if akhir < hari_ini:
            hasil.append(Notifikasi(
                id=f"{k.id}-lewat-{akhir.isoformat()}",
                judul="Kontrak sudah lewat",
                isi=f'"{k.nama}" belum diperpanjang atau ditandai selesai.',
                tanggal=akhir, kontrak_id=k.id, jenis="lewat", tahap=None, tanggal_berakhir=akhir,
            ))
            continue
        tiba = [(b, geser_bulan(akhir, -b)) for b in TAHAP if geser_bulan(akhir, -b) <= hari_ini]
        if tiba:
            bulan, tanggal = tiba[-1]
            hasil.append(Notifikasi(
                id=f"{k.id}-tahap-{bulan}-{akhir.isoformat()}",
                judul=f"Pengingat {bulan} bulan",
                isi=f'"{k.nama}" habis {format_tanggal(akhir)}.',
                tanggal=tanggal, kontrak_id=k.id, jenis="pengingat", tahap=bulan, tanggal_berakhir=akhir,
            ))
    hasil = [n for n in hasil if (n.tanggal - hari_ini).days >= -BATAS_HARI_NOTIFIKASI]
    # Terbaru dulu; urutan stabil untuk tanggal yang sama (sama dengan sort di website).
    return sorted(hasil, key=lambda n: n.tanggal, reverse=True)


def susun_email(nama: str, daftar: list[Notifikasi]) -> tuple[str, str]:
    """Subjek dan isi teks email pengingat, sama dengan contoh di halaman Profil (DialogContohEmail)."""
    subjek = f"Pengingat kontrak: {len(daftar)} kontrak perlu diurus"
    baris = [f"Halo {nama},", "", "Kontrak berikut perlu diperpanjang, diadendum, atau ditandai selesai:", ""]
    baris += [f"- {n.judul} ({format_tanggal(n.tanggal)}): {n.isi}" for n in daftar]
    baris += ["", f"Buka {NAMA_APLIKASI} dan masuk dengan email kantor untuk melihat rinciannya."]
    if pengaturan.daftar_asal:
        baris.append(pengaturan.daftar_asal[0])
    return subjek, "\n".join(baris)
