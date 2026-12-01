"""notifikasi_dibaca, langganan_push, pengingat_terkirim

Revision ID: 0003
Revises: 0002
Create Date: 2026-12-01
"""
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0003"
down_revision: str | None = "0002"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

SEKARANG = sa.text("now()")


def upgrade() -> None:
    op.create_table(
        "notifikasi_dibaca",
        sa.Column("akun_id", sa.Integer(), sa.ForeignKey("akun.id", ondelete="CASCADE"), primary_key=True),
        sa.Column("kunci", sa.String(100), primary_key=True),
        sa.Column("waktu", sa.DateTime(timezone=True), nullable=False, server_default=SEKARANG),
    )

    op.create_table(
        "langganan_push",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("akun_id", sa.Integer(), sa.ForeignKey("akun.id", ondelete="CASCADE"), nullable=False),
        sa.Column("endpoint", sa.Text(), nullable=False),
        sa.Column("p256dh", sa.String(200), nullable=False),
        sa.Column("auth", sa.String(100), nullable=False),
        sa.Column("dibuat_pada", sa.DateTime(timezone=True), nullable=False, server_default=SEKARANG),
        sa.UniqueConstraint("endpoint", name="uq_langganan_push_endpoint"),
    )
    op.create_index("ix_langganan_push_akun_id", "langganan_push", ["akun_id"])

    op.create_table(
        "pengingat_terkirim",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("kontrak_id", sa.Integer(), sa.ForeignKey("kontrak.id", ondelete="CASCADE"), nullable=False),
        sa.Column("tahap", sa.SmallInteger(), nullable=False),
        sa.Column("tanggal_berakhir", sa.Date(), nullable=False),
        sa.Column("kanal", sa.String(10), nullable=False),
        sa.Column("akun_id", sa.Integer(), sa.ForeignKey("akun.id", ondelete="CASCADE"), nullable=False),
        sa.Column("waktu", sa.DateTime(timezone=True), nullable=False, server_default=SEKARANG),
        sa.UniqueConstraint(
            "kontrak_id", "tahap", "tanggal_berakhir", "kanal", "akun_id", name="uq_pengingat_terkirim"
        ),
        sa.CheckConstraint("tahap IN (1, 2, 3)", name="ck_pengingat_terkirim_tahap"),
        sa.CheckConstraint("kanal IN ('email', 'push')", name="ck_pengingat_terkirim_kanal"),
    )


def downgrade() -> None:
    op.drop_table("pengingat_terkirim")
    op.drop_table("langganan_push")
    op.drop_table("notifikasi_dibaca")
