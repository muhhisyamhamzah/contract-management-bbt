"""
Mengisi akun admin pertama, dan (opsional) akun contoh fiktif yang sama dengan src/data/akunContoh.ts.

    python seed.py --admin-email admin@kantor.go.id --admin-nama "Nama Admin"            # sandi ditanyakan
    python seed.py --admin-email admin@kantor.go.id --admin-nama "Nama Admin" --contoh   # + akun dan kontrak contoh

Aman dijalankan berulang: email yang sudah ada dilewati. Akun contoh HANYA untuk database pengembangan.
"""
import argparse
import getpass
import io
from datetime import date, datetime, timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import ZONA, pengaturan
from app import berkas
from app.format import hari_ini
from app.models import Akun, Dokumen, Kontrak
from app.security import MIN_PANJANG_SANDI, acak_sandi, sandi_terlalu_panjang

# Kata sandi semua akun contoh fiktif (dipakai juga di README dan uji browser). Hanya untuk database pengembangan.
SANDI_CONTOH = "contoh123"

AKUN_CONTOH = [
    dict(nama="Wahyu Contoh", email="wahyu.contoh@banktanah.id", email_notifikasi="wahyu.contoh.pribadi@gmail.com",
         jabatan="Kepala Divisi Umum", peran="pengguna"),
    dict(nama="Dewi Contoh", email="dewi.contoh@banktanah.id", email_notifikasi="dewi.contoh.pribadi@gmail.com",
         jabatan="Tim Pengadaan", peran="pengguna"),
    dict(nama="Rizal Contoh", email="rizal.contoh@banktanah.id", jabatan="Tim Pengadaan", peran="pengguna"),
    dict(nama="Sari Contoh", email="sari.contoh@banktanah.id", jabatan="Tim Pengadaan", peran="pengguna",
         aktif=False, nonaktif_alasan="Pindah divisi atau unit",
         nonaktif_keterangan="Pindah ke Divisi Keuangan Contoh", nonaktif_oleh="Admin Contoh"),
    dict(nama="Admin Contoh", email="admin.contoh@banktanah.id", jabatan="Tim IT", peran="admin"),
]


def isi_akun(db: Session, admin_email: str, admin_nama: str, admin_sandi: str, contoh: bool) -> list[str]:
    """Membuat akun yang belum ada. Mengembalikan email akun yang baru dibuat."""
    if len(admin_sandi) < MIN_PANJANG_SANDI or sandi_terlalu_panjang(admin_sandi):
        raise ValueError(f"Sandi admin harus {MIN_PANJANG_SANDI} karakter sampai 72 byte.")

    calon = [dict(nama=admin_nama.strip(), email=admin_email, jabatan="Admin", peran="admin", sandi=admin_sandi)]
    if contoh:
        calon += [dict(a, sandi=SANDI_CONTOH) for a in AKUN_CONTOH]

    ada = set(db.scalars(select(Akun.email)))
    dibuat = []
    sekarang = datetime.now(ZONA)
    for isi in calon:
        isi = dict(isi)
        email = isi.pop("email").strip().lower()
        if email in ada:
            continue
        sandi = isi.pop("sandi")
        if not isi.get("aktif", True):
            isi["nonaktif_waktu"] = sekarang - timedelta(days=3)
        db.add(Akun(email=email, password_hash=acak_sandi(sandi), **isi))
        ada.add(email)
        dibuat.append(email)
    db.commit()
    return dibuat


# --- Kontrak contoh (fase 3A) ---
# Salinan src/data/kontrakContoh.ts: semua fiktif dan berkata "Contoh". JANGAN memakai isi PKS asli.
# Tanggal dihitung dari hari ini, jadi statusnya tetap bervariasi kapan pun seed dijalankan.


def _hari(n: int) -> date:
    return hari_ini() + timedelta(days=n)


def _versi(dasar: dict, **ubah) -> dict:
    ketentuan = {**dasar["ketentuan"], **ubah.pop("ketentuan", {})}
    return {**dasar, **ubah, "ketentuan": ketentuan}


