"""Jadwal dan isi pengingat 3, 2, 1 bulan di backend (rancangan bagian 6).

Padanan persis dari website: geser_bulan = geserBulan (src/lib/format.ts), susun_notifikasi = susunNotifikasi
(src/lib/notifikasi.ts), dan susun_email = DialogContohEmail. Id notifikasi harus sama, karena status dibaca disimpan
per id dan website memakai id yang sama.
"""
import calendar
from collections.abc import Iterable
from dataclasses import dataclass
from datetime import date
from html import escape
from typing import Literal

from app.config import pengaturan
from app.format import format_tanggal
from app.models import Kontrak

# Tahap pengingat (bulan kalender sebelum kontrak habis), dari yang paling awal. Sama dengan TAHAP_PENGINGAT_BULAN.
TAHAP = (3, 2, 1)
# Berapa hari ke belakang notifikasi masih ditampilkan. Sama dengan BATAS_HARI_NOTIFIKASI.
BATAS_HARI_NOTIFIKASI = 120
NAMA_APLIKASI = "Contract Management BBT"


@dataclass(frozen=True)
class Notifikasi:
    id: str
    judul: str
    isi: str
    tanggal: date
    kontrak_id: int
    jenis: Literal["pengingat", "lewat"]
    tahap: int | None
    tanggal_berakhir: date


def geser_bulan(t: date, bulan: int) -> date:
    """Geser sekian bulan kalender. Tanggal yang tidak ada di bulan tujuan menjadi hari terakhir bulan itu."""
    indeks = t.year * 12 + (t.month - 1) + bulan
    tahun, bulan_tujuan = divmod(indeks, 12)
    hari_terakhir = calendar.monthrange(tahun, bulan_tujuan + 1)[1]
    return date(tahun, bulan_tujuan + 1, min(t.day, hari_terakhir))


def susun_notifikasi(daftar: Iterable[Kontrak], hari_ini: date) -> list[Notifikasi]:
    """Satu notifikasi per kontrak: "sudah lewat", atau tahap pengingat terbaru yang tanggalnya sudah tiba."""
    hasil: list[Notifikasi] = []
    for k in daftar:
        if k.ditandai_selesai:
            continue
        akhir = k.tanggal_berakhir
        if akhir < hari_ini:
            hasil.append(Notifikasi(
                id=f"{k.id}-lewat-{akhir.isoformat()}",
                judul="Kontrak sudah lewat",
                isi=f'"{k.nama}" belum diperpanjang atau ditandai selesai.',
                tanggal=akhir, kontrak_id=k.id, jenis="lewat", tahap=None, tanggal_berakhir=akhir,
            ))
            continue
        tiba = [(b, geser_bulan(akhir, -b)) for b in TAHAP if geser_bulan(akhir, -b) <= hari_ini]
        if tiba:
            bulan, tanggal = tiba[-1]
            hasil.append(Notifikasi(
                id=f"{k.id}-tahap-{bulan}-{akhir.isoformat()}",
                judul=f"Pengingat {bulan} bulan",
                isi=f'"{k.nama}" habis {format_tanggal(akhir)}.',
                tanggal=tanggal, kontrak_id=k.id, jenis="pengingat", tahap=bulan, tanggal_berakhir=akhir,
            ))
    hasil = [n for n in hasil if (n.tanggal - hari_ini).days >= -BATAS_HARI_NOTIFIKASI]
    # Terbaru dulu; urutan stabil untuk tanggal yang sama (sama dengan sort di website).
    return sorted(hasil, key=lambda n: n.tanggal, reverse=True)


def susun_email(nama: str, daftar: list[Notifikasi]) -> tuple[str, str]:
    """Subjek dan isi teks email pengingat, sama dengan contoh di halaman Profil (DialogContohEmail)."""
    subjek = f"Pengingat kontrak: {len(daftar)} kontrak perlu diurus"
    baris = [f"Halo {nama},", "", "Kontrak berikut perlu diperpanjang, diadendum, atau ditandai selesai:", ""]
    baris += [f"- {n.judul} ({format_tanggal(n.tanggal)}): {n.isi}" for n in daftar]
    baris += ["", f"Buka {NAMA_APLIKASI} dan masuk dengan email kantor untuk melihat rinciannya."]
    if pengaturan.daftar_asal:
        baris.append(pengaturan.daftar_asal[0])
    return subjek, "\n".join(baris)


# --- Email HTML (Hisyam 9 Des 2026: "buatkan lebih rapi") ---
# Tabel dan gaya langsung di tiap elemen: cara yang paling aman di Gmail, Outlook, dan Zimbra kantor.
# Warna dari src/index.css: judul #13254F, aksi #2B4C9B, segera (kuning) untuk pengingat, lewat (merah) untuk lewat.
# Isinya sama dengan versi teks (susun_email); teks tetap ikut dikirim untuk aplikasi yang tidak menampilkan HTML.

