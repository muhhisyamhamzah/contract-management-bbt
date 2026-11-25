"""Pembantu uji kontrak: isian fiktif dan pengiriman multipart."""
import json

ISIAN = {
    "nama": "Jasa Contoh Kebersihan",
    "penyedia": "PT Contoh Bersih",
    "nomorPks": "001/CONTOH/PKS/2026",
    "tanggalPks": "2026-01-10",
    "tanggalMulai": "2026-02-01",
    "tanggalBerakhir": "2027-01-31",
    "nilai": 150000000,
}

PDF = ("PKS Contoh.pdf", b"%PDF-1.4 contoh", "application/pdf")


def kirim_kontrak(klien, token, data=None, file=PDF, kunci=None, data_teks=None):
    """POST /api/kontrak. `file=None` berarti tanpa filePks; `data_teks` mengirim teks mentah."""
    files = {"filePks": file} if file is not None else None
    teks = data_teks if data_teks is not None else json.dumps(ISIAN if data is None else data)
    headers = dict(token)
    if kunci:
        headers["Idempotency-Key"] = kunci
    return klien.post("/api/kontrak", data={"data": teks}, files=files, headers=headers)


def buat_kontrak(klien, token, **ubah):
    r = kirim_kontrak(klien, token, {**ISIAN, **ubah})
    assert r.status_code == 201, r.text
    return r.json()
