"""Kontrak: daftar, detail, tambah, ubah, hapus, selesai, adendum (rancangan bagian 4 "Kontrak" dan bagian 5).

Kalimat riwayat sama dengan purwarupa (src/components/PenyediaData.tsx). Aturan isian sama dengan
src/lib/formKontrak.ts, supaya pesan di website dan dari server tidak berbeda.
"""
import logging
from datetime import date

from fastapi import APIRouter, Depends, File, Form, Header, Request, UploadFile
from fastapi import Response
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, selectinload

from app import berkas, idempotensi
from app.database import ambil_db
from app.deps import akun_masuk
from app.format import format_rupiah, format_tanggal_singkat, hari_ini
from app.galat import GalatApi
from app.models import JENIS_DOKUMEN, NILAI_MAKS, Akun, Dokumen, Kontrak
from app.riwayat import catat_riwayat
from app.schemas import DokumenKeluar, IsianAdendum, IsianKontrakBaru, IsianSelesai, IsianUbahKontrak, KontrakKeluar
from app.tampil import ke_dokumen, ke_kontrak
from app.unggahan import BerkasMasuk, baca_berkas, baca_data, galat_isian
from app.idempotensi import dijaga, hash_permintaan, klaim, selesaikan
from app.versi import JENIS_BERVERSI, ambil_versi, simpan_versi_berlaku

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


def kunci_nomor(nomor_pks: str) -> str:
    """Bentuk pembanding nomor PKS: tanpa spasi, huruf kecil. Sama dengan kunciNomor di src/lib/formKontrak.ts,
    jadi "003/BBT/PKS/2026" dan " 003/bbt/pks/2026 " dianggap nomor yang sama."""
    return "".join(nomor_pks.split()).lower()


def _kunci_nomor_sql():
    """kunci_nomor di sisi database. Ekspresi yang sama dipakai indeks unik uq_kontrak_nomor_pks_kunci (migrasi 0004)."""
    return func.lower(func.regexp_replace(Kontrak.nomor_pks, r"\s+", "", "g"))


def cek_nomor_unik(db: Session, nomor_pks: str, kecuali_id: int | None) -> None:
    q = select(Kontrak.nama).where(_kunci_nomor_sql() == kunci_nomor(nomor_pks))
    if kecuali_id is not None:
        q = q.where(Kontrak.id != kecuali_id)
    lain = db.scalars(q).first()
    if lain is not None:
        raise _galat_nomor_dipakai(lain)


def galat_integritas(db: Session, e: IntegrityError, nomor_pks: str) -> Exception:
    """Nomor PKS bentrok karena dua orang menyimpan bersamaan: jadikan 409 yang sama dengan pengecekan biasa."""
    if "uq_kontrak_nomor_pks" in str(e.orig):
        lain = db.scalars(select(Kontrak.nama).where(_kunci_nomor_sql() == kunci_nomor(nomor_pks))).first()
        return _galat_nomor_dipakai(lain or "lain")
    return e


def cek_revisi(k: Kontrak, revisi: int) -> None:
    if k.revisi != revisi:
        raise GalatApi(
            409,
            "DATA_SUDAH_BERUBAH",
            "Kontrak ini baru saja diubah orang lain. Muat ulang untuk melihat data terbaru.",
        )


def naikkan_revisi(k: Kontrak) -> None:
    k.revisi += 1
    k.diubah_pada = func.now()


# Kolom isian (camelCase di API) -> atribut model.
_KOLOM_UBAH = {
    "nama": "nama",
    "penyedia": "penyedia",
    "nomor_pks": "nomor_pks",
    "tanggal_pks": "tanggal_pks",
    "tanggal_mulai": "tanggal_mulai",
    "tanggal_berakhir": "tanggal_berakhir",
    "nilai": "nilai",
    "perpanjangan": "perpanjangan",
}


def nilai_ubahan(db: Session, k: Kontrak, isi: IsianUbahKontrak) -> dict:
    """Atribut model yang akan diganti. Data lama dan baru digabung dulu lalu diperiksa seperti form ubah."""
    baru: dict = {}
    for kolom, atribut in _KOLOM_UBAH.items():
        nilai = getattr(isi, kolom)
        if nilai is not None:
            baru[atribut] = nilai.strip() if isinstance(nilai, str) else nilai
    if isi.ketentuan is not None:
        for bagian in ("pengakhiran", "denda", "jaminan", "keterangan"):
            baru[f"ketentuan_{bagian}"] = getattr(isi.ketentuan, bagian).strip()
    gabung = {a: baru.get(a, getattr(k, a)) for a in _KOLOM_UBAH.values()}
    galat = cek_isian(
        gabung["nama"], gabung["penyedia"], gabung["nomor_pks"], gabung["tanggal_mulai"],
        gabung["tanggal_berakhir"], gabung["nilai"],
    )
    if galat:
        raise galat_isian(galat)
    if kunci_nomor(gabung["nomor_pks"]) != kunci_nomor(k.nomor_pks):
        cek_nomor_unik(db, gabung["nomor_pks"], k.id)
    # Hanya yang benar-benar berbeda.
    return {a: v for a, v in baru.items() if getattr(k, a) != v}


