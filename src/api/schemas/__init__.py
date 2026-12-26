from datetime import datetime

from pydantic import AliasChoices, BaseModel, ConfigDict, Field, field_validator, model_validator

from src.diet.excluded_foods import MAX_EXCLUDED


class BiomarkersIn(BaseModel):
    fasting_glucose: float | None = Field(None, ge=10, le=1000, description="mg/dL")
    systolic_bp: float | None = Field(None, ge=40, le=300, description="mmHg")
    diastolic_bp: float | None = Field(None, ge=20, le=200, description="mmHg")
    hemoglobin: float | None = Field(None, ge=1, le=25, description="g/dL")
    # since engine 0.15.0 (bands in data/reference/biomarker_ranges.yaml)
    hba1c: float | None = Field(None, ge=3, le=20, description="%")
    # the engine estimates the eGFR from the creatinine when none is entered
    creatinine: float | None = Field(None, ge=0.1, le=25, description="mg/dL")
    egfr: float | None = Field(None, ge=1, le=200, description="mL/min/1.73 m²")
    potassium: float | None = Field(None, ge=1.5, le=10, description="mmol/L")
    total_cholesterol: float | None = Field(None, ge=40, le=1000, description="mg/dL")
    ldl_cholesterol: float | None = Field(None, ge=10, le=600, description="mg/dL")
    hdl_cholesterol: float | None = Field(None, ge=5, le=200, description="mg/dL")
    triglycerides: float | None = Field(None, ge=10, le=5000, description="mg/dL")


class ExerciseScreeningIn(BaseModel):
    """The ACSM 2015 pre-exercise screening (src/lifestyle/screening.py):
    None for a question not asked."""

    exercises_regularly: bool | None = None
    cardiovascular_disease: bool | None = None
    symptoms: list[str] = Field(default=[], max_length=20)

    @model_validator(mode="after")
    def _known_symptoms(self):
        from src.lifestyle.screening import symptom_keys
        unknown = sorted(set(self.symptoms) - set(symptom_keys()))
        if unknown:
            raise ValueError(f"unknown symptoms: {', '.join(unknown)}")
        return self


class RamadanIn(BaseModel):
    """Whether the patient will fast in Ramadan, and the IDF-DAR 2021 risk
    answers the record holds (data/reference/ramadan_risk.yaml). HbA1c and
    eGFR come from the visit; pregnancy from the record, with whether it is
    within targets answered here."""

    model_config = ConfigDict(extra="forbid")
    fasting: bool = False
    diabetes_type: str | None = None
    duration: str | None = None
    hypoglycaemia: str | None = None
    treatment: str | None = None
    smbg: str | None = None
    acute_complications: str | None = None
    macrovascular: str | None = None
    frailty: str | None = None
    physical_labour: str | None = None
    previous_ramadan: str | None = None
    fasting_hours: str | None = None
    pregnancy: str | None = Field(None, pattern="^(within_targets|not_within_targets)$")

    @model_validator(mode="after")
    def _known_answers(self):
        from src.clinical.ramadan import answer_keys
        for element, answers in answer_keys().items():
            value = getattr(self, element)
            if value is not None and value not in answers:
                raise ValueError(f"{element}: '{value}' is not one of {', '.join(answers)}")
        return self


def _injury_regions(regions: list[str] | None) -> list[str] | None:
    """The body regions an injury is recorded at, each once, in the order
    sent; 422 for a region the exercise dataset does not rate."""
    if regions is None:
        return None
    from src.clinical.contraindication import known_injuries
    unknown = sorted(set(regions) - set(known_injuries()))
    if unknown:
        raise ValueError(f"unknown injury regions: {', '.join(unknown)}")
    return list(dict.fromkeys(regions))


_ACTIVITY_PATTERN = "^(sedentary|light|moderate|active)$"
_FITNESS_PATTERN = "^(beginner|intermediate|advanced)$"


class ExcludedFoodPick(BaseModel):
    """A food or dish as a form sends it: its id from GET /foods/catalogue,
    with the name the form showed it under. The name tells an entry sent
    back unchanged from a fresh pick of whatever carries that id today."""

    id: str = Field(min_length=1, max_length=50)
    name_en: str = Field("", max_length=200)


