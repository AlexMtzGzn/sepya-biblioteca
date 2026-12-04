"""Preserve loan state at inventory closure."""
from alembic import op
import sqlalchemy as sa
revision = 'c42a2c09e622'
down_revision = 'b42a1c09e621'
branch_labels = None
depends_on = None

def upgrade():
    op.add_column('inventarios', sa.Column('fecha_verificacion_prestamos', sa.DateTime(), nullable=True))
    op.add_column('inventarios_ejemplares', sa.Column('prestado_al_cierre', sa.Boolean(), nullable=True))

def downgrade():
    op.drop_column('inventarios_ejemplares', 'prestado_al_cierre')
    op.drop_column('inventarios', 'fecha_verificacion_prestamos')
