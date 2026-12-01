"""Penyimpanan file kontrak di Cloudflare R2 (API S3 lewat boto3). Dipakai kalau PENYIMPANAN=r2.

- Unggah tetap lewat backend (ukuran dan jenis dicek di satu tempat), lalu disimpan ke R2 dengan put_object.
- Pratinjau dan unduh memakai tautan R2 bertanda tangan yang berlaku `tautan_menit`. Jenis isi dan
  Content-Disposition di tautan mengikuti berkas.aturan_tampil, sama dengan mode disk.
- R2 tidak bisa dihubungi saat unggah → 503 PENYIMPANAN_GAGAL, dan objeknya dicoba dihapus (waktu habis bisa
  terjadi setelah objek tersimpan). Gagal hapus hanya dicatat di log.
- Sebelum membuat tautan, keberadaan file dicek, supaya file yang hilang menjadi 404 aplikasi, bukan halaman XML R2.
"""
import logging
from typing import BinaryIO

import boto3
from botocore.config import Config
from botocore.exceptions import BotoCoreError, ClientError

from app.config import Pengaturan
from app.galat import GalatApi

log = logging.getLogger(__name__)


def buat_klien_r2(p: Pengaturan, cepat: bool = False):
    """Klien R2. `cepat=True` untuk hapus: sekali coba dan batas tunggu pendek, karena hapus kontrak menunggu
    penghapusan file sebelum menjawab dan website hanya menunggu 15 detik. File yang gagal dihapus cukup dicatat."""
    return boto3.client(
        "s3",
        endpoint_url=f"https://{p.r2_account_id}.r2.cloudflarestorage.com",
        aws_access_key_id=p.r2_access_key,
        aws_secret_access_key=p.r2_secret_key,
        region_name="auto",
        config=Config(
            signature_version="s3v4",
            # Alamat gaya path (akun.r2.../bucket/kunci): satu nama host untuk semua bucket.
            s3={"addressing_style": "path"},
            connect_timeout=3 if cepat else 5,
            read_timeout=5 if cepat else 30,
            # total_max_attempts menghitung percobaan pertama juga: 3 = coba sekali + ulang dua kali.
            retries={"total_max_attempts": 1 if cepat else 3, "mode": "standard"},
            # Checksum tambahan boto3 baru belum tentu diterima R2; cukup dihitung kalau API mewajibkan.
            request_checksum_calculation="when_required",
            response_checksum_validation="when_required",
        ),
    )


class PenyimpananR2:
    def __init__(self, klien, bucket: str, klien_hapus=None):
        self.klien = klien
        self.bucket = bucket
        self.klien_hapus = klien_hapus or klien

    def simpan(self, kunci: str, isi: BinaryIO, tipe_isi: str) -> None:
        # Aliran unggahan bisa sudah terbaca sebagian (cek ukuran); kirim dari awal.
        isi.seek(0)
        try:
            self.klien.put_object(Bucket=self.bucket, Key=kunci, Body=isi, ContentType=tipe_isi)
        except (ClientError, BotoCoreError):
            log.exception("Berkas %s gagal disimpan ke R2.", kunci)
            self.hapus(kunci)
            raise GalatApi(503, "PENYIMPANAN_GAGAL", "File belum bisa disimpan ke penyimpanan. Coba lagi sebentar lagi.")

    def hapus(self, kunci: str) -> None:
        try:
            self.klien_hapus.delete_object(Bucket=self.bucket, Key=kunci)
        except Exception:
            log.exception("Berkas %s gagal dihapus dari R2; perlu dibersihkan manual.", kunci)

    def ada(self, kunci: str) -> bool:
        try:
            self.klien.head_object(Bucket=self.bucket, Key=kunci)
        except ClientError as e:
            if e.response.get("Error", {}).get("Code") in ("404", "NoSuchKey", "NotFound"):
                return False
            raise
        return True

    def tautan_langsung(self, kunci: str, nama: str, tipe_isi: str, unduh: bool, detik: int) -> str | None:
        # Diimpor di sini: app.berkas memuat modul ini saat PENYIMPANAN=r2, jadi impor di atas akan melingkar.
        from app.berkas import aturan_tampil, disposisi_header

        try:
            # Klien cepat: pengecekan ini tidak boleh menahan jawaban melewati batas tunggu website.
            self.klien_hapus.head_object(Bucket=self.bucket, Key=kunci)
        except ClientError as e:
            if e.response.get("Error", {}).get("Code") in ("404", "NoSuchKey", "NotFound"):
                raise GalatApi(404, "TIDAK_DITEMUKAN", "File tidak ditemukan. Mungkin kontraknya sudah dihapus.")
            # Misalnya 403: token tanpa izin baca daftar. Tautan tetap diberikan.
            log.warning("Keberadaan berkas %s di R2 tidak bisa dicek: %s", kunci, e)
        except BotoCoreError as e:
            log.warning("Keberadaan berkas %s di R2 tidak bisa dicek: %s", kunci, e)
        tampilan = aturan_tampil(tipe_isi, unduh)
        return self.klien.generate_presigned_url(
            "get_object",
            Params={
                "Bucket": self.bucket,
                "Key": kunci,
                "ResponseContentType": tampilan.media_type,
                "ResponseContentDisposition": disposisi_header(tampilan.disposisi, nama),
            },
            ExpiresIn=detik,
        )
