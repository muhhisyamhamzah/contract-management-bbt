"""Versi data kontrak per dokumen (permintaan atasan, 20 Nov 2026). Padanan src/lib/versiKontrak.ts.

Setiap PKS dan adendum menyimpan data kontrak saat dokumen itu berlaku (kolom dokumen.versi), supaya halaman
Detail bisa menampilkan data lama di samping data terbaru.
"""
from app.models import Dokumen, Kontrak

JENIS_BERVERSI = ("PKS utama", "Adendum")


def ambil_versi(k: Kontrak) -> dict:
    """Isi VersiKontrak (camelCase, sama dengan src/types/kontrak.ts) dari data kontrak saat ini."""
    return {
        "nama": k.nama,
        "penyedia": k.penyedia,
        "nomorPks": k.nomor_pks,
        "tanggalPks": k.tanggal_pks.isoformat(),
        "tanggalMulai": k.tanggal_mulai.isoformat(),
        "tanggalBerakhir": k.tanggal_berakhir.isoformat(),
        "nilai": k.nilai,
        "ketentuan": {
            "pengakhiran": k.ketentuan_pengakhiran,
            "denda": k.ketentuan_denda,
            "jaminan": k.ketentuan_jaminan,
            "keterangan": k.ketentuan_keterangan,
        },
        "perpanjangan": k.perpanjangan,
    }


def simpan_versi_berlaku(k: Kontrak) -> None:
    """Sebelum data kontrak diganti oleh versi baru: versi yang sedang berlaku menyimpan datanya dulu
    (padanan simpanVersiBerlaku). Dokumen berversi terakhir yang belum punya versi diisi data saat ini."""
    berversi: list[Dokumen] = sorted(
        (d for d in k.dokumen if d.jenis in JENIS_BERVERSI), key=lambda d: (d.tanggal, d.id or 0)
    )
    if berversi and berversi[-1].versi is None:
        berversi[-1].versi = ambil_versi(k)
