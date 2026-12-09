"""Jadwal dan isi pengingat di backend: padanan jadwalPengingat dan susunNotifikasi (src/lib), tanpa database."""
from datetime import date

import pytest

from app.format import format_tanggal
from app.models import Kontrak
from app.pengingat import TAHAP, geser_bulan, susun_email, susun_email_html, susun_notifikasi


def _k(id=7, akhir=date(2026, 12, 13), selesai=False, nama="Jasa Contoh Kebersihan"):
    return Kontrak(id=id, nama=nama, tanggal_berakhir=akhir, ditandai_selesai=selesai)


@pytest.mark.parametrize("akhir,harap", [
    (date(2026, 12, 13), [date(2026, 9, 13), date(2026, 10, 13), date(2026, 11, 13)]),
    (date(2027, 5, 31), [date(2027, 2, 28), date(2027, 3, 31), date(2027, 4, 30)]),
    (date(2028, 5, 31), [date(2028, 2, 29), date(2028, 3, 31), date(2028, 4, 30)]),
    (date(2027, 1, 31), [date(2026, 10, 31), date(2026, 11, 30), date(2026, 12, 31)]),
])
def test_tanggal_tahap_bulan_kalender(akhir, harap):
    assert [geser_bulan(akhir, -b) for b in TAHAP] == harap


def test_format_tanggal_panjang():
    assert format_tanggal(date(2026, 12, 13)) == "13 Desember 2026"


def test_satu_notifikasi_per_kontrak_tahap_terbaru():
    (n,) = susun_notifikasi([_k()], date(2026, 11, 20))
    assert (n.id, n.judul, n.jenis, n.tahap) == ("7-tahap-1-2026-12-13", "Pengingat 1 bulan", "pengingat", 1)
    assert n.isi == '"Jasa Contoh Kebersihan" habis 13 Desember 2026.'
    assert (n.tanggal, n.kontrak_id, n.tanggal_berakhir) == (date(2026, 11, 13), 7, date(2026, 12, 13))


def test_tahap_hari_ini_sudah_terkirim_dan_sebelumnya_belum():
    assert susun_notifikasi([_k()], date(2026, 9, 12)) == []
    (n,) = susun_notifikasi([_k()], date(2026, 9, 13))
    assert n.id == "7-tahap-3-2026-12-13"


def test_kontrak_lewat_jadi_notifikasi_lewat():
    (n,) = susun_notifikasi([_k(akhir=date(2026, 11, 1))], date(2026, 11, 20))
    assert (n.id, n.judul, n.jenis, n.tahap) == ("7-lewat-2026-11-01", "Kontrak sudah lewat", "lewat", None)
    assert n.isi == '"Jasa Contoh Kebersihan" belum diperpanjang atau ditandai selesai.'


def test_kontrak_selesai_dan_lewat_lebih_120_hari_dibuang():
    assert susun_notifikasi([_k(selesai=True)], date(2026, 11, 20)) == []
    assert susun_notifikasi([_k(akhir=date(2026, 1, 1))], date(2026, 11, 20)) == []
    # Tepat 120 hari masih tampil.
    assert len(susun_notifikasi([_k(akhir=date(2026, 7, 23))], date(2026, 11, 20))) == 1


def test_urut_terbaru_dulu():
    hasil = susun_notifikasi([_k(id=1, akhir=date(2026, 11, 1)), _k(id=2), _k(id=3, akhir=date(2027, 2, 5))], date(2026, 11, 20))
    assert [n.id for n in hasil] == ["2-tahap-1-2026-12-13", "3-tahap-3-2027-02-05", "1-lewat-2026-11-01"]


def test_isi_email_sama_dengan_contoh_di_website():
    daftar = susun_notifikasi([_k()], date(2026, 11, 20))
    subjek, isi = susun_email("Wahyu Contoh", daftar)
    assert subjek == "Pengingat kontrak: 1 kontrak perlu diurus"
    baris = isi.splitlines()
    assert baris[0] == "Halo Wahyu Contoh,"
    assert "Kontrak berikut perlu diperpanjang, diadendum, atau ditandai selesai:" in baris
    assert '- Pengingat 1 bulan (13 November 2026): "Jasa Contoh Kebersihan" habis 13 Desember 2026.' in baris
    assert "Buka Contract Management BBT dan masuk dengan email kantor untuk melihat rinciannya." in baris
    assert baris[-1].startswith("http")


# --- Email HTML (Hisyam 9 Des 2026: "buatkan lebih rapi") ---


def test_email_html_berisi_sapaan_tiap_kontrak_dan_tautan_detail():
    daftar = susun_notifikasi([_k(id=7), _k(id=9, akhir=date(2026, 11, 1), nama="Sewa Gedung")], date(2026, 11, 20))
    html = susun_email_html("Wahyu Contoh", daftar, "https://kontrak.contoh.id")
    assert html.startswith("<!DOCTYPE html>")
    assert "Halo Wahyu Contoh," in html
    assert "Pengingat 1 bulan" in html and "Kontrak sudah lewat" in html
    assert "Jasa Contoh Kebersihan" in html and "13 Desember 2026" in html
    assert 'href="https://kontrak.contoh.id/kontrak/7"' in html
    assert 'href="https://kontrak.contoh.id/kontrak/9"' in html
    assert 'href="https://kontrak.contoh.id/"' in html  # tombol buka website
    assert "Email ini dikirim otomatis" in html and "Mohon tidak membalas" in html


def test_email_html_nama_kontrak_di_escape():
    daftar = susun_notifikasi([_k(nama='<script>alert(1)</script> & "Gedung"')], date(2026, 11, 20))
    html = susun_email_html("Budi <b>", daftar, "https://kontrak.contoh.id")
    assert "<script>" not in html and "<b>" not in html
    assert "&lt;script&gt;" in html and "Budi &lt;b&gt;" in html


def test_email_html_tanpa_alamat_website_tidak_ada_tautan():
    html = susun_email_html("Wahyu", susun_notifikasi([_k()], date(2026, 11, 20)), None)
    assert "href=" not in html
    assert "Jasa Contoh Kebersihan" in html


def test_email_html_logo_ditempel_bukan_diambil_dari_internet():
    # Gmail gagal memuat logo dari kontrak.banktanah.id (9 Des 2026): logo dilampirkan di email (cid).
    html = susun_email_html("Wahyu", susun_notifikasi([_k()], date(2026, 11, 20)), "https://kontrak.contoh.id")
    assert 'src="cid:logo-bbt"' in html
    assert "logo-bbt.png" not in html
