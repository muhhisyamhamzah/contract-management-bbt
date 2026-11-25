"""dokumen, kunci_idempotensi

Revision ID: 0002
Revises: 0001
Create Date: 2026-11-25
"""
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.postgresql import JSONB

revision: str = "0002"
down_revision: str | None = "0001"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

SEKARANG = sa.text("now()")


def upgrade() -> None:
    op.create_table(
        "dokumen",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("kontrak_id", sa.Integer(), sa.ForeignKey("kontrak.id", ondelete="CASCADE"), nullable=False),
        sa.Column("nama", sa.String(255), nullable=False),
        sa.Column("jenis", sa.String(20), nullable=False),
        sa.Column("ukuran", sa.BigInteger(), nullable=False),
        sa.Column("tipe_isi", sa.String(150), nullable=False),
        sa.Column("tanggal", sa.Date(), nullable=False),
        sa.Column("kunci_berkas", sa.String(200), nullable=False),
        sa.Column("versi", JSONB(), nullable=True),
        sa.Column("diunggah_oleh", sa.Integer(), sa.ForeignKey("akun.id", ondelete="SET NULL"), nullable=True),
        sa.Column("dibuat_pada", sa.DateTime(timezone=True), nullable=False, server_default=SEKARANG),
        sa.UniqueConstraint("kunci_berkas", name="uq_dokumen_kunci_berkas"),
        sa.CheckConstraint("jenis IN ('PKS utama', 'Adendum', 'BAST', 'Lainnya')", name="ck_dokumen_jenis"),
    )
    op.create_index("ix_dokumen_kontrak_id", "dokumen", ["kontrak_id"])

    op.create_table(
        "kunci_idempotensi",
        sa.Column("akun_id", sa.Integer(), sa.ForeignKey("akun.id", ondelete="CASCADE"), primary_key=True),
        sa.Column("kunci", sa.String(100), primary_key=True),
        sa.Column("hash_permintaan", sa.String(64), nullable=False),
        sa.Column("keadaan", sa.String(10), nullable=False),
        sa.Column("status_jawaban", sa.Integer(), nullable=True),
        sa.Column("jawaban", JSONB(), nullable=True),
        sa.Column("dibuat_pada", sa.DateTime(timezone=True), nullable=False, server_default=SEKARANG),
        sa.CheckConstraint("keadaan IN ('berjalan', 'selesai')", name="ck_kunci_idempotensi_keadaan"),
    )
    op.create_index("ix_kunci_idempotensi_dibuat_pada", "kunci_idempotensi", ["dibuat_pada"])


def downgrade() -> None:
    op.drop_table("kunci_idempotensi")
    op.drop_table("dokumen")
