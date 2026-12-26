"""The plan assistant, joined: which approved plan the patient has, what they
asked, and the answer from that plan (src/chat).

What was asked is read by the keyword rules (src/chat/understand.py) and,
when the clinic has an API key and has not turned it off (CHAT_AI), by a
language model as well (src/llm/chat_router.py), at most
AI_QUESTIONS_PER_HOUR times an hour for one account. The model's reply is
cut down to an Intent here: its labels, checked against the closed lists, and
the foods and exercises its mentions name in the datasets. Its words go no
further, except a phrase the patient themselves wrote, checked against their
question, when it names nothing the datasets have.

The keyword rules keep the last word on safety: a sign of an emergency or a
question about medicines that they find is answered as one, whatever the
model said; if the model finds one they missed, that stands too. Without
the model, or when it fails, the rules answer alone.
"""

import threading
import time
from collections import deque

from sqlalchemy.orm import Session

from src.api import daily_tasks
from src.chat.answer import ApprovedPlan
from src.chat.names import MAX_MENTIONS, subjects_in
from src.chat.text import normalize
from src.chat.understand import Intent, understand
from src.core.config import settings
from src.db.models import Visit
from src.llm import chat_router
from src.llm.client import (
    LLMIncompleteError,
    LLMNotConfiguredError,
    LLMRefusedError,
    LLMUnavailableError,
    llm_available,
)

AI_QUESTIONS_PER_HOUR = 30
_asked: dict[int, deque] = {}
_lock = threading.Lock()


def approved_plan(db: Session, patient_id: int) -> ApprovedPlan | None:
    """The patient's most recent approved plan, as the daily task list and
    the report read it, with the physician's remark and notes on that visit."""
    plan = daily_tasks.latest_plan(db, patient_id)
    if plan is None:
        return None
    visit = db.get(Visit, plan.visit_id)
    notes = tuple(
        {"note": n.note, "physician_name": n.physician_name, "created_at": n.created_at,
         "updated_at": n.updated_at}
        for n in visit.doctor_notes
    )
    return ApprovedPlan(plan.visit_id, plan.approved_at, plan.approved_by, plan.result,
                        visit.assessment.approval.comment or "", notes)


def ai_allowed(user_id: int) -> bool:
    """Whether this question may go to the language model, counting it if so."""
    if not (settings.chat_ai and llm_available()):
        return False
    now = time.monotonic()
    with _lock:
        asked = _asked.setdefault(user_id, deque())
        while asked and now - asked[0] > 3600:
            asked.popleft()
        if len(asked) >= AI_QUESTIONS_PER_HOUR:
            return False
        asked.append(now)
    return True


def understand_question(text: str, user_id: int) -> Intent:
    by_rules = understand(text)
    if by_rules.kind == "red_flag" or not ai_allowed(user_id):
        return by_rules
    try:
        routed = chat_router.route_question(text)
    except (LLMNotConfiguredError, LLMUnavailableError, LLMRefusedError, LLMIncompleteError):
        return by_rules
    if routed.red_flag or routed.intent == "red_flag":
        return Intent("red_flag", understood_by="ai")
    if by_rules.kind == "medicine":
        return by_rules
    if routed.intent == "medicine":
        return Intent("medicine", understood_by="ai")
    return _intent_from(routed, text)


def _intent_from(routed: chat_router.RoutedQuestion, text: str) -> Intent:
    """The model's labels, and its mentions as the datasets name them."""
    subjects, unmatched = [], []
    asked = normalize(text)
    for mention in routed.mentions:
        found = subjects_in(mention.english, limit=1) or subjects_in(mention.as_written, limit=1)
        if found:
            subjects += [s for s in found if s not in subjects]
            continue
        own_words = normalize(mention.as_written)
        if own_words and f" {own_words} " in f" {asked} ":
            unmatched.append(own_words)
    # and what the rules find in the patient's own words
    subjects += [s for s in subjects_in(text) if s not in subjects]

    def label(value: str) -> str | None:
        return None if value == "none" else value

    return Intent(routed.intent, day=label(routed.day), meal=label(routed.meal),
                  topic=label(routed.topic), subjects=tuple(subjects[:MAX_MENTIONS]),
                  unmatched=tuple(unmatched[:MAX_MENTIONS]), understood_by="ai")
