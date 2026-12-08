"""indeks unik nomor PKS tanpa spasi dan huruf besar/kecil

Nomor "003/BBT/PKS/2026" dan "003/bbt/pks/2026" dianggap sama (kunci_nomor di app/routers/kontrak.py).
Indeks ini menjaga aturan itu walau dua orang menyimpan bersamaan.

Kalau database sudah berisi nomor yang hanya beda spasi atau huruf besar/kecil, migrasi berhenti dan
menyebut kontraknya. Perbaiki nomornya lewat form ubah (atau hapus kontrak uji), lalu jalankan lagi.

Revision ID: 0004
Revises: 0003
Create Date: 2026-12-08
"""
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0004"
down_revision: str | None = "0003"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

# Sama dengan KUNCI_NOMOR_PKS_SQL di app/models.py. Ditulis ulang supaya migrasi tidak berubah kalau model berubah.
KUNCI = r"lower(regexp_replace(nomor_pks, '\s+', '', 'g'))"


def upgrade() -> None:
    ganda = op.get_bind().execute(
        sa.text(
            f"SELECT string_agg(id || ' (' || nomor_pks || ')', ', ' ORDER BY id) FROM kontrak "
            f"GROUP BY {KUNCI} HAVING count(*) > 1"
        )
    ).scalars().all()
    if ganda:
        raise RuntimeError(
            "Ada nomor PKS yang sama (hanya beda spasi atau huruf besar/kecil). Perbaiki dulu kontrak dengan id: "
            + "; ".join(ganda)
        )
    op.create_index("uq_kontrak_nomor_pks_kunci", "kontrak", [sa.text(KUNCI)], unique=True)


def downgrade() -> None:
    op.drop_index("uq_kontrak_nomor_pks_kunci", table_name="kontrak")
