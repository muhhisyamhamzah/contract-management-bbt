"""Penyimpanan tiruan di memori, untuk menguji router dan skrip tanpa disk dan tanpa R2."""
from typing import BinaryIO


class PenyimpananMemori:
    def __init__(self) -> None:
        self.isi: dict[str, bytes] = {}
        self.tipe: dict[str, str] = {}
        self.dihapus: list[str] = []
        # Diisi uji untuk meniru R2 yang mati: simpan() melempar galat ini.
        self.gagal_simpan: Exception | None = None

    def simpan(self, kunci: str, isi: BinaryIO, tipe_isi: str) -> None:
        if self.gagal_simpan is not None:
            raise self.gagal_simpan
        self.isi[kunci] = isi.read()
        self.tipe[kunci] = tipe_isi

    def hapus(self, kunci: str) -> None:
        self.isi.pop(kunci, None)
        self.tipe.pop(kunci, None)
        self.dihapus.append(kunci)

    def tautan_langsung(self, kunci: str, nama: str, tipe_isi: str, unduh: bool, detik: int) -> str | None:
        return f"https://r2.contoh/{kunci}?unduh={int(unduh)}&detik={detik}"

    def ada(self, kunci: str) -> bool:
        return kunci in self.isi