_LABEL_PERPANJANGAN = {
    "belum": "Belum diproses",
    "proses": "Sedang diproses",
    "diperpanjang": "Sudah diperpanjang",
    "tidak": "Tidak diperpanjang",
}

# Urutan dan sebutan kolom di riwayat, sama dengan label form ubah.
_SEBUTAN_KOLOM = {
    "perpanjangan": "status adendum",
    "nama": "nama",
    "penyedia": "penyedia",
    "nomor_pks": "nomor PKS",
    "tanggal_pks": "tanggal PKS",
    "tanggal_mulai": "awal kontrak",
    "tanggal_berakhir": "akhir kontrak",
    "nilai": "nilai",
}

_SEBUTAN_KETENTUAN = {
    "ketentuan_pengakhiran": "Pengakhiran kontrak",
    "ketentuan_denda": "Denda",
    "ketentuan_jaminan": "Jaminan kontrak",
    "ketentuan_keterangan": "Keterangan",
}


def _tampil_nilai(atribut: str, nilai) -> str:
    if atribut == "nilai":
        return format_rupiah(nilai)
    if atribut == "perpanjangan":
        return _LABEL_PERPANJANGAN.get(nilai, nilai)
    if isinstance(nilai, date):
        return format_tanggal_singkat(nilai)
    return f'"{nilai}"'


def rincian_ubah(k: Kontrak, ubahan: dict) -> str:
    """Kalimat riwayat untuk ubah kontrak, dipanggil SEBELUM ubahan dipasang ke k (supaya nilai lama terbaca).

    Contoh: Mengubah kontrak "A": nilai Rp 150.000.000 menjadi Rp 200.000.000, status adendum Belum diproses
    menjadi Sedang diproses, ketentuan kontrak (Denda). Isi ketentuan bisa panjang, jadi hanya nama bagiannya.
    """
    bagian = [
        f"{sebutan} {_tampil_nilai(a, getattr(k, a))} menjadi {_tampil_nilai(a, ubahan[a])}"
        for a, sebutan in _SEBUTAN_KOLOM.items()
        if a in ubahan
    ]
    ketentuan = [sebutan for a, sebutan in _SEBUTAN_KETENTUAN.items() if a in ubahan]
    if ketentuan:
        bagian.append(f"ketentuan kontrak ({', '.join(ketentuan)})")
    nama = ubahan.get("nama", k.nama)
    return f'Mengubah kontrak "{nama}": {", ".join(bagian)}' if bagian else f'Mengubah kontrak "{nama}"'


def simpan_dokumen_baru(
    db: Session, k: Kontrak, masuk: BerkasMasuk, jenis: str, akun: Akun, tanggal: date | None = None
) -> tuple[Dokumen, str]:
    """Menulis file ke penyimpanan lalu menambah barisnya. Mengembalikan (dokumen, kunci) supaya pemanggil bisa
    menghapus file kalau transaksi gagal."""
    kunci = berkas.buat_kunci(k.id)
    berkas.simpan_berkas(kunci, masuk.aliran, masuk.tipe_isi)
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
    request: Request,
    data: str | None = Form(None),
    filePks: UploadFile | None = File(None),  # noqa: N803 (nama field sama dengan frontend)
    kunci_ulang: str | None = Header(None, alias="Idempotency-Key"),
    db: Session = Depends(ambil_db),
    akun: Akun = Depends(akun_masuk),
):
    isi = baca_data(data, IsianKontrakBaru)
    nama, penyedia, nomor = isi.nama.strip(), isi.penyedia.strip(), isi.nomor_pks.strip()
    galat = cek_isian(nama, penyedia, nomor, isi.tanggal_mulai, isi.tanggal_berakhir, isi.nilai)
    if galat:
        raise galat_isian(galat)
    masuk = baca_berkas(filePks, "filePks", "Unggah file PKS sebagai bukti kontrak.")
    # Klaim sebelum cek nomor: ulangan dari permintaan yang sudah berhasil harus mendapat jawaban pertama, bukan 409.
    ulang = klaim(db, akun.id, kunci_ulang, hash_permintaan("POST", request.url.path, data or "", masuk.sha256))
    if ulang is not None:
        return ulang

    with dijaga(akun.id, kunci_ulang):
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
            # Tanggal dokumen PKS awal = tanggal PKS (sama dengan data contoh), bukan hari unggah: adendum yang
            # bertanggal setelah PKS ditandatangani tetap urut sesudahnya walau datanya baru dimasukkan sekarang.
            d, kunci = simpan_dokumen_baru(db, k, masuk, "PKS utama", akun, tanggal=isi.tanggal_pks)
            # PKS awal menyimpan data kontrak yang berlaku sejak PKS itu.
            d.versi = ambil_versi(k)
            catat_riwayat(db, akun, "tambah", f'Menambah kontrak "{nama}"', k.id)
            db.flush()
            keluar = ke_kontrak(k)
            selesaikan(db, akun.id, kunci_ulang, 201, keluar.model_dump(mode="json", by_alias=True, exclude_none=True))
            db.commit()
        except Exception as e:
            db.rollback()
            if kunci:
                berkas.hapus_berkas(kunci)
            if isinstance(e, IntegrityError):
                raise galat_integritas(db, e, nomor) from None
            raise
    return keluar


