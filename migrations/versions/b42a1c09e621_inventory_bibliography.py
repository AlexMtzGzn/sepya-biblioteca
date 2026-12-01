from alembic import op
import sqlalchemy as sa
revision = 'b42a1c09e621'
down_revision = '44c26ced9378'
branch_labels = None
depends_on = None

def upgrade():
    op.add_column('inventarios_ejemplares', sa.Column('titulo', sa.String(), nullable=True))
    op.add_column('inventarios_ejemplares', sa.Column('subtitulo', sa.String(), nullable=True))
    op.add_column('inventarios_ejemplares', sa.Column('autor', sa.String(), nullable=True))
    op.add_column('inventarios_ejemplares', sa.Column('isbn', sa.String(), nullable=True))

def downgrade():
    op.drop_column('inventarios_ejemplares', 'isbn')
    op.drop_column('inventarios_ejemplares', 'autor')
    op.drop_column('inventarios_ejemplares', 'subtitulo')
    op.drop_column('inventarios_ejemplares', 'titulo')
