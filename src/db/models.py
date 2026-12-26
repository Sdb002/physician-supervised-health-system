"""ORM models: User, Patient, Visit, Assessment, Approval, AuditLog.

AuditLog rows are append-only: mapper-level guards below reject any UPDATE or
DELETE issued through the ORM, so the audit trail cannot be rewritten by
application code.
"""

from datetime import date, datetime, timezone

from sqlalchemy import JSON, Date, DateTime, ForeignKey, String, UniqueConstraint, event
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class Base(DeclarativeBase):
    pass


class User(Base):
    """Login account. Doctors register as ``pending`` and can only sign in
    after an admin approves them; patient accounts link to a Patient row.

    A patient signs in with an email address or a mobile number (either
    may be missing, not both: src/api/routes/auth.py); staff always have an
    email, which the audit log names them by."""

    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True)
    email: Mapped[str | None] = mapped_column(String(255), unique=True, index=True, nullable=True)
    # +8801712345678 (src/core/phone.py)
    phone: Mapped[str | None] = mapped_column(String(20), unique=True, index=True, nullable=True)
    password_hash: Mapped[str] = mapped_column(String(255))
    # set when a doctor or admin gives the account a temporary password: the
    # account can do nothing but choose a new one until it does
    must_change_password: Mapped[bool] = mapped_column(default=False)
    # sessions signed before this are no longer accepted (src/api/deps.py)
    password_changed_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    name: Mapped[str] = mapped_column(String(200))
    role: Mapped[str] = mapped_column(String(20))  # admin | doctor | patient
    status: Mapped[str] = mapped_column(String(20), default="active")  # active | pending | rejected
    specialty: Mapped[str] = mapped_column(String(200), default="")
    license_no: Mapped[str] = mapped_column(String(100), default="")
    patient_id: Mapped[int | None] = mapped_column(ForeignKey("patients.id"), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)

    patient: Mapped["Patient | None"] = relationship(foreign_keys=[patient_id])


class Patient(Base):
    __tablename__ = "patients"

    id: Mapped[int] = mapped_column(primary_key=True)
    # the doctor whose patient this is; only that doctor (and an admin) can
    # open the record, see src/api/access.py. None = not yet with a doctor:
    # a patient who registered themselves, until a doctor takes them on.
    # use_alter: users.patient_id points back here, so the two tables cannot
    # both be created with the other's key already in place.
    doctor_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.id", use_alter=True, name="fk_patients_doctor_id"), nullable=True, index=True)
    name: Mapped[str] = mapped_column(String(200))
    sex: Mapped[str] = mapped_column(String(10))  # "male" | "female"
    birth_year: Mapped[int]
    height_cm: Mapped[float]
    pregnant: Mapped[bool] = mapped_column(default=False)
    # 1-3 while pregnant; None when not pregnant or not recorded
    pregnancy_trimester: Mapped[int | None] = mapped_column(nullable=True)
    # physician-recorded condition keys, e.g. ["hypertension", "knee_osteoarthritis"]
    conditions: Mapped[list] = mapped_column(JSON, default=list)
    # keys of data/reference/dietary_restrictions.yaml, e.g. ["no_beef"]
    dietary_restrictions: Mapped[list] = mapped_column(JSON, default=list, server_default="[]")
    # the foods and dishes this patient does not eat, beyond the restrictions:
    # [{"id": "F301", "kind": "food", "name_en": ..., "name_bn": ...}], see
    # src/diet/excluded_foods.py for why each keeps its name
    excluded_foods: Mapped[list] = mapped_column(JSON, default=list, server_default="[]")
    fitness_level: Mapped[str] = mapped_column(String(20), default="beginner")
    # sedentary | light | moderate | active; None = not recorded, and the
    # energy target says the level was assumed
    activity_level: Mapped[str | None] = mapped_column(String(20), nullable=True)
    # the ACSM 2015 pre-exercise screening (src/lifestyle/screening.py):
    # {"exercises_regularly": bool | None, "cardiovascular_disease": bool | None,
    #  "symptoms": [keys of data/reference/exercise_screening.yaml]}; None = not asked
    exercise_screening: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    # fasting in Ramadan (src/clinical/ramadan.py): {"fasting": bool, and the
    # IDF-DAR 2021 answers, keyed as data/reference/ramadan_risk.yaml}; None = not asked
    ramadan: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    # body regions with a current injury or pain, keys of
    # data/reference/contraindications.yaml `injuries` (engine 0.16.0): the
    # exercise gate leaves out what the dataset rates "avoid" there
    injuries: Mapped[list] = mapped_column(JSON, default=list, server_default="[]")
    notes: Mapped[str] = mapped_column(String(2000), default="")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)

    visits: Mapped[list["Visit"]] = relationship(back_populates="patient", order_by="Visit.id")


class Visit(Base):
    __tablename__ = "visits"

    id: Mapped[int] = mapped_column(primary_key=True)
    patient_id: Mapped[int] = mapped_column(ForeignKey("patients.id"))
    weight_kg: Mapped[float]
    # physician-confirmed values, e.g. {"fasting_glucose": 110, "systolic_bp": 135, ...}
    biomarkers: Mapped[dict] = mapped_column(JSON, default=dict)
    # what the lab-slip reader removed on 2026-12-26 had read for older visits,
    # kept for the audit trail; nothing writes or reads it now
    ocr_raw: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    # set when this visit rebuilt an approved plan on a newer engine: the visit
    # whose weight and laboratory values it carries (POST .../visits/{id}/reissue)
    reissue_of_visit_id: Mapped[int | None] = mapped_column(ForeignKey("visits.id"), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)

    patient: Mapped[Patient] = relationship(back_populates="visits")
    assessment: Mapped["Assessment | None"] = relationship(back_populates="visit", uselist=False)
    doctor_notes: Mapped[list["DoctorNote"]] = relationship(back_populates="visit", order_by="DoctorNote.id")