_HURUF = "Arial, Helvetica, sans-serif"
_WARNA_LABEL = {"pengingat": ("#FBF0D3", "#7A5700"), "lewat": ("#F9DDD5", "#8C2410")}


def _baris_html(n: Notifikasi, alamat: str | None) -> str:
    latar, teks = _WARNA_LABEL[n.jenis]
    detail = (
        f'<a href="{escape(alamat)}/kontrak/{n.kontrak_id}" style="color:#2B4C9B;font-weight:bold;'
        f'text-decoration:none;font-size:14px;">Lihat detail kontrak &rarr;</a>'
        if alamat else ""
    )
    return f"""<tr><td style="padding:0 0 12px 0;">
<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="border:1px solid #E4E7EF;border-radius:10px;">
<tr><td style="padding:16px 18px;font-family:{_HURUF};">
<span style="display:inline-block;background:{latar};color:{teks};font-size:12px;font-weight:bold;padding:4px 10px;border-radius:999px;">{escape(n.judul)}</span>
<p style="margin:10px 0 4px 0;font-size:15px;line-height:22px;color:#1A2142;">{escape(n.isi)}</p>
<p style="margin:0 0 {10 if detail else 0}px 0;font-size:13px;color:#59627D;">{"Berakhir" if n.jenis == "lewat" else "Tanggal pengingat"}: {format_tanggal(n.tanggal)}</p>
{detail}
</td></tr></table>
</td></tr>"""


def susun_email_html(nama: str, daftar: list[Notifikasi], alamat: str | None) -> str:
    """Versi HTML email pengingat. `alamat` = alamat website (tanpa / di akhir); kosong = tanpa tautan."""
    alamat = alamat.rstrip("/") if alamat else None
    jumlah = f"{len(daftar)} kontrak perlu diurus"
    logo = (
        f'<img src="{escape(alamat)}/logo-bbt.png" width="120" height="48" alt="Bank Tanah" '
        f'style="display:block;border:0;height:48px;width:120px;">'
        if alamat else f'<span style="font-size:16px;font-weight:bold;color:#13254F;">{NAMA_APLIKASI}</span>'
    )
    tombol = (
        f"""<table role="presentation" cellpadding="0" cellspacing="0" style="margin:8px 0 0 0;"><tr>
<td style="background:#2B4C9B;border-radius:8px;">
<a href="{escape(alamat)}/" style="display:inline-block;padding:12px 22px;font-family:{_HURUF};font-size:15px;font-weight:bold;color:#FFFFFF;text-decoration:none;">Buka {NAMA_APLIKASI}</a>
</td></tr></table>"""
        if alamat else ""
    )
    baris = "\n".join(_baris_html(n, alamat) for n in daftar)
    return f"""<!DOCTYPE html>
<html lang="id"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Pengingat kontrak</title></head>
<body style="margin:0;padding:0;background:#F1F3F8;">
<div style="display:none;max-height:0;overflow:hidden;">{jumlah}</div>
<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="background:#F1F3F8;">
<tr><td align="center" style="padding:24px 12px;">
<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="max-width:600px;background:#FFFFFF;border:1px solid #E4E7EF;border-radius:12px;">
<tr><td style="padding:20px 28px;border-bottom:1px solid #ECEEF3;font-family:{_HURUF};">{logo}</td></tr>
<tr><td style="padding:24px 28px 8px 28px;font-family:{_HURUF};">
<h1 style="margin:0 0 6px 0;font-size:22px;line-height:28px;color:#13254F;">Pengingat kontrak</h1>
<p style="margin:0 0 4px 0;font-size:15px;color:#1A2142;">Halo {escape(nama)},</p>
<p style="margin:0 0 18px 0;font-size:15px;line-height:22px;color:#1A2142;">Ada <strong>{jumlah}</strong>. Kontrak berikut perlu diperpanjang, diadendum, atau ditandai selesai:</p>
</td></tr>
<tr><td style="padding:0 28px;"><table role="presentation" width="100%" cellpadding="0" cellspacing="0">
{baris}
</table></td></tr>
<tr><td style="padding:8px 28px 28px 28px;font-family:{_HURUF};">
<p style="margin:0;font-size:14px;line-height:21px;color:#59627D;">Masuk dengan email kantor untuk melihat rinciannya.</p>
{tombol}
</td></tr>
</table>
<p style="margin:16px 0 0 0;max-width:600px;font-family:{_HURUF};font-size:12px;line-height:18px;color:#59627D;">Email ini dikirim otomatis oleh {NAMA_APLIKASI}. Mohon tidak membalas email ini.</p>
</td></tr></table>
</body></html>"""
