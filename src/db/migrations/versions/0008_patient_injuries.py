"""Patient: the body regions with a current injury.

Revision ID: 0008
Revises: 0007

Engine 0.16.0 reads one more part of the patient record: `patients.injuries`,
a JSON list of the body regions (data/reference/contraindications.yaml
`injuries`) where the patient has an injury or pain now. The exercise gate
leaves out what the exercise dataset rates "avoid" with an injury there.

Existing rows get an empty list: no injury recorded.
"""

import sqlalchemy as sa
from alembic import op

revision = "0008"
down_revision = "0007"
branch_labels = None
depends_on = None


def upgrade() -> None:
    with op.batch_alter_table("patients") as batch:
        batch.add_column(sa.Column("injuries", sa.JSON, nullable=False, server_default="[]"))


def downgrade() -> None:
    with op.batch_alter_table("patients") as batch:
        batch.drop_column("injuries")