@router.patch("/{id}", response_model=KontrakKeluar, response_model_exclude_none=True)
def ubah(id: int, isi: IsianUbahKontrak, db: Session = Depends(ambil_db), akun: Akun = Depends(akun_masuk)):
    k = ambil_kontrak_atau_404(db, id, kunci=True)
    cek_revisi(k, isi.revisi)
    ubahan = nilai_ubahan(db, k, isi)
    if not ubahan:
        db.rollback()
        return ke_kontrak(k)
    rincian = rincian_ubah(k, ubahan)
    for atribut, nilai in ubahan.items():
        setattr(k, atribut, nilai)
    naikkan_revisi(k)
    catat_riwayat(db, akun, "ubah", rincian, k.id)
    try:
        db.commit()
    except IntegrityError as e:
        db.rollback()
        raise galat_integritas(db, e, ubahan.get("nomor_pks", "")) from None
    db.refresh(k)
    return ke_kontrak(k)


@router.post("/{id}/pks", response_model=KontrakKeluar, response_model_exclude_none=True)
def ganti_pks(
    id: int,
    data: str | None = Form(None),
    filePks: UploadFile | None = File(None),  # noqa: N803
    db: Session = Depends(ambil_db),
    akun: Akun = Depends(akun_masuk),
):
    """Form ubah dengan PKS pengganti: data dan file disimpan bersama. PKS lama tetap ada sebagai riwayat."""
    isi = baca_data(data, IsianUbahKontrak)
    k = ambil_kontrak_atau_404(db, id, kunci=True)
    cek_revisi(k, isi.revisi)
    ubahan = nilai_ubahan(db, k, isi)
    masuk = baca_berkas(filePks, "filePks", "Unggah file PKS pengganti.")

    kunci: str | None = None
    try:
        # Versi yang sedang berlaku menyimpan datanya dulu, baru data kontrak diganti.
        simpan_versi_berlaku(k)
        rincian = rincian_ubah(k, ubahan)
        for atribut, nilai in ubahan.items():
            setattr(k, atribut, nilai)
        d, kunci = simpan_dokumen_baru(db, k, masuk, "PKS utama", akun)
        d.versi = ambil_versi(k)
        naikkan_revisi(k)
        teks = f"{rincian}. Mengganti file PKS dengan {masuk.nama}" if ubahan else (
            f'Mengganti file PKS "{k.nama}" dengan {masuk.nama}'
        )
        catat_riwayat(db, akun, "ubah", teks, k.id)
        db.commit()
    except Exception as e:
        db.rollback()
        if kunci:
            berkas.hapus_berkas(kunci)
        if isinstance(e, IntegrityError):
            raise galat_integritas(db, e, ubahan.get("nomor_pks", "")) from None
        raise
    db.refresh(k)
    return ke_kontrak(k)


