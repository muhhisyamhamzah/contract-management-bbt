"""Pengingat kontrak harian: email dan Web Push untuk tahap 3, 2, 1 bulan (docs/RANCANGAN-BACKEND.md bagian 6).

Dijalankan backend sendiri pukul 08.30 WIB, Senin sampai Jumat (app/jadwal_pengingat.py). Mencoba manual:
    cd backend && .venv/bin/python kirim_pengingat.py

Aturan:
- Pengingat dikirim ke semua akun aktif. Email ke email kantor, ditambah email pengingat pribadi kalau diisi.
  Web Push hanya ke browser yang sudah mengizinkan (tabel langganan_push).
- Hanya tahap TERBARU per kontrak yang dikirim (sama dengan lonceng), jadi jalan pertama tidak menumpuk 3+2+1.
- Satu baris pengingat_terkirim diklaim dulu (INSERT, unik), baru dikirim. Cron yang jalan dua kali atau bersamaan
  tidak bisa mengklaim baris yang sama, jadi tidak ada kiriman dobel.
- Gagal kirim (SMTP mati, layanan push galat) menghapus klaimnya lagi, jadi dicoba ulang besok.
- Satu email per akun, isinya seluruh isi lonceng hari ini (sama dengan "Lihat contoh email" di Profil).
- Satu push per kontrak; lebih dari 3 sekaligus diringkas menjadi satu push.
- Akun tanpa langganan push tidak diklaim kanal push, supaya browser yang baru diizinkan tetap menerima pengingat.
- EMAIL=log: email tidak dikirim dan TIDAK dicatat terkirim, supaya setelah SMTP aktif tahap yang sedang berjalan
  tetap dikirim lewat email.
"""
import logging
from collections.abc import Callable
from dataclasses import dataclass
from datetime import date

from sqlalchemy import delete, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.config import pengaturan
from app.kirim_email import GagalKirim
from app.kirim_email import kirim_email as kirim_email_asli
from app.kirim_push import kirim_push as kirim_push_asli
from app.models import Akun, Kontrak, LanggananPush, PengingatTerkirim
from app.pengingat import Notifikasi, susun_email, susun_email_html, susun_notifikasi

log = logging.getLogger("kirim_pengingat")

# Lebih dari ini dalam sekali jalan: satu push ringkasan, bukan satu push per kontrak.
MAKS_PUSH_TERPISAH = 3


@dataclass
class Laporan:
    email: int = 0
    push: int = 0
    gagal: int = 0
    langganan_dihapus: int = 0


def _klaim(db: Session, akun_id: int, daftar: list[Notifikasi], kanal: str) -> dict[int, Notifikasi]:
    """Mengklaim tahap yang belum tercatat. Mengembalikan {id baris: notifikasi} yang berhasil diklaim."""
    diklaim: dict[int, Notifikasi] = {}
    for n in daftar:
        baris_id = db.scalar(
            insert(PengingatTerkirim)
            .values(kontrak_id=n.kontrak_id, tahap=n.tahap, tanggal_berakhir=n.tanggal_berakhir, kanal=kanal, akun_id=akun_id)
            .on_conflict_do_nothing(constraint="uq_pengingat_terkirim")
            .returning(PengingatTerkirim.id)
        )
        if baris_id is not None:
            diklaim[baris_id] = n
    db.commit()
    return diklaim


def _lepas(db: Session, ids) -> None:
    db.execute(delete(PengingatTerkirim).where(PengingatTerkirim.id.in_(list(ids))))
    db.commit()


def alamat_email(akun: Akun) -> list[str]:
    """Email kantor, ditambah email pribadi kalau diisi dan berbeda."""
    pribadi = (akun.email_notifikasi or "").strip()
    if pribadi and pribadi.lower() != akun.email.lower():
        return [akun.email, pribadi]
    return [akun.email]


def jalankan(
    db: Session,
    hari_ini: date,
    kirim_email: Callable[..., None] = kirim_email_asli,
    kirim_push: Callable[..., str] = kirim_push_asli,
    email_aktif: bool | None = None,
) -> Laporan:
    """`email_aktif` None = mengikuti EMAIL di .env (smtp → aktif, log → hanya dicatat di log, tanpa klaim)."""
    if email_aktif is None:
        email_aktif = pengaturan.email == "smtp"
    lap = Laporan()
    lonceng = susun_notifikasi(db.scalars(select(Kontrak).order_by(Kontrak.id)).all(), hari_ini)
    pengingat = [n for n in lonceng if n.jenis == "pengingat"]
    if not pengingat:
        return lap

    for akun in db.scalars(select(Akun).where(Akun.aktif.is_(True)).order_by(Akun.id)).all():
        # Email.
        if not email_aktif:
            log.info("EMAIL=log: email pengingat untuk akun %s tidak dikirim dan tidak dicatat.", akun.id)
        baru = _klaim(db, akun.id, pengingat, "email") if email_aktif else {}
        if baru:
            # Email kantor, lalu email pribadi kalau diisi (Hisyam 8 Des 2026: kedua alamat sekaligus).
            # Klaim hanya dilepas kalau semua alamat gagal; kalau tidak, alamat yang sudah menerima akan dikirimi lagi.
            subjek, isi = susun_email(akun.nama, lonceng)
            html = susun_email_html(akun.nama, lonceng, pengaturan.daftar_asal[0] if pengaturan.daftar_asal else None)
            terkirim = 0
            for ke in alamat_email(akun):
                try:
                    kirim_email(ke, subjek, isi, html=html)
                    terkirim += 1
                except GagalKirim as e:
                    log.warning("%s", e)
                    lap.gagal += 1
            lap.email += terkirim
            if not terkirim:
                log.warning("Email pengingat akun %s gagal semua. Dicoba lagi besok.", akun.id)
                _lepas(db, baru)

        # Web Push.
        langganan = db.scalars(select(LanggananPush).where(LanggananPush.akun_id == akun.id)).all()
        if not langganan:
            continue
        baru = _klaim(db, akun.id, pengingat, "push")
        if not baru:
            continue
        pesan = [(n.judul, n.isi, f"/kontrak/{n.kontrak_id}") for n in baru.values()]
        if len(pesan) > MAKS_PUSH_TERPISAH:
            pesan = [("Pengingat kontrak", f"{len(pesan)} kontrak perlu diurus", "/")]
        terkirim, ada_gagal = 0, False
        for l in langganan:
            hasil = [kirim_push(l, judul, isi, url) for judul, isi, url in pesan]
            terkirim += hasil.count("terkirim")
            ada_gagal = ada_gagal or "gagal" in hasil
            if "kedaluwarsa" in hasil:
                db.delete(l)
                db.commit()
                lap.langganan_dihapus += 1
        if terkirim:
            lap.push += terkirim
        else:
            # Tidak ada browser yang menerima: dicoba lagi besok (atau di browser baru akun ini).
            _lepas(db, baru)
            if ada_gagal:
                lap.gagal += 1
    return lap


def main() -> None:
    from app.database import SesiLokal
    from app.format import hari_ini

    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    with SesiLokal() as db:
        lap = jalankan(db, hari_ini())
    print(
        f"Pengingat {hari_ini().isoformat()}: email {lap.email}, push {lap.push}, gagal {lap.gagal}, "
        f"langganan kedaluwarsa dihapus {lap.langganan_dihapus}."
    )


if __name__ == "__main__":
    main()
