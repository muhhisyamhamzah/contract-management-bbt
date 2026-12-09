"""kirim_pengingat.py: pengingat 3, 2, 1 bulan lewat email dan Web Push, tepat sekali (rancangan bagian 6)."""
from datetime import date

import pytest
from sqlalchemy import select

from app.kirim_email import GagalKirim
from app.models import LanggananPush, PengingatTerkirim
from kirim_pengingat import jalankan
from tests.test_tabel import simpan_kontrak

# Kontrak berakhir 13 Des 2026: tahap 13 Sep, 13 Okt, 13 Nov.
HARI_TAHAP_1 = date(2026, 11, 20)


class Kotak:
    """Email dan push tiruan yang mencatat setiap kiriman."""

    def __init__(self):
        self.email, self.push = [], []
        self.email_gagal = False
        self.hasil_push = "terkirim"

    def kirim_email(self, ke, subjek, isi, html=None):
        if self.email_gagal:
            raise GagalKirim("SMTP mati")
        self.email.append((ke, subjek, isi))
        self.html = html

    def kirim_push(self, langganan, judul, isi, url):
        self.push.append((langganan.endpoint, judul, isi, url))
        return self.hasil_push


@pytest.fixture
def kotak():
    return Kotak()


def _jalan(db, kotak, hari=HARI_TAHAP_1, email_aktif=True):
    return jalankan(db, hari, kirim_email=kotak.kirim_email, kirim_push=kotak.kirim_push, email_aktif=email_aktif)


def _langganan(db, akun, endpoint="https://push.contoh/1"):
    db.add(LanggananPush(akun_id=akun.id, endpoint=endpoint, p256dh="p", auth="a"))
    db.commit()


def test_tahap_terbaru_dikirim_sekali_ke_semua_akun_aktif(db, buat_akun, kotak):
    buat_akun(email="wahyu@contoh.id")
    buat_akun(nama="Dewi Contoh", email="dewi@contoh.id")
    buat_akun(nama="Budi Contoh", email="budi@contoh.id", aktif=False)
    simpan_kontrak(db, tanggal_berakhir=date(2026, 12, 13))
    lap = _jalan(db, kotak)
    assert sorted(ke for ke, _, _ in kotak.email) == ["dewi@contoh.id", "wahyu@contoh.id"]
    assert lap.email == 2 and lap.gagal == 0
    _, subjek, isi = kotak.email[0]
    assert subjek == "Pengingat kontrak: 1 kontrak perlu diurus" and "Pengingat 1 bulan" in isi
    # Hanya tahap terbaru (1 bulan) yang diklaim, bukan 3+2+1.
    assert {t.tahap for t in db.scalars(select(PengingatTerkirim))} == {1}


def test_jalan_kedua_hari_sama_tidak_dobel(db, buat_akun, kotak):
    a = buat_akun(email="wahyu@contoh.id")
    _langganan(db, a)
    simpan_kontrak(db, tanggal_berakhir=date(2026, 12, 13))
    _jalan(db, kotak)
    lap = _jalan(db, kotak)
    assert (lap.email, lap.push) == (0, 0)
    assert len(kotak.email) == 1 and len(kotak.push) == 1


def test_belum_ada_tahap_tidak_mengirim(db, buat_akun, kotak):
    buat_akun()
    simpan_kontrak(db, tanggal_berakhir=date(2027, 6, 30))
    assert _jalan(db, kotak).email == 0 and kotak.email == []


def test_email_ke_kantor_dan_pribadi_kalau_pribadi_diisi(db, buat_akun, kotak):
    # Hisyam 8 Des 2026: pengingat ke kedua alamat sekaligus, bukan hanya email pribadi.
    buat_akun(email="wahyu@contoh.id", email_notifikasi="wahyu.pribadi@contoh.id")
    simpan_kontrak(db, tanggal_berakhir=date(2026, 12, 13))
    assert _jalan(db, kotak).email == 2
    assert [ke for ke, _, _ in kotak.email] == ["wahyu@contoh.id", "wahyu.pribadi@contoh.id"]
    assert _jalan(db, kotak).email == 0  # hari yang sama: tidak dobel


def test_email_pribadi_kosong_hanya_ke_kantor(db, buat_akun, kotak):
    buat_akun(email="wahyu@contoh.id", email_notifikasi=None)
    simpan_kontrak(db, tanggal_berakhir=date(2026, 12, 13))
    _jalan(db, kotak)
    assert [ke for ke, _, _ in kotak.email] == ["wahyu@contoh.id"]


def test_satu_alamat_gagal_yang_lain_tetap_terkirim_dan_tidak_diulang(db, buat_akun, kotak):
    # Kalau klaim dilepas, besok alamat yang sudah menerima akan mendapat email yang sama lagi.
    buat_akun(email="wahyu@contoh.id", email_notifikasi="wahyu.pribadi@contoh.id")
    simpan_kontrak(db, tanggal_berakhir=date(2026, 12, 13))
    asli = kotak.kirim_email

    def gagal_ke_pribadi(ke, subjek, isi, html=None):
        if ke == "wahyu.pribadi@contoh.id":
            raise GagalKirim("kotak masuk penuh")
        asli(ke, subjek, isi, html=html)

    kotak.kirim_email = gagal_ke_pribadi
    lap = _jalan(db, kotak)
    assert (lap.email, lap.gagal) == (1, 1)
    assert [t.kanal for t in db.scalars(select(PengingatTerkirim))] == ["email"]
    kotak.kirim_email = asli
    assert _jalan(db, kotak, date(2026, 11, 21)).email == 0


def test_kontrak_selesai_tidak_diingatkan(db, buat_akun, kotak):
    buat_akun()
    simpan_kontrak(db, tanggal_berakhir=date(2026, 12, 13), ditandai_selesai=True)
    assert _jalan(db, kotak).email == 0


