"""Patient questions: what a patient asks their doctor from the plan assistant.

Revision ID: 0010
Revises: 0009

The plan assistant answers only from the approved plan. A question it cannot
answer (a symptom, a medicine, a food the plan does not mention) can be sent
to the patient's doctor: one row per question, with the doctor's reply once
given and when the patient read it.
"""

import sqlalchemy as sa
from alembic import op

revision = "0010"
down_revision = "0009"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "patient_questions",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("patient_id", sa.Integer, sa.ForeignKey("patients.id"), nullable=False),
        sa.Column("question", sa.String(1000), nullable=False),
        sa.Column("context", sa.JSON, nullable=False),
        sa.Column("asked_at", sa.DateTime, nullable=False),
        sa.Column("answer", sa.String(2000), nullable=True),
        sa.Column("answered_by", sa.String(200), nullable=True),
        sa.Column("answered_at", sa.DateTime, nullable=True),
        sa.Column("seen_at", sa.DateTime, nullable=True),
    )
    op.create_index("ix_patient_questions_patient_id", "patient_questions", ["patient_id"])


def downgrade() -> None:
    op.drop_index("ix_patient_questions_patient_id", table_name="patient_questions")
    op.drop_table("patient_questions")
