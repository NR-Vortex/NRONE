"""Baseline for the current application schema.

This is deliberately migration-only. Application startup never calls
``create_all``. Existing databases must be verified and stamped at this
revision; fresh databases may create the current metadata here before later
versioned changes run.
"""
from alembic import op

revision = "0000_schema_baseline"
down_revision = None
branch_labels = None
depends_on = None


def upgrade():
    from backend.database import Base
    import backend.models  # noqa: F401
    Base.metadata.create_all(bind=op.get_bind())


def downgrade():
    # Baseline is intentionally non-destructive. Business tables are never
    # dropped by a Release 1 downgrade.
    pass