class Assessment(Base):
    __tablename__ = "assessments"

    id: Mapped[int] = mapped_column(primary_key=True)
    visit_id: Mapped[int] = mapped_column(ForeignKey("visits.id"), unique=True)
    status: Mapped[str] = mapped_column(String(20), default="pending")  # pending | approved | rejected
    # full deterministic engine output: bmi, risk_flags, conditions, targets, plans
    result: Mapped[dict] = mapped_column(JSON, default=dict)
    engine_version: Mapped[str] = mapped_column(String(20), default="0.1.0")
    # the patient's report as last worded for the reviewing physician to read
    # (src/api/report_wording.py); None until asked for, and again once decided
    report_draft: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)

    visit: Mapped[Visit] = relationship(back_populates="assessment")
    approval: Mapped["Approval | None"] = relationship(back_populates="assessment", uselist=False)


class Approval(Base):
    __tablename__ = "approvals"

    id: Mapped[int] = mapped_column(primary_key=True)
    assessment_id: Mapped[int] = mapped_column(ForeignKey("assessments.id"), unique=True)
    physician_name: Mapped[str] = mapped_column(String(200))
    decision: Mapped[str] = mapped_column(String(20))  # approved | rejected
    # if the physician edited the engine output, the edited version they approved
    edited_result: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    # the report's wording the physician was shown and approved, per language:
    # {"en": {"text": ..., "source": "llm" | "template"}, "bn": {...}}. The
    # report route serves this text and nothing else. None on a rejection, and
    # on an approval made before the wording was kept (standard wording then).
    report_text: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    comment: Mapped[str] = mapped_column(String(2000), default="")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)

    assessment: Mapped[Assessment] = relationship(back_populates="approval")


class DoctorNote(Base):
    """A physician's free-text note/recommendation on a visit, shown in the
    patient's report. Distinct from Approval.comment (a single remark tied to
    the approve/reject decision): notes may be added or edited at any time,
    including after approval."""

    __tablename__ = "doctor_notes"

    id: Mapped[int] = mapped_column(primary_key=True)
    visit_id: Mapped[int] = mapped_column(ForeignKey("visits.id"))
    physician_name: Mapped[str] = mapped_column(String(200))
    note: Mapped[str] = mapped_column(String(4000))
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)
    # set only once the note has been edited after creation
    updated_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)

    visit: Mapped[Visit] = relationship(back_populates="doctor_notes")


class DailyTaskLog(Base):
    """One patient's day in the daily task list: which of that day's tasks
    (its meals, its exercise groups) they ticked off. Kept as the day was -
    the task count with it - so a later plan change never rewrites a past
    day or the streak built on it. A patient's own record, not a clinical
    decision: nothing in the engine reads it."""

    __tablename__ = "daily_task_logs"
    __table_args__ = (UniqueConstraint("patient_id", "day"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    patient_id: Mapped[int] = mapped_column(ForeignKey("patients.id"), index=True)
    day: Mapped[date] = mapped_column(Date)  # the clinic's calendar day
    # the visit whose approved plan the day's tasks came from
    visit_id: Mapped[int] = mapped_column(ForeignKey("visits.id"))
    done: Mapped[list] = mapped_column(JSON, default=list)  # task keys, e.g. "meal:lunch"
    total: Mapped[int] = mapped_column(default=0)
    complete: Mapped[bool] = mapped_column(default=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)


class PatientQuestion(Base):
    """A question a patient sent their doctor from the plan assistant, when
    the approved plan could not answer it, and the doctor's reply. It goes to
    whoever is the patient's doctor (patients.doctor_id) when it is read, not
    when it was asked. The patient reads the reply as the doctor wrote it."""

    __tablename__ = "patient_questions"

    id: Mapped[int] = mapped_column(primary_key=True)
    patient_id: Mapped[int] = mapped_column(ForeignKey("patients.id"), index=True)
    question: Mapped[str] = mapped_column(String(1000))
    # what the assistant had answered (the reply's kind) and the plan it read
    # from, for the doctor: {"kind": "medicine", "visit_id": 12}
    context: Mapped[dict] = mapped_column(JSON, default=dict)
    asked_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)
    answer: Mapped[str | None] = mapped_column(String(2000), nullable=True)
    answered_by: Mapped[str | None] = mapped_column(String(200), nullable=True)
    answered_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    # when the patient opened the reply; None while unread or unanswered
    seen_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)

    patient: Mapped[Patient] = relationship()


class AuditLog(Base):
    __tablename__ = "audit_log"

    id: Mapped[int] = mapped_column(primary_key=True)
    actor: Mapped[str] = mapped_column(String(200))
    action: Mapped[str] = mapped_column(String(100))
    entity: Mapped[str] = mapped_column(String(50))
    entity_id: Mapped[int | None] = mapped_column(nullable=True)
    detail: Mapped[dict] = mapped_column(JSON, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)


@event.listens_for(AuditLog, "before_update")
def _audit_no_update(mapper, connection, target):
    raise RuntimeError("AuditLog is append-only: updates are forbidden")


@event.listens_for(AuditLog, "before_delete")
def _audit_no_delete(mapper, connection, target):
    raise RuntimeError("AuditLog is append-only: deletes are forbidden")
