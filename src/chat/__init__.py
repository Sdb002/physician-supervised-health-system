"""The plan assistant: a patient asks about the plan their physician approved
and is answered from that plan, nothing else.

What it can say is closed. Every answer is a slice of the approved plan (the
physician's edited version when there is one, without the parts written for
the physician: src/api/report_template.for_patient), the physician's own
notes, or a fixed sentence the dashboard holds in English and Bangla; the
steps of a dish in the approved week come from the recipe dataset, as the
recipe pages show them. Nothing in this package writes text for a patient,
and nothing here imports src.llm (tests/test_plan_chat.py).

When the clinic has an API key, a language model may work out *what* was
asked (src/llm/chat_router.py, joined in src/api/plan_chat.py). Its reply is
reduced to an Intent - a kind from a closed list, a day, a meal, a topic, and
foods or exercises found in the datasets - before anything here reads it.
Without a key the same Intent comes from keyword rules (understand.py).

A question the plan cannot answer - a symptom, a medicine, a food that is not
in the plan - is not guessed at: the patient is told to ask their doctor and
can send the question to them (src/api/routes/chat.py).
"""
