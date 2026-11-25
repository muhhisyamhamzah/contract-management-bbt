"""Kontrak: daftar, detail, tambah, ubah, hapus, selesai, adendum (rancangan bagian 4 "Kontrak" dan bagian 5).

Kalimat riwayat sama dengan purwarupa (src/components/PenyediaData.tsx). Aturan isian sama dengan
src/lib/formKontrak.ts, supaya pesan di website dan dari server tidak berbeda.
"""
import logging
from datetime import date

from fastapi import APIRouter, Depends, File, Form, UploadFile
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, selectinload

from app import berkas
from app.database import ambil_db
from app.deps import akun_masuk
from app.format import hari_ini
from app.galat import GalatApi
from app.models import NILAI_MAKS, Akun, Dokumen, Kontrak
from app.riwayat import catat_riwayat
from app.schemas import IsianKontrakBaru, KontrakKeluar
from app.tampil import ke_kontrak
from app.unggahan import BerkasMasuk, baca_berkas, baca_data, galat_isian
from app.versi import ambil_versi

log = logging.getLogger(__name__)

router = APIRouter(prefix="/api/kontrak", tags=["Kontrak"])

PESAN_TIDAK_ADA = "Kontrak tidak ditemukan. Mungkin sudah dihapus."


def ambil_kontrak_atau_404(db: Session, id: int, kunci: bool = False) -> Kontrak:
    q = select(Kontrak).where(Kontrak.id == id).options(selectinload(Kontrak.dokumen))
    if kunci:
        # Perubahan pada kontrak yang sama diproses satu per satu (dilepas saat commit).
        q = q.with_for_update(of=Kontrak)
    k = db.scalars(q).first()
    if k is None:
        raise GalatApi(404, "TIDAK_DITEMUKAN", PESAN_TIDAK_ADA)
    return k


def cek_isian(
    nama: str, penyedia: str, nomor_pks: str, tanggal_mulai: date, tanggal_berakhir: date, nilai: int
) -> dict[str, str]:
    """Pesan per kolom, sama dengan periksaForm di src/lib/formKontrak.ts. Teks sudah di-trim."""
    galat: dict[str, str] = {}
    if not nama:
        galat["nama"] = "Isi nama kontrak sesuai dokumen PKS."
    if not penyedia:
        galat["penyedia"] = "Isi nama penyedia, misalnya nama perusahaan."
    if not nomor_pks:
        galat["nomorPks"] = "Isi nomor PKS, misalnya 045/BBT/PKS/2026."
    if tanggal_berakhir <= tanggal_mulai:
        galat["tanggalBerakhir"] = "Tanggal akhir harus setelah tanggal awal kontrak."
    if nilai <= 0:
        galat["nilai"] = "Isi nilai kontrak dalam rupiah, lebih dari 0."
    elif nilai > NILAI_MAKS:
        galat["nilai"] = "Nilai kontrak paling banyak 15 digit."
    return galat


def _galat_nomor_dipakai(nama_lain: str) -> GalatApi:
    pesan = f'Nomor PKS ini sudah dipakai kontrak "{nama_lain}". Periksa lagi nomornya.'
    return GalatApi(409, "NOMOR_PKS_DIPAKAI", pesan, kolom={"nomorPks": pesan})


def cek_nomor_unik(db: Session, nomor_pks: str, kecuali_id: int | None) -> None:
    q = select(Kontrak.nama).where(Kontrak.nomor_pks == nomor_pks)
    if kecuali_id is not None:
        q = q.where(Kontrak.id != kecuali_id)
    lain = db.scalars(q).first()
    if lain is not None:
        raise _galat_nomor_dipakai(lain)


def galat_integritas(db: Session, e: IntegrityError, nomor_pks: str) -> Exception:
    """Nomor PKS bentrok karena dua orang menyimpan bersamaan: jadikan 409 yang sama dengan pengecekan biasa."""
    if "uq_kontrak_nomor_pks" in str(e.orig):
        lain = db.scalars(select(Kontrak.nama).where(Kontrak.nomor_pks == nomor_pks)).first()
        return _galat_nomor_dipakai(lain or "lain")
    return e