class PatientProfile(BaseModel):
    """What the engine reads off a patient, apart from their name."""

    sex: str = Field(pattern="^(male|female)$")
    birth_year: int = Field(ge=1900, le=2030)
    height_cm: float = Field(gt=30, lt=260)
    pregnant: bool = False
    pregnancy_trimester: int | None = Field(None, ge=1, le=3)
    conditions: list[str] = []
    dietary_restrictions: list[str] = []
    # the foods and dishes the patient does not eat: bare ids are accepted too
    excluded_foods: list[str | ExcludedFoodPick] = Field(default=[], max_length=MAX_EXCLUDED)
    fitness_level: str = Field("beginner", pattern=_FITNESS_PATTERN)
    # None = not recorded: the energy target then assumes a level and says so
    activity_level: str | None = Field(None, pattern=_ACTIVITY_PATTERN)
    # None = not asked (engine 0.15.0)
    exercise_screening: ExerciseScreeningIn | None = None
    ramadan: RamadanIn | None = None
    # body regions with a current injury or pain (engine 0.16.0), keys of
    # data/reference/contraindications.yaml `injuries`
    injuries: list[str] = Field(default=[], max_length=12)

    _known_injuries = field_validator("injuries")(_injury_regions)

    @model_validator(mode="after")
    def _trimester_only_in_pregnancy(self):
        if not self.pregnant:
            self.pregnancy_trimester = None
        return self


class PatientCreate(PatientProfile):
    name: str = Field(min_length=1, max_length=200)
    notes: str = ""


class PatientUpdate(BaseModel):
    """A change to a patient's record: only the fields sent are changed."""

    name: str | None = Field(None, min_length=1, max_length=200)
    height_cm: float | None = Field(None, gt=30, lt=260)
    pregnant: bool | None = None
    pregnancy_trimester: int | None = Field(None, ge=1, le=3)
    conditions: list[str] | None = None
    dietary_restrictions: list[str] | None = None
    # the whole list as it should be afterwards
    excluded_foods: list[str | ExcludedFoodPick] | None = Field(None, max_length=MAX_EXCLUDED)
    fitness_level: str | None = Field(None, pattern=_FITNESS_PATTERN)
    activity_level: str | None = Field(None, pattern=_ACTIVITY_PATTERN)
    exercise_screening: ExerciseScreeningIn | None = None
    ramadan: RamadanIn | None = None
    # the whole list as it should be afterwards
    injuries: list[str] | None = Field(None, max_length=12)
    notes: str | None = None

    _known_injuries = field_validator("injuries")(_injury_regions)


class ExcludedFood(BaseModel):
    """A food or dish a patient does not eat, as recorded on the patient:
    sent in by id, kept and returned with the name it had when chosen."""

    id: str
    kind: str  # "food" | "recipe"
    name_en: str
    name_bn: str = ""


class PatientOut(PatientCreate):
    model_config = ConfigDict(from_attributes=True)
    id: int
    # the doctor whose patient this is; None = not yet with a doctor
    doctor_id: int | None = None
    created_at: datetime
    excluded_foods: list[ExcludedFood] = []


class UnassignedPatientOut(BaseModel):
    """A patient with no doctor yet, as a doctor sees them before taking them
    on: enough to recognise the person in front of them, nothing clinical."""

    model_config = ConfigDict(from_attributes=True)
    id: int
    name: str
    sex: str
    birth_year: int
    created_at: datetime


class PatientAssign(BaseModel):
    """An admin's choice of doctor for a patient; None leaves them unassigned."""

    doctor_id: int | None


class VisitCreate(BaseModel):
    weight_kg: float = Field(gt=2, lt=400)
    biomarkers: BiomarkersIn = BiomarkersIn()


class VisitOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    patient_id: int
    weight_kg: float
    biomarkers: dict
    # the visit an approved plan was rebuilt from, for a re-issued visit
    reissue_of_visit_id: int | None = None
    created_at: datetime
    # filled in by GET /patients/{id}/visits: where the visit's plan stands,
    # and whether it can be rebuilt on the current engine (approved by an
    # older engine, no rebuild of it awaiting review)
    assessment_status: str | None = None
    engine_version: str | None = None
    can_reissue: bool = False


class AssessmentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    visit_id: int
    status: str
    result: dict
    engine_version: str
    created_at: datetime


class QueueItem(BaseModel):
    assessment: AssessmentOut
    patient: PatientOut
    visit: VisitOut