@router.delete("/{id}", status_code=204)
def hapus(id: int, db: Session = Depends(ambil_db), akun: Akun = Depends(akun_masuk)):
    """Hapus permanen (tanpa arsip). Sudah tidak ada: tetap 204, supaya aman diulang."""
    k = db.scalars(
        select(Kontrak).where(Kontrak.id == id).options(selectinload(Kontrak.dokumen)).with_for_update(of=Kontrak)
    ).first()
    if k is None:
        return Response(status_code=204)
    kunci_berkas = [d.kunci_berkas for d in k.dokumen]
    # Nama dan nomor PKS disimpan di catatan, karena kontraknya sudah tidak ada.
    catat_riwayat(db, akun, "hapus", f'Menghapus kontrak "{k.nama}" ({k.nomor_pks})')
    db.delete(k)
    db.commit()
    # File dihapus setelah baris terhapus. File yang gagal dihapus hanya dicatat di log.
    for kunci in kunci_berkas:
        try:
            berkas.hapus_berkas(kunci)
        except Exception:
            log.exception("Berkas %s gagal dihapus setelah kontrak %s dihapus.", kunci, id)
    return Response(status_code=204)


@router.post("/{id}/selesai", response_model=KontrakKeluar, response_model_exclude_none=True)
def tandai_selesai(id: int, isi: IsianSelesai, db: Session = Depends(ambil_db), akun: Akun = Depends(akun_masuk)):
    keterangan = isi.keterangan.strip()
    if not keterangan:
        raise galat_isian({"keterangan": "Isi keterangan, misalnya pekerjaan sudah selesai dan BAST sudah diterima."})
    k = ambil_kontrak_atau_404(db, id, kunci=True)
    if k.ditandai_selesai:
        raise GalatApi(409, "SUDAH_SELESAI", "Kontrak ini sudah ditandai selesai.")
    # Yang sudah diperpanjang tetap "Sudah diperpanjang"; selain itu ditutup = tidak diperpanjang.
    perpanjangan = "diperpanjang" if k.perpanjangan == "diperpanjang" else "tidak"
    berubah = " Status adendum menjadi Tidak diperpanjang." if perpanjangan != k.perpanjangan else ""
    k.ditandai_selesai, k.keterangan_selesai, k.perpanjangan = True, keterangan, perpanjangan
    naikkan_revisi(k)
    catat_riwayat(db, akun, "selesai", f'Menandai selesai "{k.nama}". Keterangan: {keterangan}.{berubah}', k.id)
    db.commit()
    db.refresh(k)
    return ke_kontrak(k)


@router.post("/{id}/buka-kembali", response_model=KontrakKeluar, response_model_exclude_none=True)
def buka_kembali(id: int, db: Session = Depends(ambil_db), akun: Akun = Depends(akun_masuk)):
    k = ambil_kontrak_atau_404(db, id, kunci=True)
    if not k.ditandai_selesai:
        raise GalatApi(409, "BELUM_SELESAI", "Kontrak ini belum ditandai selesai.")
    k.ditandai_selesai, k.keterangan_selesai = False, ""
    if k.perpanjangan == "tidak":
        k.perpanjangan = "belum"
    naikkan_revisi(k)
    catat_riwayat(db, akun, "ubah", f'Membuka kembali kontrak "{k.nama}" yang sudah ditandai selesai', k.id)
    db.commit()
    db.refresh(k)
    return ke_kontrak(k)


@router.post("/{id}/dokumen", status_code=201, response_model=DokumenKeluar, response_model_exclude_none=True)
def unggah_dokumen(
    id: int,
    request: Request,
    jenis: str | None = Form(None),
    file: UploadFile | None = File(None),
    kunci_ulang: str | None = Header(None, alias="Idempotency-Key"),
    db: Session = Depends(ambil_db),
    akun: Akun = Depends(akun_masuk),
):
    """Unggah dokumen di halaman Detail. PKS dan adendum menjadi versi baru dengan data yang sama."""
    if jenis not in JENIS_DOKUMEN:
        raise galat_isian({"jenis": "Pilih jenis dokumen: PKS utama, Adendum, BAST, atau Lainnya."})
    masuk = baca_berkas(file, "file", "Pilih file yang akan diunggah.")
    ulang = klaim(db, akun.id, kunci_ulang, hash_permintaan("POST", request.url.path, "", masuk.sha256, jenis))
    if ulang is not None:
        return ulang

    with dijaga(akun.id, kunci_ulang):
        k = ambil_kontrak_atau_404(db, id, kunci=True)
        kunci: str | None = None
        try:
            if jenis in JENIS_BERVERSI:
                simpan_versi_berlaku(k)
            d, kunci = simpan_dokumen_baru(db, k, masuk, jenis, akun)
            if jenis in JENIS_BERVERSI:
                d.versi = ambil_versi(k)
            naikkan_revisi(k)
            catat_riwayat(db, akun, "unggah", f'Mengunggah {masuk.nama} ke "{k.nama}"', k.id)
            db.flush()
            keluar = ke_dokumen(d)
            selesaikan(db, akun.id, kunci_ulang, 201, keluar.model_dump(mode="json", by_alias=True, exclude_none=True))
            db.commit()
        except Exception:
            db.rollback()
            if kunci:
                berkas.hapus_berkas(kunci)
            raise
    return keluar


