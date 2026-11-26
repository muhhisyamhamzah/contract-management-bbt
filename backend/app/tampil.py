"""Mengubah baris database menjadi bentuk keluar API."""
from app.config import ZONA
from app.models import Akun, Dokumen, Kontrak
from app.schemas import AkunKeluar, CatatanNonaktif, DokumenKeluar, KetentuanSkema, KontrakKeluar


def ke_akun(a: Akun) -> AkunKeluar:
    nonaktif = None
    if a.nonaktif_alasan:
        nonaktif = CatatanNonaktif(
            alasan=a.nonaktif_alasan,
            keterangan=a.nonaktif_keterangan or "",
            waktu=a.nonaktif_waktu.astimezone(ZONA).isoformat() if a.nonaktif_waktu else "",
            oleh=a.nonaktif_oleh or "",
        )
    return AkunKeluar(
        id=str(a.id),
        nama=a.nama,
        email=a.email,
        jabatan=a.jabatan,
        peran=a.peran,
        aktif=a.aktif,
        nonaktif=nonaktif,
        email_notifikasi=a.email_notifikasi or None,
    )


def ke_dokumen(d: Dokumen) -> DokumenKeluar:
    return DokumenKeluar(
        id=str(d.id),
        nama=d.nama,
        jenis=d.jenis,
        ukuran=d.ukuran,
        tanggal=d.tanggal.isoformat(),
        tipe_isi=d.tipe_isi,
        versi=d.versi,
    )


def ke_kontrak(k: Kontrak) -> KontrakKeluar:
    return KontrakKeluar(
        id=str(k.id),
        nama=k.nama,
        penyedia=k.penyedia,
        nomor_pks=k.nomor_pks,
        tanggal_pks=k.tanggal_pks.isoformat(),
        tanggal_mulai=k.tanggal_mulai.isoformat(),
        tanggal_berakhir=k.tanggal_berakhir.isoformat(),
        nilai=k.nilai,
        ketentuan=KetentuanSkema(
            pengakhiran=k.ketentuan_pengakhiran,
            denda=k.ketentuan_denda,
            jaminan=k.ketentuan_jaminan,
            keterangan=k.ketentuan_keterangan,
        ),
        perpanjangan=k.perpanjangan,
        dokumen=[ke_dokumen(d) for d in k.dokumen],
        ditandai_selesai=k.ditandai_selesai,
        keterangan_selesai=k.keterangan_selesai,
        revisi=k.revisi,
    )
