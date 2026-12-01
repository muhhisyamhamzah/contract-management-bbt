"""Membuat pasangan kunci VAPID untuk Web Push. Hasilnya disalin SENDIRI ke backend/.env (tidak ditulis ke file).

    cd backend && .venv/bin/python buat_kunci_vapid.py

Kunci privat jangan dibagikan atau di-commit. Kalau kunci diganti, semua browser harus mengizinkan notifikasi lagi.
"""
from cryptography.hazmat.primitives import serialization
from py_vapid import Vapid02
from py_vapid.utils import b64urlencode


def buat_kunci() -> tuple[str, str]:
    """(kunci publik untuk browser, kunci privat untuk server), keduanya base64url tanpa padding."""
    v = Vapid02()
    v.generate_keys()
    publik = v.public_key.public_bytes(serialization.Encoding.X962, serialization.PublicFormat.UncompressedPoint)
    privat = v.private_key.private_bytes(
        serialization.Encoding.DER, serialization.PrivateFormat.PKCS8, serialization.NoEncryption()
    )
    return b64urlencode(publik), b64urlencode(privat)


if __name__ == "__main__":
    publik, privat = buat_kunci()
    print("Salin sendiri tiga baris ini ke backend/.env; jangan dibagikan:\n")
    print(f"VAPID_PUBLIK={publik}")
    print(f"VAPID_PRIVAT={privat}")
    print("VAPID_KONTAK=mailto:")
    print("\nIsi VAPID_KONTAK dengan email tim IT, misalnya mailto:it@kantor.go.id, lalu nyalakan ulang backend.")
