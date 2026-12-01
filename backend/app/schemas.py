"""Bentuk data masuk dan keluar API. Field camelCase, sama dengan src/types/kontrak.ts."""
from datetime import date
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, field_validator
from pydantic.alias_generators import to_camel


class SkemaDasar(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True, serialize_by_alias=True)


# --- Masuk ---


class IsianMasuk(SkemaDasar):
    email: str = Field(max_length=254)
    sandi: str = Field(max_length=200)


class CatatanNonaktif(SkemaDasar):
    alasan: str
    keterangan: str
    # ISO 8601 berzona Asia/Jakarta.
    waktu: str
    # Nama admin yang menonaktifkan.
    oleh: str


class AkunKeluar(SkemaDasar):
    """Padanan tipe Akun di frontend, tanpa sandi. Field opsional yang kosong tidak dikirim."""

    id: str
    nama: str
    email: str
    jabatan: str
    peran: Literal["pengguna", "admin"]
    aktif: bool
    nonaktif: CatatanNonaktif | None = None
    email_notifikasi: str | None = None


class HasilMasukOk(SkemaDasar):
    token: str
    akun: AkunKeluar


class TokenBaru(SkemaDasar):
    token: str


# --- Akun sendiri ---


class IsianProfil(SkemaDasar):
    nama: str | None = Field(default=None, max_length=200)
    jabatan: str | None = Field(default=None, max_length=200)


class IsianGantiSandi(SkemaDasar):
    sandi_lama: str = Field(max_length=200)
    # Minimal 8 karakter, sama dengan MIN_PANJANG_SANDI di frontend. Batas 72 byte dicek di router.
    sandi_baru: str = Field(min_length=8, max_length=200)


# --- Kelola akun (admin, fase 5) ---


class IsianAkunBaru(SkemaDasar):
    """Akun baru dari admin. Teks kosong dan format email dicek di router (pesan sama dengan DialogTambahAkun)."""

    nama: str = Field(max_length=200)
    email: str = Field(max_length=254)
    jabatan: str = Field(max_length=200)
    peran: Literal["pengguna", "admin"]
    email_notifikasi: str | None = Field(default=None, max_length=254)


class HasilAkunBaru(SkemaDasar):
    akun: AkunKeluar
    # Hanya muncul sekali di jawaban ini; tidak disimpan dalam bentuk asli.
    sandi_sementara: str


class SandiSementara(SkemaDasar):
    sandi_sementara: str


class IsianEmailNotifikasi(SkemaDasar):
    """Kosong = pengingat kembali ke email kantor."""

    email_notifikasi: str = Field(max_length=254)


class IsianNonaktif(SkemaDasar):
    """Alasan wajib dari ALASAN_NONAKTIF (dicek di router); keterangan boleh kosong."""

    alasan: str = Field(max_length=200)
    keterangan: str = Field(default="", max_length=1000)


# --- Kontrak dan dokumen (fase 3A) ---


class KetentuanSkema(SkemaDasar):
    pengakhiran: str = Field(default="", max_length=10000)
    denda: str = Field(default="", max_length=10000)
    jaminan: str = Field(default="", max_length=10000)
    keterangan: str = Field(default="", max_length=10000)


class DokumenKeluar(SkemaDasar):
    """Padanan tipe Dokumen, tanpa url (tautan diminta terpisah karena cepat kedaluwarsa)."""

    id: str
    nama: str
    jenis: Literal["PKS utama", "Adendum", "BAST", "Lainnya"]
    ukuran: int
    tanggal: str
    # Tipe isi file seperti yang dikirim server saat dibuka, supaya website memutuskan pratinjau dengan cara yang sama.
    tipe_isi: str
    versi: dict | None = None


