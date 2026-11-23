"""Lab-report image → structured biomarker values (physician-confirmed prefill).

The extracted values are never scored directly: the API returns them to the
intake form, where the physician reviews and confirms each one before any
clinical rule runs.
"""

import base64
import json
from pathlib import Path

from pydantic import BaseModel

from src.llm.client import FALLBACK_BETA, MODEL, check_refusal, get_client

_PROMPTS = Path(__file__).resolve().parent / "prompts"


class ExtractedBiomarkers(BaseModel):
    fasting_glucose: float | None = None  # mg/dL
    systolic_bp: float | None = None      # mmHg
    diastolic_bp: float | None = None     # mmHg
    hemoglobin: float | None = None       # g/dL
    hba1c: float | None = None            # %
    creatinine: float | None = None       # mg/dL
    egfr: float | None = None             # mL/min/1.73 m2
    potassium: float | None = None        # mmol/L
    total_cholesterol: float | None = None  # mg/dL
    ldl_cholesterol: float | None = None
    hdl_cholesterol: float | None = None
    triglycerides: float | None = None
    notes: str = ""


_number_or_null = {"anyOf": [{"type": "number"}, {"type": "null"}]}

_FIELDS = ("fasting_glucose", "systolic_bp", "diastolic_bp", "hemoglobin", "hba1c",
           "creatinine", "egfr", "potassium", "total_cholesterol", "ldl_cholesterol",
           "hdl_cholesterol", "triglycerides")

_SCHEMA = {
    "type": "object",
    "properties": {**{name: _number_or_null for name in _FIELDS}, "notes": {"type": "string"}},
    "required": [*_FIELDS, "notes"],
    "additionalProperties": False,
}


def extract_biomarkers(image_bytes: bytes, media_type: str) -> ExtractedBiomarkers:
    """OCR a lab-report image. Raises LLMNotConfiguredError without an API key."""
    client = get_client()
    image_b64 = base64.standard_b64encode(image_bytes).decode("utf-8")

    response = client.beta.messages.create(
        model=MODEL,
        max_tokens=4096,
        betas=[FALLBACK_BETA],
        fallbacks="default",
        system=(_PROMPTS / "ocr_system.txt").read_text(encoding="utf-8"),
        output_config={"format": {"type": "json_schema", "schema": _SCHEMA}},
        messages=[{
            "role": "user",
            "content": [
                {
                    "type": "image",
                    "source": {"type": "base64", "media_type": media_type, "data": image_b64},
                },
                {"type": "text", "text": "Extract the biomarker values from this lab report."},
            ],
        }],
    )
    check_refusal(response)
    text = next(b.text for b in response.content if b.type == "text")
    return ExtractedBiomarkers.model_validate(json.loads(text))
