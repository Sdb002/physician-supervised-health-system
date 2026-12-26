"""The patient's plan assistant, and their questions to their doctor.

POST /me/chat answers a question from the patient's approved plan
(src/api/plan_chat.py, src/chat): nothing before a physician approves a plan,
nothing beyond it. What it cannot answer the patient may send to their doctor
(POST /me/questions); the doctor replies from their inbox
(src/api/routes/questions.py), and the reply shows here (GET /me/questions)
in the doctor's own words.
"""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from src.api import daily_tasks, plan_chat
from src.api.accounts import sign_in_name
from src.api.deps import get_db, require_patient
from src.api.schemas import ChatIn, ChatReplyOut, QuestionIn, QuestionOut
from src.chat.answer import compose
from src.core import audit
from src.db.models import Patient, PatientQuestion, User, utcnow

router = APIRouter(prefix="/me", tags=["assistant"])

# unanswered questions one patient may have waiting at a time
MAX_OPEN_QUESTIONS = 20


def _patient(user: User) -> Patient:
    if user.patient_id is None:
        raise HTTPException(404, "no patient profile is linked to this account")
    return user.patient


@router.post("/chat", response_model=ChatReplyOut)
def ask(payload: ChatIn, user: User = Depends(require_patient), db: Session = Depends(get_db)):
    patient = _patient(user)
    plan = plan_chat.approved_plan(db, patient.id)
    intent = plan_chat.understand_question(payload.message, user.id)
    reply = compose(intent, plan, daily_tasks.clinic_today())
    return {**reply, "doctor_available": patient.doctor_id is not None}


@router.get("/questions", response_model=list[QuestionOut])
def my_questions(user: User = Depends(require_patient), db: Session = Depends(get_db)):
    patient = _patient(user)
    return list(db.scalars(select(PatientQuestion).where(PatientQuestion.patient_id == patient.id)
                           .order_by(PatientQuestion.id.desc())))


@router.post("/questions", response_model=QuestionOut, status_code=201)
def send_question(payload: QuestionIn, user: User = Depends(require_patient),
                  db: Session = Depends(get_db)):
    patient = _patient(user)
    if patient.doctor_id is None:
        raise HTTPException(409, "you do not have a doctor in the app yet, so there is no one to send this to")
    waiting = db.scalar(select(func.count()).select_from(PatientQuestion).where(
        PatientQuestion.patient_id == patient.id, PatientQuestion.answer.is_(None)))
    if waiting >= MAX_OPEN_QUESTIONS:
        raise HTTPException(429, "you have many questions waiting for your doctor; please wait for a reply")
    plan = daily_tasks.latest_plan(db, patient.id)
    question = PatientQuestion(
        patient_id=patient.id, question=payload.question,
        context={"kind": payload.context_kind, "visit_id": plan.visit_id if plan else None},
    )
    db.add(question)
    db.flush()
    audit.record(db, actor=sign_in_name(user), action="question.asked", entity="patient_question",
                 entity_id=question.id, detail={"patient_id": patient.id})
    db.commit()
    db.refresh(question)
    return question


@router.post("/questions/seen")
def mark_replies_seen(user: User = Depends(require_patient), db: Session = Depends(get_db)) -> dict:
    """The patient has read their doctor's replies: they stop showing as new."""
    patient = _patient(user)
    unread = db.scalars(select(PatientQuestion).where(
        PatientQuestion.patient_id == patient.id, PatientQuestion.answer.is_not(None),
        PatientQuestion.seen_at.is_(None))).all()
    now = utcnow()
    for question in unread:
        question.seen_at = now
    db.commit()
    return {"seen": len(unread)}
