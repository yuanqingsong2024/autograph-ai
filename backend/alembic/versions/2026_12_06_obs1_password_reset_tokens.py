"""OBS-1：密码重置一次性令牌表 password_reset_tokens

安全设计（与 ORM 模型 PasswordResetToken 一致）：
- 只存 token 哈希（token_hash = sha256(明文)，unique），明文 token 仅出现在邮件链接
- 一次性：used_at 非空即已消费
- 有效期：expires_at，过期拒绝

Revision ID: obs1_password_reset_v1
Revises: geo_ai_visibility_p0_v1
"""

from alembic import op
import sqlalchemy as sa

revision = "obs1_password_reset_v1"
down_revision = "geo_ai_visibility_p0_v1"
branch_labels = None
depends_on = None

TABLE = "password_reset_tokens"


def upgrade() -> None:
    conn = op.get_bind()
    inspector = sa.inspect(conn)
    if TABLE in inspector.get_table_names():
        return
    op.create_table(
        TABLE,
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("token_hash", sa.String(64), nullable=False),
        sa.Column("expires_at", sa.DateTime(), nullable=False),
        sa.Column("used_at", sa.DateTime(), nullable=True),
        sa.Column("created_at", sa.DateTime(), server_default=sa.func.now()),
        sa.UniqueConstraint("token_hash", name="uq_password_reset_token_hash"),
    )
    op.create_index(
        "ix_password_reset_tokens_user_id", TABLE, ["user_id"]
    )


def downgrade() -> None:
    conn = op.get_bind()
    inspector = sa.inspect(conn)
    if TABLE not in inspector.get_table_names():
        return
    op.drop_index("ix_password_reset_tokens_user_id", table_name=TABLE)
    op.drop_table(TABLE)
