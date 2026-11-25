"""Tabel database (docs/RANCANGAN-BACKEND.md bagian 3). Kolom snake_case; schemas.py mengubahnya ke camelCase."""
from datetime import date, datetime

from sqlalchemy import (
    BigInteger,
    Boolean,
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
    false,
    text,
    true,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base

SEKARANG = text("now()")
KOSONG = text("''")

PERAN = ("pengguna", "admin")
PERPANJANGAN = ("belum", "proses", "diperpanjang", "tidak")
AKSI_RIWAYAT = ("tambah", "ubah", "hapus", "selesai", "unggah", "akun")
JENIS_DOKUMEN = ("PKS utama", "Adendum", "BAST", "Lainnya")
KEADAAN_IDEMPOTENSI = ("berjalan", "selesai")
# Batas nilai kontrak: 15 digit (Rp 999 triliun), masih aman sebagai angka di JavaScript.
NILAI_MAKS = 999_999_999_999_999


def _pilihan(kolom: str, pilihan: tuple[str, ...]) -> str:
    return f"{kolom} IN ({', '.join(repr(p) for p in pilihan)})"


class Akun(Base):
    __tablename__ = "akun"
    __table_args__ = (
        UniqueConstraint("email", name="uq_akun_email"),
        # Email disimpan huruf kecil, supaya unik tidak bisa diakali dengan huruf besar.
        CheckConstraint("email = lower(email)", name="ck_akun_email_kecil"),
        CheckConstraint(_pilihan("peran", PERAN), name="ck_akun_peran"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    nama: Mapped[str] = mapped_column(String(200))
    jabatan: Mapped[str] = mapped_column(String(200), server_default=KOSONG)
    email: Mapped[str] = mapped_column(String(254))
    # Kosong = pengingat dikirim ke email kantor.
    email_notifikasi: Mapped[str | None] = mapped_column(String(254))
    peran: Mapped[str] = mapped_column(String(20), server_default=text("'pengguna'"))
    aktif: Mapped[bool] = mapped_column(Boolean, server_default=true())
    # bcrypt. Tidak pernah dikirim ke frontend.
    password_hash: Mapped[str] = mapped_column(String(100))
    nonaktif_alasan: Mapped[str | None] = mapped_column(String(200))
    nonaktif_keterangan: Mapped[str | None] = mapped_column(Text)
    nonaktif_waktu: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    # Nama admin (teks), supaya tetap terbaca walau akun admin itu dihapus.
    nonaktif_oleh: Mapped[str | None] = mapped_column(String(200))
    terakhir_masuk: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    dibuat_pada: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=SEKARANG)


class Kontrak(Base):
    __tablename__ = "kontrak"
    __table_args__ = (
        UniqueConstraint("nomor_pks", name="uq_kontrak_nomor_pks"),
        CheckConstraint("tanggal_mulai <= tanggal_berakhir", name="ck_kontrak_tanggal"),
        CheckConstraint(f"nilai BETWEEN 0 AND {NILAI_MAKS}", name="ck_kontrak_nilai"),
        CheckConstraint(_pilihan("perpanjangan", PERPANJANGAN), name="ck_kontrak_perpanjangan"),
        Index("ix_kontrak_tanggal_berakhir", "tanggal_berakhir"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    nama: Mapped[str] = mapped_column(String(300))
    penyedia: Mapped[str] = mapped_column(String(300))
    nomor_pks: Mapped[str] = mapped_column(String(100))
    tanggal_pks: Mapped[date] = mapped_column(Date)
    tanggal_mulai: Mapped[date] = mapped_column(Date)
    tanggal_berakhir: Mapped[date] = mapped_column(Date)
    nilai: Mapped[int] = mapped_column(BigInteger)
    # Empat kolom ketentuan dikirim sebagai objek `ketentuan` di API.
    ketentuan_pengakhiran: Mapped[str] = mapped_column(Text, server_default=KOSONG)
    ketentuan_denda: Mapped[str] = mapped_column(Text, server_default=KOSONG)
    ketentuan_jaminan: Mapped[str] = mapped_column(Text, server_default=KOSONG)
    ketentuan_keterangan: Mapped[str] = mapped_column(Text, server_default=KOSONG)
    perpanjangan: Mapped[str] = mapped_column(String(20), server_default=text("'belum'"))
    ditandai_selesai: Mapped[bool] = mapped_column(Boolean, server_default=false())
    keterangan_selesai: Mapped[str] = mapped_column(Text, server_default=KOSONG)
    # Naik setiap kali diubah; dipakai menolak perubahan bersamaan (rancangan bagian 5).
    revisi: Mapped[int] = mapped_column(Integer, server_default=text("1"))
    dibuat_pada: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=SEKARANG)
    diubah_pada: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=SEKARANG)

    # Dokumen urut dari yang paling lama (sama dengan urutkanDokumen di frontend).
    dokumen: Mapped[list["Dokumen"]] = relationship(
        back_populates="kontrak",
        order_by="(Dokumen.tanggal, Dokumen.id)",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )


class Riwayat(Base):
    __tablename__ = "riwayat"
    __table_args__ = (
        CheckConstraint(_pilihan("aksi", AKSI_RIWAYAT), name="ck_riwayat_aksi"),
        Index("ix_riwayat_waktu", text("waktu DESC")),
        Index("ix_riwayat_kontrak_id", "kontrak_id"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    waktu: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=SEKARANG)
    oleh_id: Mapped[int | None] = mapped_column(ForeignKey("akun.id", ondelete="SET NULL"))
    # Nama disimpan sebagai teks karena akun nonaktif boleh dihapus.
    oleh_nama: Mapped[str] = mapped_column(String(200))
    aksi: Mapped[str] = mapped_column(String(20))
    rincian: Mapped[str] = mapped_column(Text)
    kontrak_id: Mapped[int | None] = mapped_column(ForeignKey("kontrak.id", ondelete="SET NULL"))


class PercobaanMasuk(Base):
    __tablename__ = "percobaan_masuk"
    __table_args__ = (Index("ix_percobaan_masuk_akun_waktu", "akun_id", "waktu"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    akun_id: Mapped[int] = mapped_column(ForeignKey("akun.id", ondelete="CASCADE"))
    waktu: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=SEKARANG)
    berhasil: Mapped[bool] = mapped_column(Boolean)


class Dokumen(Base):
    """File kontrak. Isinya di berkas.py (disk sekarang, R2 di fase 4); di sini hanya keterangannya."""

    __tablename__ = "dokumen"
    __table_args__ = (
        UniqueConstraint("kunci_berkas", name="uq_dokumen_kunci_berkas"),
        CheckConstraint(_pilihan("jenis", JENIS_DOKUMEN), name="ck_dokumen_jenis"),
        Index("ix_dokumen_kontrak_id", "kontrak_id"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    kontrak_id: Mapped[int] = mapped_column(ForeignKey("kontrak.id", ondelete="CASCADE"))
    # Nama file asli (sudah dibersihkan), hanya untuk tampilan dan nama unduhan.
    nama: Mapped[str] = mapped_column(String(255))
    jenis: Mapped[str] = mapped_column(String(20))
    ukuran: Mapped[int] = mapped_column(BigInteger)
    tipe_isi: Mapped[str] = mapped_column(String(150))
    tanggal: Mapped[date] = mapped_column(Date)
    kunci_berkas: Mapped[str] = mapped_column(String(200))
    # Data kontrak saat dokumen ini berlaku (VersiKontrak, camelCase). Hanya PKS dan adendum.
    versi: Mapped[dict | None] = mapped_column(JSONB)
    diunggah_oleh: Mapped[int | None] = mapped_column(ForeignKey("akun.id", ondelete="SET NULL"))
    dibuat_pada: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=SEKARANG)

    kontrak: Mapped[Kontrak] = relationship(back_populates="dokumen")


class KunciIdempotensi(Base):
    """Idempotency-Key per akun: permintaan yang diulang dengan kunci sama tidak membuat data ganda."""

    __tablename__ = "kunci_idempotensi"
    __table_args__ = (
        CheckConstraint(_pilihan("keadaan", KEADAAN_IDEMPOTENSI), name="ck_kunci_idempotensi_keadaan"),
        Index("ix_kunci_idempotensi_dibuat_pada", "dibuat_pada"),
    )

    akun_id: Mapped[int] = mapped_column(ForeignKey("akun.id", ondelete="CASCADE"), primary_key=True)
    kunci: Mapped[str] = mapped_column(String(100), primary_key=True)
    hash_permintaan: Mapped[str] = mapped_column(String(64))
    keadaan: Mapped[str] = mapped_column(String(10))
    status_jawaban: Mapped[int | None] = mapped_column(Integer)
    jawaban: Mapped[dict | None] = mapped_column(JSONB)
    dibuat_pada: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=SEKARANG)
