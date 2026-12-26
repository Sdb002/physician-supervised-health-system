"""A doctor's inbox: the questions their patients sent from the plan assistant.

A question reaches whoever is the patient's doctor (an admin sees them all,
as for every record: src/api/access.py). The doctor replies once, in their
own words; the reply is shown to the patient as written and recorded in the
audit log. Nothing here writes or rewrites text for the doctor.
"""

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from src.api.access import can_reach, own_patients
from src.api.deps import get_db, require_staff
from src.api.schemas import AnswerIn, QuestionOut, StaffQuestionOut
from src.core import audit
from src.db.models import Patient, PatientQuestion, User, utcnow

router = APIRouter(prefix="/questions", tags=["questions"])


def _out(question: PatientQuestion) -> dict:
    return {**QuestionOut.model_validate(question).model_dump(),
            "patient_id": question.patient_id, "patient_name": question.patient.name}


def _theirs(staff: User):
    return own_patients(
        select(PatientQuestion).join(Patient, Patient.id == PatientQuestion.patient_id), staff)


@router.get("", response_model=list[StaffQuestionOut])
def inbox(
    status: str = Query("open", pattern="^(open|answered|all)$"),
    patient_id: int | None = None,
    staff: User = Depends(require_staff),
    db: Session = Depends(get_db),
):
    """Waiting questions oldest first; answered ones newest first."""
    query = _theirs(staff)
    if patient_id is not None:
        query = query.where(PatientQuestion.patient_id == patient_id)
    if status == "open":
        query = query.where(PatientQuestion.answer.is_(None)).order_by(PatientQuestion.id)
    elif status == "answered":
        query = query.where(PatientQuestion.answer.is_not(None)).order_by(
            PatientQuestion.answered_at.desc(), PatientQuestion.id.desc())
    else:
        query = query.order_by(PatientQuestion.id.desc())
    return [_out(q) for q in db.scalars(query.limit(200))]


@router.get("/count")
def waiting(staff: User = Depends(require_staff), db: Session = Depends(get_db)) -> dict:
    """How many questions wait for a reply, for the menu."""
    query = own_patients(
        select(func.count()).select_from(PatientQuestion)
        .join(Patient, Patient.id == PatientQuestion.patient_id)
        .where(PatientQuestion.answer.is_(None)), staff)
    return {"open": db.scalar(query) or 0}


@router.post("/{question_id}/answer", response_model=StaffQuestionOut)
def answer(question_id: int, payload: AnswerIn, staff: User = Depends(require_staff),
           db: Session = Depends(get_db)):
    question = db.get(PatientQuestion, question_id)
    if question is None or not can_reach(staff, question.patient):
        raise HTTPException(404, "question not found")
    if question.answer is not None:
        raise HTTPException(409, "this question has already been answered")
    question.answer = payload.answer
    question.answered_by = staff.name
    question.answered_at = utcnow()
    audit.record(db, actor=staff.email, action="question.answered", entity="patient_question",
                 entity_id=question.id, detail={"patient_id": question.patient_id})
    db.commit()
    db.refresh(question)
    return _out(question)