class KontrakKeluar(SkemaDasar):
    id: str
    nama: str
    penyedia: str
    nomor_pks: str
    tanggal_pks: str
    tanggal_mulai: str
    tanggal_berakhir: str
    nilai: int
    ketentuan: KetentuanSkema
    perpanjangan: Literal["belum", "proses", "diperpanjang", "tidak"]
    dokumen: list[DokumenKeluar]
    ditandai_selesai: bool
    keterangan_selesai: str
    # Naik setiap kali kontrak diubah. Dikirim balik saat mengubah (rancangan bagian 5).
    revisi: int


class IsianKontrakBaru(SkemaDasar):
    """Kontrak baru. Teks kosong dicek di router (pesan sama dengan formKontrak.ts). Perpanjangan selalu 'belum'."""

    nama: str = Field(max_length=300)
    penyedia: str = Field(max_length=300)
    nomor_pks: str = Field(max_length=100)
    tanggal_pks: date
    tanggal_mulai: date
    tanggal_berakhir: date
    nilai: int
    ketentuan: KetentuanSkema = Field(default_factory=KetentuanSkema)


class IsianUbahKontrak(SkemaDasar):
    """Ubah kontrak: `revisi` wajib (revisi terakhir yang dibaca), field lain hanya yang berubah."""

    revisi: int
    nama: str | None = Field(default=None, max_length=300)
    penyedia: str | None = Field(default=None, max_length=300)
    nomor_pks: str | None = Field(default=None, max_length=100)
    tanggal_pks: date | None = None
    tanggal_mulai: date | None = None
    tanggal_berakhir: date | None = None
    nilai: int | None = None
    ketentuan: KetentuanSkema | None = None
    perpanjangan: Literal["belum", "proses", "diperpanjang", "tidak"] | None = None


class IsianSelesai(SkemaDasar):
    keterangan: str = Field(max_length=2000)


class TautanKeluar(SkemaDasar):
    """Tautan file bertanda tangan. Berlaku sebentar, jadi diminta lagi setiap kali file dibuka."""

    url: str
    # ISO 8601 zona Asia/Jakarta.
    berlaku_sampai: str


class IsianAdendum(SkemaDasar):
    """Catat adendum perpanjangan (halaman Catat adendum). Dikirim sebagai bagian `data` bersama `file`."""

    revisi: int
    tanggal_adendum: date
    tanggal_berakhir: date
    nilai: int


# --- Riwayat ---


class CatatanRiwayatKeluar(SkemaDasar):
    id: str
    # ISO 8601 zona Asia/Jakarta.
    waktu: str
    # Nama pelaku sebagai teks, tetap terbaca walau akunnya sudah dihapus.
    oleh: str
    aksi: Literal["tambah", "ubah", "hapus", "selesai", "unggah", "akun"]
    rincian: str
    kontrak_id: str | None = None


class HalamanRiwayat(SkemaDasar):
    data: list[CatatanRiwayatKeluar]
    # id terakhir di halaman ini kalau masih ada halaman berikutnya (dipakai sebagai ?sebelum=), atau null.
    berikutnya: str | None


# --- Notifikasi dan Web Push (fase 6) ---


class IsianDibaca(SkemaDasar):
    """Id notifikasi lonceng yang ditandai dibaca (id dari susunNotifikasi di website)."""

    ids: list[Annotated[str, StringConstraints(min_length=1, max_length=100)]] = Field(max_length=500)


class KunciLangganan(SkemaDasar):
    p256dh: str = Field(min_length=1, max_length=200)
    auth: str = Field(min_length=1, max_length=100)


class IsianLangganan(SkemaDasar):
    """Langganan browser, sama dengan PushSubscription.toJSON() (expirationTime diabaikan)."""

    endpoint: str = Field(max_length=2000)
    keys: KunciLangganan

    @field_validator("endpoint")
    @classmethod
    def _harus_https(cls, nilai: str) -> str:
        if not nilai.startswith("https://"):
            raise ValueError("Alamat langganan push harus https.")
        return nilai


class IsianHapusLangganan(SkemaDasar):
    endpoint: str = Field(max_length=2000)


class KunciPublikKeluar(SkemaDasar):
    # null = Web Push belum diatur di server (VAPID kosong).
    kunci: str | None
