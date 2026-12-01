"""Tabel fase 6: notifikasi_dibaca, langganan_push, pengingat_terkirim."""
from datetime import date

import pytest
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from tests.test_tabel import simpan_kontrak


def _klaim(db, kontrak_id, akun_id, **ubah):
    from app.models import PengingatTerkirim

    isi = dict(kontrak_id=kontrak_id, tahap=1, tanggal_berakhir=date(2026, 12, 31), kanal="email", akun_id=akun_id)
    isi.update(ubah)
    db.add(PengingatTerkirim(**isi))
    db.commit()


def test_pengingat_terkirim_unik_per_tahap_tanggal_kanal_akun(db, buat_akun):
    a, k = buat_akun(), simpan_kontrak(db)
    _klaim(db, k.id, a.id)
    _klaim(db, k.id, a.id, kanal="push")
    _klaim(db, k.id, a.id, tanggal_berakhir=date(2027, 6, 30))
    with pytest.raises(IntegrityError):
        _klaim(db, k.id, a.id)


def test_pengingat_tahap_dan_kanal_dibatasi(db, buat_akun):
    a, k = buat_akun(), simpan_kontrak(db)
    with pytest.raises(IntegrityError):
        _klaim(db, k.id, a.id, tahap=4)
    db.rollback()
    with pytest.raises(IntegrityError):
        _klaim(db, k.id, a.id, kanal="sms")


def test_langganan_push_endpoint_unik(db, buat_akun):
    from app.models import LanggananPush

    a = buat_akun()
    db.add(LanggananPush(akun_id=a.id, endpoint="https://push.contoh/1", p256dh="p", auth="a"))
    db.commit()
    db.add(LanggananPush(akun_id=a.id, endpoint="https://push.contoh/1", p256dh="p", auth="a"))
    with pytest.raises(IntegrityError):
        db.commit()


def test_hapus_akun_dan_kontrak_menghapus_baris_terkait(db, buat_akun):
    from app.models import Akun, LanggananPush, NotifikasiDibaca, PengingatTerkirim

    a, k = buat_akun(), simpan_kontrak(db)
    db.add_all([
        NotifikasiDibaca(akun_id=a.id, kunci="1-tahap-1-2026-12-31"),
        LanggananPush(akun_id=a.id, endpoint="https://push.contoh/1", p256dh="p", auth="a"),
    ])
    db.commit()
    _klaim(db, k.id, a.id)
    db.delete(k)
    db.commit()
    assert db.scalars(select(PengingatTerkirim)).all() == []
    db.delete(db.get(Akun, a.id))
    db.commit()
    assert db.scalars(select(NotifikasiDibaca)).all() == [] and db.scalars(select(LanggananPush)).all() == []