def test_kontrak_lewat_tidak_memicu_email(db, buat_akun, kotak):
    buat_akun()
    simpan_kontrak(db, tanggal_berakhir=date(2026, 11, 1))
    assert _jalan(db, kotak).email == 0


def test_adendum_tanggal_baru_dikirim_lagi(db, buat_akun, kotak):
    buat_akun()
    k = simpan_kontrak(db, tanggal_berakhir=date(2026, 12, 13))
    _jalan(db, kotak)
    k.tanggal_berakhir = date(2027, 2, 13)  # adendum: tahap 3 bulan jatuh 13 Nov 2026
    db.commit()
    assert _jalan(db, kotak).email == 1
    assert "Pengingat 3 bulan" in kotak.email[-1][2]


def test_tahap_berikutnya_dikirim_bulan_depan(db, buat_akun, kotak):
    buat_akun()
    simpan_kontrak(db, tanggal_berakhir=date(2026, 12, 13))
    assert _jalan(db, kotak, date(2026, 10, 20)).email == 1  # tahap 2 bulan
    assert _jalan(db, kotak, date(2026, 10, 21)).email == 0
    assert _jalan(db, kotak, date(2026, 11, 13)).email == 1  # tahap 1 bulan


def test_smtp_gagal_klaim_dihapus_besok_dicoba_lagi(db, buat_akun, kotak):
    a = buat_akun()
    _langganan(db, a)
    simpan_kontrak(db, tanggal_berakhir=date(2026, 12, 13))
    kotak.email_gagal = True
    lap = _jalan(db, kotak)
    assert (lap.email, lap.gagal, lap.push) == (0, 1, 1)  # push tetap terkirim
    assert [t.kanal for t in db.scalars(select(PengingatTerkirim))] == ["push"]
    kotak.email_gagal = False
    assert _jalan(db, kotak, date(2026, 11, 21)).email == 1


def test_push_kedaluwarsa_langganan_dihapus_email_tetap(db, buat_akun, kotak):
    a = buat_akun()
    _langganan(db, a)
    simpan_kontrak(db, tanggal_berakhir=date(2026, 12, 13))
    kotak.hasil_push = "kedaluwarsa"
    lap = _jalan(db, kotak)
    assert (lap.email, lap.push, lap.langganan_dihapus) == (1, 0, 1)
    assert db.scalars(select(LanggananPush)).all() == []
    # Klaim push dihapus, jadi browser baru akun ini tetap menerima pengingat.
    assert [t.kanal for t in db.scalars(select(PengingatTerkirim))] == ["email"]


def test_push_gagal_klaim_dihapus(db, buat_akun, kotak):
    a = buat_akun()
    _langganan(db, a)
    simpan_kontrak(db, tanggal_berakhir=date(2026, 12, 13))
    kotak.hasil_push = "gagal"
    lap = _jalan(db, kotak)
    assert lap.gagal == 1 and [t.kanal for t in db.scalars(select(PengingatTerkirim))] == ["email"]


def test_tanpa_langganan_push_tidak_diklaim(db, buat_akun, kotak):
    buat_akun()
    simpan_kontrak(db, tanggal_berakhir=date(2026, 12, 13))
    _jalan(db, kotak)
    assert [t.kanal for t in db.scalars(select(PengingatTerkirim))] == ["email"]


def test_push_satu_per_kontrak_dengan_tautan_detail(db, buat_akun, kotak):
    a = buat_akun()
    _langganan(db, a)
    k = simpan_kontrak(db, tanggal_berakhir=date(2026, 12, 13))
    _jalan(db, kotak)
    assert kotak.push == [("https://push.contoh/1", "Pengingat 1 bulan", '"Jasa Contoh Pemeliharaan" habis 13 Desember 2026.', f"/kontrak/{k.id}")]


def test_lebih_dari_3_tahap_baru_satu_push_ringkasan(db, buat_akun, kotak):
    a = buat_akun()
    _langganan(db, a)
    for i in range(4):
        simpan_kontrak(db, nomor_pks=f"00{i}/CONTOH/PKS/2026", tanggal_berakhir=date(2026, 12, 13))
    lap = _jalan(db, kotak)
    assert kotak.push == [("https://push.contoh/1", "Pengingat kontrak", "4 kontrak perlu diurus", "/")]
    assert lap.push == 1


def test_buat_kunci_vapid_bisa_dipakai_pywebpush():
    from py_vapid import Vapid02

    from buat_kunci_vapid import buat_kunci

    publik, privat = buat_kunci()
    assert len(publik) == 87 and "=" not in publik  # 65 byte titik EC, base64url tanpa padding
    assert Vapid02.from_string(private_key=privat).private_key is not None


def test_mode_log_tidak_mengklaim_email_supaya_smtp_nanti_tetap_mengirim(db, buat_akun, kotak):
    # EMAIL=log: email tidak dikirim, jadi tidak boleh dicatat terkirim. Setelah SMTP aktif, tahap ini tetap dikirim.
    buat_akun()
    simpan_kontrak(db, tanggal_berakhir=date(2026, 12, 13))
    lap = _jalan(db, kotak, email_aktif=False)
    assert lap.email == 0 and kotak.email == []
    assert db.scalars(select(PengingatTerkirim)).all() == []
    assert _jalan(db, kotak, date(2026, 11, 21)).email == 1


def test_email_pengingat_dikirim_dengan_versi_html(db, buat_akun, kotak):
    buat_akun()
    simpan_kontrak(db, tanggal_berakhir=date(2026, 12, 13))
    _jalan(db, kotak)
    assert kotak.html and kotak.html.startswith("<!DOCTYPE html>")