def simpan_dokumen_baru(
    db: Session, k: Kontrak, masuk: BerkasMasuk, jenis: str, akun: Akun, tanggal: date | None = None
) -> tuple[Dokumen, str]:
    """Menulis file ke penyimpanan lalu menambah barisnya. Mengembalikan (dokumen, kunci) supaya pemanggil bisa
    menghapus file kalau transaksi gagal."""
    kunci = berkas.buat_kunci(k.id)
    berkas.simpan_berkas(kunci, masuk.aliran)
    d = Dokumen(
        nama=masuk.nama,
        jenis=jenis,
        ukuran=masuk.ukuran,
        tipe_isi=masuk.tipe_isi,
        tanggal=tanggal or hari_ini(),
        kunci_berkas=kunci,
        diunggah_oleh=akun.id,
    )
    k.dokumen.append(d)
    return d, kunci


@router.get("", response_model=list[KontrakKeluar], response_model_exclude_none=True)
def daftar(db: Session = Depends(ambil_db), _: Akun = Depends(akun_masuk)):
    q = select(Kontrak).options(selectinload(Kontrak.dokumen)).order_by(Kontrak.tanggal_berakhir, Kontrak.id)
    return [ke_kontrak(k) for k in db.scalars(q)]


@router.get("/{id}", response_model=KontrakKeluar, response_model_exclude_none=True)
def detail(id: int, db: Session = Depends(ambil_db), _: Akun = Depends(akun_masuk)):
    return ke_kontrak(ambil_kontrak_atau_404(db, id))


@router.post("", status_code=201, response_model=KontrakKeluar, response_model_exclude_none=True)
def tambah(
    data: str | None = Form(None),
    filePks: UploadFile | None = File(None),  # noqa: N803 (nama field sama dengan frontend)
    db: Session = Depends(ambil_db),
    akun: Akun = Depends(akun_masuk),
):
    isi = baca_data(data, IsianKontrakBaru)
    nama, penyedia, nomor = isi.nama.strip(), isi.penyedia.strip(), isi.nomor_pks.strip()
    galat = cek_isian(nama, penyedia, nomor, isi.tanggal_mulai, isi.tanggal_berakhir, isi.nilai)
    if galat:
        raise galat_isian(galat)
    masuk = baca_berkas(filePks, "filePks", "Unggah file PKS sebagai bukti kontrak.")
    cek_nomor_unik(db, nomor, None)

    kunci: str | None = None
    try:
        k = Kontrak(
            nama=nama,
            penyedia=penyedia,
            nomor_pks=nomor,
            tanggal_pks=isi.tanggal_pks,
            tanggal_mulai=isi.tanggal_mulai,
            tanggal_berakhir=isi.tanggal_berakhir,
            nilai=isi.nilai,
            ketentuan_pengakhiran=isi.ketentuan.pengakhiran.strip(),
            ketentuan_denda=isi.ketentuan.denda.strip(),
            ketentuan_jaminan=isi.ketentuan.jaminan.strip(),
            ketentuan_keterangan=isi.ketentuan.keterangan.strip(),
            perpanjangan="belum",
            ditandai_selesai=False,
            keterangan_selesai="",
            revisi=1,
            dokumen=[],
        )
        db.add(k)
        db.flush()
        d, kunci = simpan_dokumen_baru(db, k, masuk, "PKS utama", akun)
        # PKS awal menyimpan data kontrak yang berlaku sejak PKS itu.
        d.versi = ambil_versi(k)
        catat_riwayat(db, akun, "tambah", f'Menambah kontrak "{nama}"', k.id)
        db.commit()
    except Exception as e:
        db.rollback()
        if kunci:
            berkas.hapus_berkas(kunci)
        if isinstance(e, IntegrityError):
            raise galat_integritas(db, e, nomor) from None
        raise
    db.refresh(k)
    return ke_kontrak(k)