class MealItemEdit(BaseModel):
    """One plan item: a single food (food_id) or a household dish
    (recipe_id), with its quantity in grams either way."""

    food_id: str | None = Field(None, min_length=1, max_length=50)
    recipe_id: str | None = Field(None, min_length=1, max_length=50)
    qty_g: float = Field(ge=5, le=2000)
    # display name the physician saw — lets the server detect when the dataset
    # was replaced and the id now denotes a different food entirely
    name_en: str = Field("", max_length=200)

    @model_validator(mode="after")
    def _one_kind(self):
        if (self.food_id is None) == (self.recipe_id is None):
            raise ValueError("give exactly one of food_id or recipe_id")
        return self


class ExercisePlanEdit(BaseModel):
    aerobic_days: int = Field(ge=1, le=7)
    strength_days: int = Field(ge=0, le=7)
    flexibility_days: int = Field(ge=0, le=7)
    # planned for patients 65 and over (engine 0.12.0); absent keeps the plan's
    balance_days: int | None = Field(None, ge=0, le=7)
    aerobic_min_per_session: int = Field(ge=5, le=180)
    # category -> exercise_ids the physician kept (validated against the
    # contraindication-filtered exercise list server-side)
    type: dict[str, list[str]] = {}


class PlanEditIn(BaseModel):
    """Physician edits to the diet/exercise plan, recomputed deterministically.

    A week plan (engine 0.4.0 onwards) is sent as `days`, one meals mapping per
    day in plan order; a one-day plan from an older assessment as `meals`."""

    days: list[dict[str, list[MealItemEdit]]] | None = Field(None, max_length=7)
    meals: dict[str, list[MealItemEdit]] | None = None
    exercise: ExercisePlanEdit | None = None


class WordingIn(BaseModel):
    """The plan as the physician has it on screen - what an approval would
    carry - to word the patient's report from."""

    comment: str = ""
    edited_result: dict | None = None
    # False asks for the standard wording even where an LLM is configured
    use_llm: bool = True


class ReportWording(BaseModel):
    text: str
    source: str  # "llm" | "template"
    # why the standard wording stands where the LLM's was asked for:
    # "refused" | "incomplete" | "unavailable"
    fallback: str | None = None


class WordingOut(BaseModel):
    """The report as the patient would read it, for the physician to read
    first. An approval names this wording by its fingerprint."""

    fingerprint: str
    texts: dict[str, ReportWording]  # by language: "en", "bn"
    ai_available: bool


class ReviewDecision(BaseModel):
    decision: str = Field(pattern="^(approved|rejected)$")
    comment: str = ""
    edited_result: dict | None = None  # if the physician edited the engine output
    # an approval: the fingerprint of the report wording the physician was
    # shown (POST /review/{id}/wording), which is the wording it releases
    wording: str | None = Field(None, max_length=64)


class ApprovalOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    assessment_id: int
    physician_name: str
    decision: str
    comment: str
    created_at: datetime


class DoctorNoteCreate(BaseModel):
    note: str = Field(min_length=1, max_length=4000)


class DoctorNoteUpdate(BaseModel):
    note: str = Field(min_length=1, max_length=4000)


class DoctorNoteOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    visit_id: int
    physician_name: str
    note: str
    created_at: datetime
    updated_at: datetime | None


class ReportOut(BaseModel):
    visit_id: int
    patient_name: str
    lang: str
    source: str  # "llm" | "template"
    text: str
    approved_by: str
    approved_at: datetime
    # the engine that built this plan, and the one running now: a plan from
    # an older engine stays as approved, and the physician is told it is older
    engine_version: str = ""
    current_engine_version: str = ""
    # structured payload so the dashboard can render a full report document;
    # `result` is the approved (possibly physician-edited) assessment
    comment: str = ""
    visit_date: datetime | None = None
    result: dict = {}
    notes: list[DoctorNoteOut] = []


# --- auth / accounts ---------------------------------------------------------

_EMAIL_PATTERN = r"^[^@\s]+@[^@\s]+\.[^@\s]+$"


class PatientProfileIn(PatientProfile):
    """Health profile a patient supplies when registering their own account."""


def _blank_is_none(value):
    return None if isinstance(value, str) and not value.strip() else value