@router.post("/{id}/adendum", response_model=KontrakKeluar, response_model_exclude_none=True)
def catat_adendum(
    id: int,
    request: Request,
    data: str | None = Form(None),
    file: UploadFile | None = File(None),
    kunci_ulang: str | None = Header(None, alias="Idempotency-Key"),
    db: Session = Depends(ambil_db),
    akun: Akun = Depends(akun_masuk),
):
    """Adendum perpanjangan dalam satu transaksi: versi lama disimpan, file masuk sebagai dokumen Adendum,
    akhir kontrak dan nilai diganti, perpanjangan menjadi "diperpanjang", riwayat dicatat."""
    isi = baca_data(data, IsianAdendum)
    masuk = baca_berkas(file, "file", "Unggah file adendum.")
    # Klaim sebelum cek revisi: ulangan dari adendum yang sudah tersimpan (revisi sudah naik) mendapat jawaban pertama.
    ulang = klaim(db, akun.id, kunci_ulang, hash_permintaan("POST", request.url.path, data or "", masuk.sha256))
    if ulang is not None:
        return ulang

    with dijaga(akun.id, kunci_ulang):
        k = ambil_kontrak_atau_404(db, id, kunci=True)
        cek_revisi(k, isi.revisi)
        if k.ditandai_selesai:
            # Kontrak selesai sudah ditutup: buka kembali dulu dari Detail kalau memang diperpanjang.
            raise GalatApi(
                409,
                "SUDAH_SELESAI",
                "Kontrak ini sudah ditandai selesai. Buka kembali kontraknya dulu sebelum mencatat adendum.",
            )
        galat: dict[str, str] = {}
        # Urutan versi mengikuti tanggal dokumen, jadi adendum tidak boleh bertanggal sebelum versi terakhir.
        terakhir = max((d.tanggal for d in k.dokumen if d.jenis in JENIS_BERVERSI), default=None)
        if terakhir is not None and isi.tanggal_adendum < terakhir:
            galat["tanggalAdendum"] = (
                f"Tanggal adendum tidak boleh sebelum PKS atau adendum terakhir ({format_tanggal_singkat(terakhir)})."
            )
        elif isi.tanggal_adendum > hari_ini():
            galat["tanggalAdendum"] = "Tanggal adendum tidak boleh setelah hari ini."
        if isi.tanggal_berakhir <= k.tanggal_berakhir:
            galat["tanggalBerakhir"] = (
                f"Harus setelah akhir kontrak sekarang ({format_tanggal_singkat(k.tanggal_berakhir)}). "
                "Kalau adendum tidak memperpanjang, unggah filenya lewat kartu Dokumen di halaman detail."
            )
        if isi.nilai <= 0:
            galat["nilai"] = "Isi nilai kontrak dalam rupiah, lebih dari 0."
        elif isi.nilai > NILAI_MAKS:
            galat["nilai"] = "Nilai kontrak paling banyak 15 digit."
        if galat:
            raise galat_isian(galat)

        ke = sum(1 for d in k.dokumen if d.jenis == "Adendum") + 1
        akhir_lama, nilai_lama = k.tanggal_berakhir, k.nilai
        kunci: str | None = None
        try:
            simpan_versi_berlaku(k)
            k.tanggal_berakhir, k.nilai, k.perpanjangan = isi.tanggal_berakhir, isi.nilai, "diperpanjang"
            d, kunci = simpan_dokumen_baru(db, k, masuk, "Adendum", akun, tanggal=isi.tanggal_adendum)
            d.versi = ambil_versi(k)
            naikkan_revisi(k)
            perubahan_nilai = (
                f", nilai {format_rupiah(nilai_lama)} menjadi {format_rupiah(isi.nilai)}"
                if isi.nilai != nilai_lama
                else ""
            )
            catat_riwayat(
                db,
                akun,
                "ubah",
                f'Mencatat adendum ke-{ke} "{k.nama}": akhir kontrak {format_tanggal_singkat(akhir_lama)} menjadi '
                f"{format_tanggal_singkat(isi.tanggal_berakhir)}{perubahan_nilai}",
                k.id,
            )
            db.flush()
            db.refresh(k)
            keluar = ke_kontrak(k)
            selesaikan(db, akun.id, kunci_ulang, 200, keluar.model_dump(mode="json", by_alias=True, exclude_none=True))
            db.commit()
        except Exception:
            db.rollback()
            if kunci:
                berkas.hapus_berkas(kunci)
            raise
    return keluar
