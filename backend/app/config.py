"""Pengaturan aplikasi, dibaca dari backend/.env (contohnya di .env.contoh)."""
from datetime import time
from functools import lru_cache
from typing import Literal
from zoneinfo import ZoneInfo

from pydantic import field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

JWT_SECRET_BAWAAN = "ganti-dengan-teks-acak-yang-panjang"


class Pengaturan(BaseSettings):
    # hide_input_in_errors: galat pengaturan tidak mencetak isi .env (kunci R2, alamat database) ke log server.
    model_config = SettingsConfigDict(
        env_file=".env", env_file_encoding="utf-8", extra="ignore", hide_input_in_errors=True
    )

    # Neon: aplikasi memakai alamat pooled (-pooler); migrasi Alembic memakai alamat direct.
    database_url: str = "postgresql+psycopg://localhost/contract_bbt"
    # Kosong = migrasi memakai database_url.
    database_url_migrasi: str = ""
    # Branch Neon "uji", hanya untuk pytest. Jangan arahkan ke branch main.
    database_url_uji: str = ""

    jwt_secret: str = JWT_SECRET_BAWAAN
    jwt_menit: int = 720
    # Lama akun dikunci setelah 5 kali salah sandi. Purwarupa memakai 60 detik.
    lama_kunci_detik: int = 300
    # Alamat frontend yang boleh memanggil API (CORS), dipisah koma.
    asal_frontend: str = "http://localhost:5173"

    # Tempat file kontrak: "disk" (folder_berkas di server) atau "r2" (Cloudflare R2, isi empat kunci R2 di bawah).
    penyimpanan: Literal["disk", "r2"] = "disk"
    # Mode disk: file disimpan di folder ini (relatif terhadap folder backend/, tidak di-commit).
    folder_berkas: str = "berkas"
    # Mode r2: dari Cloudflare dashboard → R2 → Manage API tokens (izin Object Read & Write untuk bucket ini saja).
    r2_account_id: str = ""
    r2_access_key: str = ""
    r2_secret_key: str = ""
    r2_bucket: str = ""
    # [ASUMSI] batas ukuran satu file; batas resmi masih ditanyakan ke atasan.
    maks_ukuran_berkas_mb: int = 25
    # Lama tautan file (pratinjau dan unduh) berlaku, dalam menit.
    tautan_menit: int = 10

    # Email pengingat: "log" (bawaan, hanya ditulis ke log server) atau "smtp" (dikirim lewat server SMTP).
    # [TERBUKA] Layanan email belum dipilih tim IT; cukup isi kunci SMTP_* di bawah lalu pakai EMAIL=smtp.
    email: Literal["log", "smtp"] = "log"
    smtp_host: str = ""
    smtp_port: int = 587
    smtp_user: str = ""
    smtp_sandi: str = ""
    smtp_pengirim: str = ""
    # Pengingat harian dijalankan backend sendiri (app/jadwal_pengingat.py, 4 Des 2026), tanpa cron.
    # Bawaan mati: nyalakan HANYA di .env server, bukan di laptop tim (database Neon dipakai bersama).
    pengingat_otomatis: bool = False
    # Jam kirim pengingat, WIB, format JJ:MM, hanya Senin sampai Jumat. Bawaan 08.30 = jam masuk kantor (Hisyam 4 Des 2026).
    jam_pengingat: time = time(8, 30)
    # Web Push: kosong ketiganya = push mati. Buat kuncinya dengan: python buat_kunci_vapid.py
    vapid_publik: str = ""
    vapid_privat: str = ""
    vapid_kontak: str = ""

    @field_validator("jwt_secret")
    @classmethod
    def _rahasia_kuat(cls, nilai: str) -> str:
        # Kunci ini menandatangani token login. Nilai bawaannya tertulis di repo,
        # jadi server menolak menyala sampai diganti (pola Sismon).
        if nilai == JWT_SECRET_BAWAAN or len(nilai) < 32:
            raise ValueError(
                "JWT_SECRET di backend/.env masih bawaan atau kurang dari 32 karakter. Buat nilai acak dengan: "
                'python -c "import secrets; print(secrets.token_hex(32))"'
            )
        return nilai

    @field_validator(
        "r2_account_id", "r2_access_key", "r2_secret_key", "r2_bucket",
        "smtp_host", "smtp_user", "smtp_sandi", "smtp_pengirim", "vapid_publik", "vapid_privat", "vapid_kontak",
    )
    @classmethod
    def _rapikan_kunci_r2(cls, nilai: str) -> str:
        # Salin-tempel dari dashboard Cloudflare sering membawa spasi; R2 menolak kunci dengan spasi.
        return nilai.strip()

    @model_validator(mode="after")
    def _kunci_r2_lengkap(self) -> "Pengaturan":
        # Mode R2 tanpa kunci lengkap akan gagal saat unggah pertama; lebih jelas kalau server menolak menyala.
        if self.penyimpanan == "r2":
            kosong = [
                nama.upper()
                for nama in ("r2_account_id", "r2_access_key", "r2_secret_key", "r2_bucket")
                if not getattr(self, nama)
            ]
            if kosong:
                raise ValueError(
                    f"PENYIMPANAN=r2 tetapi kunci ini kosong di backend/.env: {', '.join(kosong)}. "
                    "Isi semuanya, atau pakai PENYIMPANAN=disk."
                )
        return self

    @model_validator(mode="after")
    def _kunci_email_dan_push_lengkap(self) -> "Pengaturan":
        if self.email == "smtp":
            kosong = [n.upper() for n in ("smtp_host", "smtp_pengirim") if not getattr(self, n)]
            if kosong:
                raise ValueError(
                    f"EMAIL=smtp tetapi kunci ini kosong di backend/.env: {', '.join(kosong)}. "
                    "Isi semuanya, atau pakai EMAIL=log."
                )
        vapid = ("vapid_publik", "vapid_privat", "vapid_kontak")
        kosong = [n.upper() for n in vapid if not getattr(self, n)]
        if 0 < len(kosong) < len(vapid):
            raise ValueError(
                "Kunci VAPID harus diisi ketiganya atau dikosongkan ketiganya. "
                f"Yang kosong: {', '.join(kosong)}. Buat kuncinya dengan: python buat_kunci_vapid.py"
            )
        return self

    @property
    def push_aktif(self) -> bool:
        return bool(self.vapid_publik and self.vapid_privat and self.vapid_kontak)

    @property
    def daftar_asal(self) -> list[str]:
        return [a.strip() for a in self.asal_frontend.split(",") if a.strip()]


@lru_cache
def ambil_pengaturan() -> Pengaturan:
    return Pengaturan()


pengaturan = ambil_pengaturan()

# Semua tanggal dan jam di aplikasi ini memakai WIB.
ZONA = ZoneInfo("Asia/Jakarta")
