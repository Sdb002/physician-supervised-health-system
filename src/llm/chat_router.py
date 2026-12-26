"""A patient's question -> what it asks: the plan assistant's optional reader.

Classification only. The model is sent the question and nothing about the
patient - no name, no plan, no results - and returns, as JSON in a fixed
schema, which of a closed list of questions it is (src.chat.understand.
INTENTS), the day, meal and topic it names, and the foods, dishes and
exercises it mentions. Nothing it returns is shown to the patient:
src/api/plan_chat.py keeps the labels, looks the mentions up in the datasets,
and the answer is built from the approved plan (src/chat).
"""

import json
from pathlib import Path

import anthropic
from pydantic import BaseModel, ValidationError, field_validator

from src.chat.understand import DAYS, INTENTS, MEALS, TOPICS
from src.llm.client import (
    FALLBACK_BETA,
    LLMIncompleteError,
    LLMUnavailableError,
    check_refusal,
    get_client,
)

CHAT_MODEL = "claude-opus-5-5"
MAX_MENTIONS = 3
_PROMPT = Path(__file__).resolve().parent / "prompts" / "chat_router_system.txt"

_SCHEMA = {
    "type": "object",
    "properties": {
        "intent": {"type": "string", "enum": list(INTENTS)},
        "day": {"type": "string", "enum": ["none", *DAYS]},
        "meal": {"type": "string", "enum": ["none", *MEALS]},
        "topic": {"type": "string", "enum": ["none", *TOPICS]},
        "mentions": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {"english": {"type": "string"}, "as_written": {"type": "string"}},
                "required": ["english", "as_written"],
                "additionalProperties": False,
            },
        },
        "red_flag": {"type": "boolean"},
    },
    "required": ["intent", "day", "meal", "topic", "mentions", "red_flag"],
    "additionalProperties": False,
}


class Mention(BaseModel):
    english: str
    as_written: str

    @field_validator("english", "as_written")
    @classmethod
    def _short(cls, value: str) -> str:
        return value.strip()[:80]


class RoutedQuestion(BaseModel):
    """What the model said the question asks, checked against the closed lists."""
    intent: str
    day: str
    meal: str
    topic: str
    mentions: list[Mention]
    red_flag: bool

    @field_validator("intent")
    @classmethod
    def _intent(cls, value: str) -> str:
        if value not in INTENTS:
            raise ValueError(f"unknown intent {value!r}")
        return value

    @field_validator("day", "meal", "topic")
    @classmethod
    def _label(cls, value: str, info) -> str:
        allowed = {"day": DAYS, "meal": MEALS, "topic": TOPICS}[info.field_name]
        if value != "none" and value not in allowed:
            raise ValueError(f"unknown {info.field_name} {value!r}")
        return value

    @field_validator("mentions")
    @classmethod
    def _few(cls, value: list) -> list:
        return value[:MAX_MENTIONS]


def route_question(text: str) -> RoutedQuestion:
    """Classify a patient's question. Raises LLMNotConfiguredError without an
    API key, LLMUnavailableError when the API cannot be reached or answers
    with an error, LLMRefusedError when the model declines, and
    LLMIncompleteError when the reply is cut off or does not fit the lists."""
    client = get_client().with_options(timeout=30.0, max_retries=1)
    try:
        response = client.beta.messages.create(
            model=CHAT_MODEL,
            max_tokens=4096,
            betas=[FALLBACK_BETA],
            fallbacks="default",
            system=_PROMPT.read_text(encoding="utf-8"),
            output_config={"effort": "low", "format": {"type": "json_schema", "schema": _SCHEMA}},
            messages=[{"role": "user", "content": f"<question>\n{text}\n</question>"}],
        )
    except anthropic.RateLimitError as exc:
        raise LLMUnavailableError("The AI service is rate-limited at the moment.") from exc
    except anthropic.APIStatusError as exc:
        raise LLMUnavailableError(f"The AI service answered with an error ({exc.status_code}).") from exc
    except anthropic.APIConnectionError as exc:  # timeouts included
        raise LLMUnavailableError("The AI service could not be reached.") from exc
    check_refusal(response)
    if response.stop_reason == "max_tokens":
        raise LLMIncompleteError("The AI reply was cut off before its end.")
    reply = next((block.text for block in response.content if block.type == "text"), "")
    try:
        return RoutedQuestion.model_validate(json.loads(reply))
    except (json.JSONDecodeError, ValidationError) as exc:
        raise LLMIncompleteError("The AI reply did not fit the question kinds.") from exc