class RegisterIn(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    # a doctor gives an email; a patient an email, a mobile number or both
    # (checked in src/api/routes/auth.py, so the message reads plainly)
    email: str | None = Field(None, pattern=_EMAIL_PATTERN, max_length=255)
    phone: str | None = Field(None, max_length=32)
    password: str = Field(min_length=8, max_length=128)
    role: str = Field(pattern="^(doctor|patient)$")  # admins are provisioned, never self-registered
    # doctor-only
    specialty: str = Field("", max_length=200)
    license_no: str = Field("", max_length=100)
    # patient-only
    profile: PatientProfileIn | None = None

    _blank = field_validator("email", "phone", mode="before")(_blank_is_none)


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    email: str | None
    phone: str | None = None
    name: str
    role: str
    status: str
    specialty: str
    license_no: str
    patient_id: int | None
    created_at: datetime
    # a temporary password is in use: the app asks for a new one first
    must_change_password: bool = False


class LoginIn(BaseModel):
    # an email address or a phone number; "email" is still accepted as the key
    login: str = Field(max_length=255, validation_alias=AliasChoices("login", "email"))
    password: str = Field(max_length=128)
    # when set, the login is rejected if the account has a different role —
    # each dashboard has its own sign-in page
    role: str | None = Field(None, pattern="^(admin|doctor|patient)$")


class LoginOut(BaseModel):
    token: str
    user: UserOut


class PatientAccountCreate(BaseModel):
    """Login credentials a doctor sets up for an existing patient: an email,
    a mobile number or both."""

    email: str | None = Field(None, pattern=_EMAIL_PATTERN, max_length=255)
    phone: str | None = Field(None, max_length=32)
    password: str = Field(min_length=8, max_length=128)

    _blank = field_validator("email", "phone", mode="before")(_blank_is_none)


class PatientAccountOut(BaseModel):
    """Whether a patient row has a linked login, and what it signs in with."""

    email: str | None
    phone: str | None = None


class PasswordChange(BaseModel):
    current_password: str = Field(max_length=128)
    new_password: str = Field(min_length=8, max_length=128)


class TemporaryPasswordOut(BaseModel):
    """A one-time password, shown once to the doctor or admin who set it."""

    temporary_password: str


class DoctorDecision(BaseModel):
    decision: str = Field(pattern="^(approved|rejected)$")


class AdminPatientOut(BaseModel):
    """Patient row for the admin panel, with the linked login (if any)."""

    patient: PatientOut
    account_email: str | None
    account_phone: str | None = None


class AdminStats(BaseModel):
    patients: int
    doctors_active: int
    doctors_pending: int
    visits: int
    assessments_pending: int
    assessments_approved: int
    assessments_rejected: int


class AuditOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    actor: str
    action: str
    entity: str
    entity_id: int | None
    detail: dict
    created_at: datetime


class VisitStatusItem(BaseModel):
    """One row of the patient dashboard: a visit plus where it is in review."""

    visit: VisitOut
    status: str  # pending | approved | rejected
    assessment_id: int | None
    report_ready: bool


class PatientDashboardOut(BaseModel):
    patient: PatientOut
    items: list[VisitStatusItem]


# --- the plan assistant and patients' questions to their doctor -------------

def _words(value: str) -> str:
    value = value.strip()
    if not value:
        raise ValueError("write something first")
    return value


class ChatIn(BaseModel):
    message: str = Field(min_length=1, max_length=500)

    @field_validator("message")
    @classmethod
    def _not_blank(cls, value: str) -> str:
        return _words(value)


class ChatReplyOut(BaseModel):
    """One answer of the plan assistant (src/chat/answer.py): its kind and
    the parts of the approved plan that answer the question, which differ by
    kind and are passed on as they are."""

    model_config = ConfigDict(extra="allow")
    kind: str
    forward: bool          # whether the patient is offered to send the question to their doctor
    understood_by: str     # keywords | ai: who worked out what was asked
    plan: dict | None      # the approved plan answered from: visit_id, approved_at, approved_by
    doctor_available: bool


class QuestionIn(BaseModel):
    question: str = Field(min_length=1, max_length=1000)
    # the kind of assistant answer the patient sends the question on from, if any
    context_kind: str | None = None

    @field_validator("question")
    @classmethod
    def _not_blank(cls, value: str) -> str:
        return _words(value)

    @field_validator("context_kind")
    @classmethod
    def _known_kind(cls, value: str | None) -> str | None:
        from src.chat.answer import REPLY_KINDS
        if value is not None and value not in REPLY_KINDS:
            raise ValueError(f"unknown answer kind {value!r}")
        return value


class QuestionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    question: str
    context: dict
    asked_at: datetime
    answer: str | None
    answered_by: str | None
    answered_at: datetime | None
    seen_at: datetime | None


class StaffQuestionOut(QuestionOut):
    patient_id: int
    patient_name: str


class AnswerIn(BaseModel):
    answer: str = Field(min_length=1, max_length=2000)

    @field_validator("answer")
    @classmethod
    def _not_blank(cls, value: str) -> str:
        return _words(value)