def _teks_versi(v: dict) -> dict:
    """Tanggal di versi disimpan sebagai teks YYYY-MM-DD (bentuk VersiKontrak di API)."""
    return {k: (x.isoformat() if isinstance(x, date) else x) for k, x in v.items()}


_KOSONG = {"pengakhiran": "", "denda": "", "jaminan": "", "keterangan": ""}

_DASAR_3 = {
    "nama": "Kerja sama pemanfaatan lahan", "penyedia": "PT Contoh Agro Lestari", "nomorPks": "015/BBT/PKS/2026",
    "tanggalPks": _hari(-348), "tanggalMulai": _hari(-344), "tanggalBerakhir": _hari(-262), "nilai": 700_000_000,
    "ketentuan": {**_KOSONG, "pengakhiran": "Pasal 9: Kontrak bisa diakhiri sepihak kalau lahan dipakai di luar peruntukan yang disepakati."},
    "perpanjangan": "belum",
}
_DASAR_5 = {
    "nama": "Pengembangan sistem informasi", "penyedia": "PT Contoh Solusi Digital", "nomorPks": "031/BBT/PKS/2026",
    "tanggalPks": _hari(-279), "tanggalMulai": _hari(-275), "tanggalBerakhir": _hari(-33), "nilai": 900_000_000,
    "ketentuan": {
        "pengakhiran": "Pasal 12: Bisa diakhiri lebih awal kalau penyedia melanggar dan tidak memperbaiki dalam 10 hari kerja.",
        "denda": "Pasal 13: Terlambat serah terima: denda 1‰ per hari, maksimal 1% nilai pekerjaan.",
        "jaminan": "Pasal 15: Jaminan pelaksanaan 5% dari nilai kontrak, berlaku sampai serah terima pekerjaan (contoh).",
        "keterangan": "",
    },
    "perpanjangan": "belum",
}
_JAMINAN_3 = "Pasal 11: Jaminan pelaksanaan 5% (contoh)."


def _adendum_3(ke: int, tanggal: int, akhir: int, nilai: int, **ketentuan) -> tuple:
    return ("Adendum", f"Adendum {ke} Contoh.pdf", _hari(tanggal),
            _versi(_DASAR_3, tanggalBerakhir=_hari(akhir), nilai=nilai, perpanjangan="diperpanjang", ketentuan=ketentuan))


def _kontrak(nama, penyedia, nomor, mulai, akhir, nilai, perpanjangan="belum", ketentuan=None, dokumen=None, **lain):
    """Satu kontrak contoh. Tanggal PKS = 4 hari sebelum awal kontrak. Dokumen: (jenis, nama, tanggal, versi)."""
    tanggal_pks = _hari(mulai - 4)
    nama_pks = f"PKS {nomor.replace('/', '-')}.pdf"
    return dict(
        nama=nama, penyedia=penyedia, nomor_pks=nomor, tanggal_pks=tanggal_pks, tanggal_mulai=_hari(mulai),
        tanggal_berakhir=_hari(akhir), nilai=nilai, perpanjangan=perpanjangan, ketentuan={**_KOSONG, **(ketentuan or {})},
        dokumen=dokumen or [("PKS utama", nama_pks, tanggal_pks, None)], **lain,
    )


