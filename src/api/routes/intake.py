"""Per-visit intake: the values the physician enters.

Creating a visit immediately runs the deterministic assessment engine and
stores a pending Assessment for physician review.
"""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from src.api.access import patient_for
from src.api.deps import get_db, require_staff
from src.api.schemas import AssessmentOut, VisitCreate
from src.api.services import ENGINE_VERSION, build_assessment
from src.core import audit
from src.db.models import Assessment, User, Visit

router = APIRouter(tags=["intake"])

@router.post("/patients/{patient_id}/visits", response_model=AssessmentOut, status_code=201)
def create_visit(
    patient_id: int,
    payload: VisitCreate,
    db: Session = Depends(get_db),
    staff: User = Depends(require_staff),
):
    patient = patient_for(staff, patient_id, db)

    biomarkers = {k: v for k, v in payload.biomarkers.model_dump().items() if v is not None}
    visit = Visit(
        patient_id=patient.id,
        weight_kg=payload.weight_kg,
        biomarkers=biomarkers,
    )
    db.add(visit)
    db.flush()

    result = build_assessment(patient, visit)
    assessment = Assessment(visit_id=visit.id, result=result, engine_version=ENGINE_VERSION)
    db.add(assessment)
    db.flush()

    audit.record(db, actor=staff.email, action="visit.create", entity="visit", entity_id=visit.id,
                 detail={"biomarkers": biomarkers})
    audit.record(db, actor="engine", action="assessment.create", entity="assessment",
                 entity_id=assessment.id, detail={"engine_version": ENGINE_VERSION})
    db.commit()
    return assessment


@router.post("/patients/{patient_id}/visits/{visit_id}/reissue", response_model=AssessmentOut,
             status_code=201)
def reissue_visit(
    patient_id: int,
    visit_id: int,
    db: Session = Depends(get_db),
    staff: User = Depends(require_staff),
):
    """Rebuild an approved plan on the current engine. The approved plan was
    made by an older engine and stays as it was signed off: the patient keeps
    reading it until a physician approves the new one. The rebuild is a new
    visit holding the same weight and laboratory values (reissue_of_visit_id
    names the visit they came from), assessed from the patient's record as it
    is now and queued for review like any other."""
    patient = patient_for(staff, patient_id, db)
    original = db.get(Visit, visit_id)
    if original is None or original.patient_id != patient.id:
        raise HTTPException(404, "visit not found")
    assessment = original.assessment
    if assessment is None or assessment.status != "approved":
        raise HTTPException(409, "only an approved plan is re-issued; a plan awaiting review "
                                 "is rebuilt whenever the patient's record changes")
    if assessment.engine_version == ENGINE_VERSION:
        raise HTTPException(409, f"this plan was made by the current engine ({ENGINE_VERSION})")
    waiting = db.scalars(
        select(Assessment).join(Visit).where(
            Visit.reissue_of_visit_id == original.id, Assessment.status == "pending")
    ).first()
    if waiting is not None:
        raise HTTPException(409, f"a rebuild of this plan is already awaiting review "
                                 f"(assessment {waiting.id})")

    visit = Visit(
        patient_id=patient.id,
        weight_kg=original.weight_kg,
        biomarkers=dict(original.biomarkers or {}),
        reissue_of_visit_id=original.id,
    )
    db.add(visit)
    db.flush()
    result = build_assessment(patient, visit)
    rebuilt = Assessment(visit_id=visit.id, result=result, engine_version=ENGINE_VERSION)
    db.add(rebuilt)
    db.flush()

    audit.record(db, actor=staff.email, action="visit.reissue", entity="visit", entity_id=visit.id,
                 detail={"from_visit": original.id, "from_assessment": assessment.id,
                         "from_engine": assessment.engine_version})
    audit.record(db, actor="engine", action="assessment.create", entity="assessment",
                 entity_id=rebuilt.id, detail={"engine_version": ENGINE_VERSION,
                                               "reissue_of_visit": original.id})
    db.commit()
    return rebuilt
