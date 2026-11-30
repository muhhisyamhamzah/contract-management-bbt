"""Memindahkan file kontrak lama dari folder disk (backend/berkas) ke Cloudflare R2.

Cara pakai, setelah backend/.env berisi PENYIMPANAN=r2 dan empat kunci R2:
    python pindah_berkas_ke_r2.py

Aman diulang: file yang sudah ada di R2 dilewati. File di disk TIDAK dihapus; hapus sendiri setelah
pratinjau dan unduh di website sudah dicek berjalan dari R2.
"""
import sys
from dataclasses import dataclass, field
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.orm import Session

from app import berkas
from app.config import pengaturan
from app.models import Dokumen


@dataclass
class Laporan:
    dipindah: int = 0
    sudah_ada: int = 0
    # Kunci dokumen yang barisnya ada di database tapi filenya tidak ada di disk.
    hilang: list[str] = field(default_factory=list)


def pindahkan(db: Session, sumber: berkas.PenyimpananDisk, tujuan) -> Laporan:
    """Menyalin setiap file dokumen dari `sumber` ke `tujuan` (yang punya ada() dan simpan())."""
    lap = Laporan()
    for d in db.scalars(select(Dokumen).order_by(Dokumen.id)):
        if tujuan.ada(d.kunci_berkas):
            lap.sudah_ada += 1
            continue
        lokasi: Path | None = sumber.lokasi(d.kunci_berkas)
        if lokasi is None:
            lap.hilang.append(d.kunci_berkas)
            continue
        with lokasi.open("rb") as isi:
            tujuan.simpan(d.kunci_berkas, isi, d.tipe_isi)
        lap.dipindah += 1
    return lap


def main() -> None:
    if pengaturan.penyimpanan != "r2":
        sys.exit("Isi PENYIMPANAN=r2 dan empat kunci R2 di backend/.env dulu, lalu jalankan lagi.")
    from app.database import SesiLokal

    with SesiLokal() as db:
        lap = pindahkan(db, berkas.PenyimpananDisk(berkas.FOLDER), berkas.penyimpanan)
    print(f"Dipindah: {lap.dipindah}, sudah ada: {lap.sudah_ada}, hilang: {len(lap.hilang)}")
    for kunci in lap.hilang:
        print(f"  File tidak ada di disk: {kunci}")


if __name__ == "__main__":
    main()
