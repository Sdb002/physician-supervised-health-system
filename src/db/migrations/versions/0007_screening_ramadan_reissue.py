"""Pre-exercise screening, Ramadan answers, and re-issued visits.

Revision ID: 0007
Revises: 0006

Engine 0.15.0 reads two new parts of the patient record and lets a physician
rebuild an approved plan on the current engine:

- `patients.exercise_screening`: the ACSM 2015 pre-exercise screening
  (regular exercise, known heart disease, symptoms), JSON; NULL until asked;
- `patients.ramadan`: whether the patient will fast in Ramadan and the
  IDF-DAR 2021 risk answers, JSON; NULL until asked;
- `visits.reissue_of_visit_id`: a visit made by rebuilding an approved plan
  on a newer engine points to the visit it was rebuilt from; it holds that
  visit's weight and laboratory values.

Existing rows keep NULL: no screening or Ramadan answers recorded, and no
visit is a re-issue.
"""

import sqlalchemy as sa
from alembic import op

revision = "0007"
down_revision = "0006"
branch_labels = None
depends_on = None


def upgrade() -> None:
    with op.batch_alter_table("patients") as batch:
        batch.add_column(sa.Column("exercise_screening", sa.JSON, nullable=True))
        batch.add_column(sa.Column("ramadan", sa.JSON, nullable=True))
    with op.batch_alter_table("visits") as batch:
        batch.add_column(sa.Column("reissue_of_visit_id", sa.Integer, nullable=True))
        batch.create_foreign_key("fk_visits_reissue_of_visit_id", "visits",
                                 ["reissue_of_visit_id"], ["id"])


def downgrade() -> None:
    with op.batch_alter_table("visits") as batch:
        batch.drop_constraint("fk_visits_reissue_of_visit_id", type_="foreignkey")
        batch.drop_column("reissue_of_visit_id")
    with op.batch_alter_table("patients") as batch:
        batch.drop_column("ramadan")
        batch.drop_column("exercise_screening")
