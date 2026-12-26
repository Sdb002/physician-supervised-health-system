"""Users: sign in with a phone number; temporary passwords.

Revision ID: 0009
Revises: 0008

- `users.phone`: a patient may sign in with a mobile number instead of an
  email address (src/core/phone.py keeps it as +8801712345678), so
  `users.email` may now be empty for a patient. Staff keep an email.
- `users.must_change_password`: a doctor or admin who resets a password
  gives the account a temporary one; until the owner chooses a new one the
  account can do nothing else.
- `users.password_changed_at`: sessions signed before it are refused, so a
  reset also signs out a lost phone.

Existing rows keep their email, get no phone and need no new password.
"""

import sqlalchemy as sa
from alembic import op

revision = "0009"
down_revision = "0008"
branch_labels = None
depends_on = None


def upgrade() -> None:
    with op.batch_alter_table("users") as batch:
        batch.alter_column("email", existing_type=sa.String(255), nullable=True)
        batch.add_column(sa.Column("phone", sa.String(20), nullable=True))
        batch.add_column(sa.Column("must_change_password", sa.Boolean, nullable=False,
                                   server_default=sa.false()))
        batch.add_column(sa.Column("password_changed_at", sa.DateTime, nullable=True))
        batch.create_index("ix_users_phone", ["phone"], unique=True)


def downgrade() -> None:
    with op.batch_alter_table("users") as batch:
        batch.drop_index("ix_users_phone")
        batch.drop_column("password_changed_at")
        batch.drop_column("must_change_password")
        batch.drop_column("phone")
        batch.alter_column("email", existing_type=sa.String(255), nullable=False)