KONTRAK_CONTOH = [
    # Sudah lewat
    _kontrak("Survei dan pengukuran bidang tanah", "PT Contoh Geospasial", "019/BBT/PKS/2025", -374, -10, 2_100_000_000,
             "proses", {"denda": "Pasal 14: Terlambat menyerahkan laporan akhir: denda 1‰ per hari, maksimal 5% nilai kontrak.",
                        "keterangan": "Penyedia meminta perpanjangan 30 hari. Menunggu keputusan kepala divisi."}),
    _kontrak("Jasa penilaian aset", "KJPP Contoh", "008/BBT/PKS/2026", -281, -8, 285_000_000),
    # Segera habis
    _kontrak("Kerja sama pemanfaatan lahan", "PT Contoh Agro Lestari", "015/BBT/PKS/2026", -344, 18, 1_200_000_000, "proses",
             {"pengakhiran": _DASAR_3["ketentuan"]["pengakhiran"],
              "keterangan": "Sudah lima kali adendum. Adendum 6 untuk perpanjangan berikutnya sedang diproses."},
             dokumen=[
                 ("PKS utama", "PKS 015-BBT-PKS-2026.pdf", _hari(-348), _DASAR_3),
                 _adendum_3(1, -280, -202, 800_000_000, keterangan="Adendum 1: perpanjangan 2 bulan."),
                 _adendum_3(2, -210, -142, 900_000_000, jaminan=_JAMINAN_3, keterangan="Adendum 2: perpanjangan 2 bulan dan tambahan jaminan."),
                 _adendum_3(3, -150, -82, 1_000_000_000, jaminan=_JAMINAN_3, keterangan="Adendum 3: perpanjangan 2 bulan."),
                 _adendum_3(4, -90, -22, 1_100_000_000, keterangan="Adendum 4: perpanjangan 2 bulan, jaminan dihapus."),
                 _adendum_3(5, -20, 18, 1_200_000_000, keterangan="Sudah lima kali adendum. Adendum 5 memperpanjang masa kontrak."),
             ]),
    _kontrak("Jasa konsultan hukum", "Kantor Hukum Contoh dan Rekan", "027/BBT/PKS/2026", -313, 23, 640_000_000),
    _kontrak("Pengembangan sistem informasi", "PT Contoh Solusi Digital", "031/BBT/PKS/2026", -275, 27, 980_000_000, "proses",
             {**_DASAR_5["ketentuan"], "keterangan": "Pelatihan pengguna dijadwalkan minggu depan."},
             dokumen=[
                 ("PKS utama", "PKS 031-BBT-PKS-2026.pdf", _hari(-279), _DASAR_5),
                 ("Adendum", "Adendum 1 Contoh.pdf", _hari(-60),
                  _versi(_DASAR_5, tanggalBerakhir=_hari(27), nilai=980_000_000, perpanjangan="diperpanjang",
                         ketentuan={"keterangan": "Adendum 1: perpanjangan 2 bulan untuk pelatihan pengguna."})),
             ]),
    _kontrak("Pemeliharaan gedung kantor", "PT Contoh Graha Prima", "036/BBT/PKS/2026", -300, 65, 450_000_000,
             ketentuan={"denda": "Pasal 8: Respons kerusakan lebih dari 2×24 jam dikenai denda Rp 500.000 per kejadian."}),
    # Berjalan
    _kontrak("Audit laporan keuangan", "KAP Contoh", "044/BBT/PKS/2026", -240, 125, 310_000_000,
             ketentuan={"keterangan": "Pasal 5: Draf laporan audit wajib diserahkan paling lambat 60 hari sebelum kontrak berakhir."}),
    _kontrak("Kerja sama pengembangan kawasan", "PT Contoh Properti", "040/BBT/PKS/2026", -132, 232, 2_400_000_000),
    # Selesai
    _kontrak("Penyusunan kajian kelayakan", "PT Contoh Konsultan", "003/BBT/PKS/2026", -282, -133, 195_000_000, "tidak",
             ditandai_selesai=True, keterangan_selesai="Pekerjaan diterima lengkap. BAST sudah ditandatangani kedua pihak."),
]


