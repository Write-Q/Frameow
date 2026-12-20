"""Add optional display guidance to standalone knowledge libraries."""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = '0019_library_guides'
down_revision = '0018_data_libraries'
branch_labels = depends_on = None


def upgrade():
    op.add_column('fp_data_libraries', sa.Column('guide', postgresql.JSONB(), nullable=True))


def downgrade():
    op.drop_column('fp_data_libraries', 'guide')
