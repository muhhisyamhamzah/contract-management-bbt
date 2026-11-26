"""Idempotency-Key (rancangan bagian 5): permintaan yang diulang (klik ganda, sinyal putus) tidak membuat data ganda.

Dipakai di POST yang bisa membuat data baru: tambah kontrak, unggah dokumen, catat adendum. Frontend membuat kunci
sekali per pengiriman form, lalu memakainya lagi saat mengulang.

- Kunci diklaim dengan INSERT; unik (akun_id, kunci) di database yang menentukan pemenangnya.
- Kunci sama, isi beda -> 422 KUNCI_DIPAKAI_ULANG. Masih berjalan -> 409 MASIH_DIPROSES. Selesai -> jawaban pertama.
- Kerja yang gagal melepas klaimnya, supaya boleh dicoba lagi dengan kunci yang sama.
- Disimpan 7 hari.
"""
import hashlib
import logging
import re
from collections.abc import Iterator
from contextlib import contextmanager

from fastapi.responses import JSONResponse
from sqlalchemy import delete, func, select, text, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.database import SesiLokal
from app.galat import GalatApi
from app.models import KunciIdempotensi

_KUNCI_SAH = re.compile(r"[\x21-\x7e]{1,100}")

log = logging.getLogger(__name__)

# Klaim "berjalan" yang lebih tua dari ini dianggap tertinggal (server mati di tengah kerja) dan boleh diambil alih.
BASI_MENIT = 5


def hash_permintaan(metode: str, path: str, data_teks: str, sha256_berkas: str, lain: str = "") -> str:
    isi = "\n".join([metode, path, data_teks, sha256_berkas, lain])
    return hashlib.sha256(isi.encode()).hexdigest()


def klaim(db: Session, akun_id: int, kunci: str | None, hash_: str) -> JSONResponse | None:
    """None: lanjutkan kerja (atau tanpa kunci). JSONResponse: jawaban pertama yang dikirim ulang."""
    if kunci is None:
        return None
    if not _KUNCI_SAH.fullmatch(kunci):
        raise GalatApi(400, "PERMINTAAN_RUSAK", "Idempotency-Key tidak sah (1-100 karakter tanpa spasi).")
    db.execute(delete(KunciIdempotensi).where(KunciIdempotensi.dibuat_pada < text("now() - interval '7 days'")))
    baru = db.execute(
        insert(KunciIdempotensi)
        .values(akun_id=akun_id, kunci=kunci, hash_permintaan=hash_, keadaan="berjalan")
        .on_conflict_do_nothing()
        .returning(KunciIdempotensi.kunci)
    ).first()
    # Klaim langsung di-commit supaya permintaan lain dengan kunci yang sama melihatnya.
    db.commit()
    if baru is not None:
        return None
    ambil_alih = db.execute(
        update(KunciIdempotensi)
        .where(
            KunciIdempotensi.akun_id == akun_id,
            KunciIdempotensi.kunci == kunci,
            KunciIdempotensi.keadaan == "berjalan",
            KunciIdempotensi.dibuat_pada < func.now() - func.make_interval(0, 0, 0, 0, 0, BASI_MENIT),
        )
        .values(dibuat_pada=func.now(), hash_permintaan=hash_)
        .returning(KunciIdempotensi.kunci)
    ).first()
    db.commit()
    if ambil_alih is not None:
        return None
    baris = db.scalars(
        select(KunciIdempotensi)
        .where(KunciIdempotensi.akun_id == akun_id, KunciIdempotensi.kunci == kunci)
        .execution_options(populate_existing=True)
    ).first()
    if baris is None:
        # Klaim lain baru saja dilepas karena gagal: minta pengirim mengulang.
        raise GalatApi(409, "MASIH_DIPROSES", "Permintaan yang sama masih diproses. Tunggu sebentar.")
    if baris.hash_permintaan != hash_:
        raise GalatApi(
            422, "KUNCI_DIPAKAI_ULANG", "Kunci permintaan ini sudah dipakai untuk isian lain. Muat ulang halaman lalu coba lagi."
        )
    if baris.keadaan == "berjalan":
        raise GalatApi(409, "MASIH_DIPROSES", "Permintaan yang sama masih diproses. Tunggu sebentar.")
    return JSONResponse(status_code=baris.status_jawaban, content=baris.jawaban)


def selesaikan(db: Session, akun_id: int, kunci: str | None, status: int, isi: dict) -> None:
    """Menyimpan jawaban dalam transaksi kerja (tanpa commit), jadi kerja dan jawabannya tersimpan bersama."""
    if kunci is None:
        return
    baris = db.get(KunciIdempotensi, (akun_id, kunci))
    if baris is not None:
        baris.keadaan, baris.status_jawaban, baris.jawaban = "selesai", status, isi


def lepas(akun_id: int, kunci: str | None) -> None:
    """Menghapus klaim yang masih berjalan (kerja gagal), memakai sesi baru."""
    if kunci is None:
        return
    with SesiLokal() as sesi:
        sesi.execute(
            delete(KunciIdempotensi).where(
                KunciIdempotensi.akun_id == akun_id,
                KunciIdempotensi.kunci == kunci,
                KunciIdempotensi.keadaan == "berjalan",
            )
        )
        sesi.commit()


@contextmanager
def dijaga(akun_id: int, kunci: str | None) -> Iterator[None]:
    """Galat apa pun di dalam blok melepas klaim, lalu dilempar lagi."""
    try:
        yield
    except BaseException:
        try:
            lepas(akun_id, kunci)
        except Exception:
            # Klaim yang gagal dilepas akan diambil alih setelah BASI_MENIT; galat asli tetap dilempar.
            log.exception("Klaim Idempotency-Key %s gagal dilepas.", kunci)
        raise