def pdf_contoh(judul: str) -> bytes:
    """PDF satu halaman yang sah bertuliskan "Dokumen contoh fiktif", supaya pratinjau di website bisa dicoba."""
    aman = judul.encode("latin-1", "replace").decode("latin-1").replace("\\", "").replace("(", "").replace(")", "")
    isi = f"BT /F1 18 Tf 72 760 Td (Dokumen contoh fiktif) Tj 0 -28 Td /F1 12 Tf ({aman}) Tj ET".encode("latin-1")
    objek = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] /Contents 4 0 R /Resources << /Font << /F1 5 0 R >> >> >>",
        b"<< /Length " + str(len(isi)).encode() + b" >>\nstream\n" + isi + b"\nendstream",
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
    ]
    keluar = bytearray(b"%PDF-1.4\n")
    posisi = []
    for i, o in enumerate(objek, 1):
        posisi.append(len(keluar))
        keluar += f"{i} 0 obj\n".encode() + o + b"\nendobj\n"
    xref = len(keluar)
    keluar += f"xref\n0 {len(objek) + 1}\n0000000000 65535 f \n".encode()
    keluar += b"".join(f"{p:010d} 00000 n \n".encode() for p in posisi)
    keluar += f"trailer\n<< /Size {len(objek) + 1} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF\n".encode()
    return bytes(keluar)


def isi_kontrak_contoh(db: Session) -> list[str]:
    """Menambah kontrak contoh fiktif beserta file PDF contohnya. Nomor PKS yang sudah ada dilewati.
    Tidak meng-commit dan tidak mencatat riwayat (data awal). Mengembalikan nomor PKS yang ditambahkan."""
    ditambah: list[str] = []
    for c in KONTRAK_CONTOH:
        if db.scalars(select(Kontrak.id).where(Kontrak.nomor_pks == c["nomor_pks"])).first() is not None:
            continue
        ket = c["ketentuan"]
        k = Kontrak(
            nama=c["nama"], penyedia=c["penyedia"], nomor_pks=c["nomor_pks"], tanggal_pks=c["tanggal_pks"],
            tanggal_mulai=c["tanggal_mulai"], tanggal_berakhir=c["tanggal_berakhir"], nilai=c["nilai"],
            ketentuan_pengakhiran=ket["pengakhiran"], ketentuan_denda=ket["denda"], ketentuan_jaminan=ket["jaminan"],
            ketentuan_keterangan=ket["keterangan"], perpanjangan=c["perpanjangan"],
            ditandai_selesai=c.get("ditandai_selesai", False), keterangan_selesai=c.get("keterangan_selesai", ""),
            revisi=1,
        )
        db.add(k)
        db.flush()
        for jenis, nama_file, tanggal, versi in c["dokumen"]:
            isi = pdf_contoh(nama_file)
            kunci = berkas.buat_kunci(k.id)
            berkas.simpan_berkas(kunci, io.BytesIO(isi), "application/pdf")
            db.add(Dokumen(
                kontrak_id=k.id, nama=nama_file, jenis=jenis, ukuran=len(isi), tipe_isi="application/pdf",
                tanggal=tanggal, kunci_berkas=kunci, versi=_teks_versi(versi) if versi else None,
            ))
        ditambah.append(c["nomor_pks"])
    db.flush()
    return ditambah


def main() -> None:
    p = argparse.ArgumentParser(description="Isi akun admin pertama dan akun contoh fiktif.")
    p.add_argument("--admin-email", required=True)
    p.add_argument("--admin-nama", required=True)
    p.add_argument("--contoh", action="store_true", help="tambahkan akun dan kontrak contoh fiktif (hanya untuk pengembangan)")
    a = p.parse_args()

    sandi = getpass.getpass("Sandi admin (tidak tampil saat diketik): ")
    if sandi != getpass.getpass("Ulangi sandi admin: "):
        raise SystemExit("Sandi tidak sama.")

    from app.database import SesiLokal

    with SesiLokal() as db:
        dibuat = isi_akun(db, a.admin_email, a.admin_nama, sandi, a.contoh)
        kontrak = []
        if a.contoh:
            kontrak = isi_kontrak_contoh(db)
            db.commit()
    print(f"{len(dibuat)} akun dibuat: {', '.join(dibuat) or '-'}")
    if a.contoh:
        tempat = berkas.FOLDER if pengaturan.penyimpanan == "disk" else f"bucket R2 {pengaturan.r2_bucket}"
        print(f"{len(kontrak)} kontrak contoh dibuat. File contohnya di {tempat}.")
        print(f"Sandi akun contoh: {SANDI_CONTOH}")


if __name__ == "__main__":
    main()
