"""Deterministic patient-report text (English/Bangla) — the standard wording.

Renders the assessment into readable text with fixed templates, so a report
can be worded with no API key, and whenever the LLM declines or fails. The
LLM path in src/llm/report_writer.py produces friendlier prose from the same
data. Either wording is written before approval and read by the physician
(src/api/report_wording.py).
"""

from src.clinical.contraindication import injury_label
from src.diet.salt_spoons import cut_percent, grams_per_teaspoon, teaspoons

# The engine's notes to the reviewing physician: the cautions, the pre-exercise
# screening and the Ramadan risk score (engine 0.15.0).
STAFF_ONLY = frozenset({"cautions", "exercise_screening", "ramadan"})


def for_patient(result: dict) -> dict:
    """The assessment as the patient is given it. What is for the reviewing
    physician (STAFF_ONLY) is not part of the patient's report, in its text
    or in what the patient is sent."""
    return {key: value for key, value in result.items() if key not in STAFF_ONLY}


_LABELS = {
    "en": {
        "greeting": "Dear {name},",
        "intro": "Your physician has reviewed and approved this health plan for you.",
        "findings": "What your check-up found",
        "bmi": "Body mass index (BMI): {bmi} ({category})",
        "conditions": "Conditions considered in this plan: {items}",
        "injuries": "Injuries considered in your exercise plan: {items}",
        "why": "Why this plan",
        "diet": "Your daily food plan (target: {kcal} kcal)",
        "diet_week": "Your food plan for the week (target: {kcal} kcal a day)",
        "diet_total": "Planned total: about {kcal} kcal/day",
        "diet_week_total": "Planned: about {kcal} kcal a day on average",
        "salt": "Cooking salt for the day: {spoons}",
        "salt_less": "Cooking salt for the day: {spoons}, {percent}% less than the recipes list",
        "salt_note": "Cook each day's dishes with no more salt than the amount shown for that day, and add no salt at the table.",
        "salt_measure": "The amount of salt is for one person, for all of that day's dishes together. Fill the teaspoon level, not heaped: a level teaspoon holds {g} g of salt. When you cook for more people, use that much for each of them.",
        "foods": "Foods that suit your plan",
        "recipes": "Recommended home recipes",
        "recipe_line": "{name} ({category}) — 1 serving ≈ {grams} g, {kcal} kcal; {tier}",
        "exercise": "Your exercise plan",
        "aerobic": "Aerobic activity: {min} minutes per session, {days} days a week (target heart rate {lo}-{hi} beats/min)",
        "strength": "Strength training: {days} days a week",
        "flexibility": "Flexibility / stretching: {days} days a week",
        "balance": "Balance: {days} days a week",
        "easier": "Start with the easier version: {text}",
        "with_condition": "With your {condition}: {note}",
        "with_injury": "With your injury ({regions}): keep to a range that does not hurt, and stop if it hurts.",
        "progression": "How to progress: {text}",
        "safety": "For your safety, foods and exercises that are not suitable for your condition were removed before this plan was made.",
        "comment": "A note from your physician: {comment}",
        "closing": "This plan was approved by your physician. If anything is unclear or you feel unwell, please contact them.",
        "no_flags": "All measured values were in the normal range.",
    },
    "bn": {
        "greeting": "প্রিয় {name},",
        "intro": "আপনার চিকিৎসক এই স্বাস্থ্য পরিকল্পনাটি পর্যালোচনা করে অনুমোদন করেছেন।",
        "findings": "আপনার পরীক্ষায় যা পাওয়া গেছে",
        "bmi": "বডি মাস ইনডেক্স (BMI): {bmi} ({category})",
        "conditions": "এই পরিকল্পনায় বিবেচিত অবস্থা: {items}",
        "injuries": "ব্যায়ামের পরিকল্পনায় বিবেচিত আঘাত: {items}",
        "why": "কেন এই পরিকল্পনা",
        "diet": "আপনার দৈনিক খাবারের পরিকল্পনা (লক্ষ্য: {kcal} কিলোক্যালরি)",
        "diet_week": "আপনার সপ্তাহের খাবারের পরিকল্পনা (লক্ষ্য: দিনে {kcal} কিলোক্যালরি)",
        "diet_total": "পরিকল্পিত মোট: প্রায় {kcal} কিলোক্যালরি/দিন",
        "diet_week_total": "পরিকল্পিত: গড়ে দিনে প্রায় {kcal} কিলোক্যালরি",
        "salt": "সারা দিনের রান্নার লবণ: {spoons}",
        "salt_less": "সারা দিনের রান্নার লবণ: {spoons}, রেসিপিতে লেখা পরিমাণের চেয়ে {percent}% কম",
        "salt_note": "প্রতিদিনের রান্নায় ওই দিনের জন্য দেখানো পরিমাণের বেশি লবণ দেবেন না, আর পাতে আলাদা লবণ নেবেন না।",
        "salt_measure": "লবণের এই পরিমাণ একজনের জন্য, ওই দিনের সব রান্না মিলিয়ে। চা চামচ সমান করে ভরুন, উঁচু করে নয়: সমান করে ভরা এক চা চামচে {g} গ্রাম লবণ থাকে। কয়েকজনের জন্য একসাথে রাঁধলে জনপ্রতি এই পরিমাণ লবণ দিন।",
        "foods": "আপনার পরিকল্পনার উপযোগী খাবার",
        "recipes": "সুপারিশকৃত ঘরোয়া রান্না",
        "recipe_line": "{name} ({category}) — ১ পরিবেশন ≈ {grams} গ্রাম, {kcal} কিলোক্যালরি; {tier}",
        "exercise": "আপনার ব্যায়ামের পরিকল্পনা",
        "aerobic": "অ্যারোবিক ব্যায়াম: প্রতিবার {min} মিনিট, সপ্তাহে {days} দিন (লক্ষ্য হৃদস্পন্দন {lo}-{hi} বার/মিনিট)",
        "strength": "শক্তি ব্যায়াম: সপ্তাহে {days} দিন",
        "flexibility": "নমনীয়তা / স্ট্রেচিং: সপ্তাহে {days} দিন",
        "balance": "ভারসাম্যের ব্যায়াম: সপ্তাহে {days} দিন",
        "easier": "সহজ রূপটি দিয়ে শুরু করুন: {text}",
        "with_condition": "আপনার {condition} থাকায়: {note}",
        "with_injury": "আপনার আঘাত থাকায় ({regions}): যতটুকু করলে ব্যথা হয় না ততটুকুই করুন, ব্যথা হলে থামুন।",
        "progression": "কীভাবে এগোবেন: {text}",
        "safety": "আপনার নিরাপত্তার জন্য, আপনার অবস্থার সাথে মানানসই নয় এমন খাবার ও ব্যায়াম এই পরিকল্পনা তৈরির আগেই বাদ দেওয়া হয়েছে।",
        "comment": "আপনার চিকিৎসকের মন্তব্য: {comment}",
        "closing": "এই পরিকল্পনাটি আপনার চিকিৎসক অনুমোদন করেছেন। কিছু অস্পষ্ট হলে বা অসুস্থ বোধ করলে চিকিৎসকের সাথে যোগাযোগ করুন।",
        "no_flags": "পরিমাপ করা সব মান স্বাভাবিক সীমার মধ্যে ছিল।",
    },
}

# Human-readable clinical vocabulary. Without this the patient report printed
# raw engine keys - "fasting_glucose: 132.0 mg/dL - hypertension stage2" - in
# both languages, so the Bangla report was half English.
_BIOMARKERS = {
    "en": {
        "fasting_glucose": "Fasting blood glucose",
        "systolic_bp": "Blood pressure (upper / systolic)",
        "diastolic_bp": "Blood pressure (lower / diastolic)",
        "hemoglobin": "Haemoglobin",
        "hba1c": "HbA1c (average blood sugar)",
        "egfr": "Kidney function (eGFR)",
        "potassium": "Blood potassium",
        "total_cholesterol": "Total cholesterol",
        "ldl_cholesterol": "LDL cholesterol",
        "hdl_cholesterol": "HDL cholesterol",
        "triglycerides": "Triglycerides",
    },
    "bn": {
        "fasting_glucose": "খালি পেটে রক্তে গ্লুকোজ",
        "systolic_bp": "রক্তচাপ (উপরের / সিস্টোলিক)",
        "diastolic_bp": "রক্তচাপ (নিচের / ডায়াস্টোলিক)",
        "hemoglobin": "হিমোগ্লোবিন",
        "hba1c": "এইচবিএওয়ানসি (গড় রক্তে শর্করা)",
        "egfr": "কিডনির কার্যক্ষমতা (ইজিএফআর)",
        "potassium": "রক্তে পটাশিয়াম",
        "total_cholesterol": "মোট কোলেস্টেরল",
        "ldl_cholesterol": "এলডিএল কোলেস্টেরল",
        "hdl_cholesterol": "এইচডিএল কোলেস্টেরল",
        "triglycerides": "ট্রাইগ্লিসারাইড",
    },
}

_RISK_LABELS = {
    "en": {
        "normal": "within the normal range",
        "elevated": "slightly raised",
        "prediabetes": "pre-diabetes range",
        "diabetes_range": "diabetes range",
        "hypoglycemia": "low blood sugar",
        "hypertension_stage1": "high blood pressure, stage 1",
        "hypertension_stage2": "high blood pressure, stage 2",
        "hypertensive_crisis": "dangerously high blood pressure",
        "mild_anemia": "mild anaemia",
        "moderate_anemia": "moderate anaemia",
        "severe_anemia": "severe anaemia",
        "mildly_decreased": "mildly lower than a young adult's",
        "ckd_g3a": "kidney function moderately reduced (stage 3a)",
        "ckd_g3b": "kidney function reduced (stage 3b)",
        "ckd_g4": "kidney function severely reduced (stage 4)",
        "kidney_failure": "kidney failure range (stage 5)",
        "hyperkalemia": "high potassium",
        "hyperkalemia_over_5_5": "high potassium, above 5.5",
        "desirable": "desirable",
        "optimal": "optimal",
        "near_optimal": "near optimal",
        "borderline_high": "borderline high",
        "high_total_cholesterol": "high",
        "high_ldl": "high",
        "very_high_ldl": "very high",
        "low_hdl": "low",
        "high_hdl": "high (protective)",
        "high_triglycerides": "high",
        "very_high_triglycerides": "very high",
    },
    "bn": {
        "normal": "স্বাভাবিক সীমার মধ্যে",
        "elevated": "কিছুটা বেশি",
        "prediabetes": "প্রি-ডায়াবেটিসের মাত্রা",
        "diabetes_range": "ডায়াবেটিসের মাত্রা",
        "hypoglycemia": "রক্তে শর্করা কম",
        "hypertension_stage1": "উচ্চ রক্তচাপ, ধাপ ১",
        "hypertension_stage2": "উচ্চ রক্তচাপ, ধাপ ২",
        "hypertensive_crisis": "বিপজ্জনকভাবে উচ্চ রক্তচাপ",
        "mild_anemia": "মৃদু রক্তস্বল্পতা",
        "moderate_anemia": "মাঝারি রক্তস্বল্পতা",
        "severe_anemia": "তীব্র রক্তস্বল্পতা",
        "mildly_decreased": "তরুণ বয়সের তুলনায় সামান্য কম",
        "ckd_g3a": "কিডনির কার্যক্ষমতা মাঝারি কম (ধাপ ৩ক)",
        "ckd_g3b": "কিডনির কার্যক্ষমতা কম (ধাপ ৩খ)",
        "ckd_g4": "কিডনির কার্যক্ষমতা অনেক কম (ধাপ ৪)",
        "kidney_failure": "কিডনি বিকলের মাত্রা (ধাপ ৫)",
        "hyperkalemia": "পটাশিয়াম বেশি",
        "hyperkalemia_over_5_5": "পটাশিয়াম বেশি, ৫.৫-এর উপরে",
        "desirable": "কাম্য",
        "optimal": "সর্বোত্তম",
        "near_optimal": "প্রায় সর্বোত্তম",
        "borderline_high": "সীমারেখায় বেশি",
        "high_total_cholesterol": "বেশি",
        "high_ldl": "বেশি",
        "very_high_ldl": "অনেক বেশি",
        "low_hdl": "কম",
        "high_hdl": "বেশি (উপকারী)",
        "high_triglycerides": "বেশি",
        "very_high_triglycerides": "অনেক বেশি",
    },
}

_CONDITIONS = {
    "en": {"diabetes": "diabetes", "hypertension": "high blood pressure", "anemia": "anaemia",
           "high_cholesterol": "high cholesterol",
           "pregnancy": "pregnancy", "chronic_kidney_disease": "kidney disease",
           "hyperkalemia": "high blood potassium",
           "knee_osteoarthritis": "knee osteoarthritis"},
    "bn": {"diabetes": "ডায়াবেটিস", "hypertension": "উচ্চ রক্তচাপ", "anemia": "রক্তস্বল্পতা",
           "high_cholesterol": "উচ্চ কোলেস্টেরল",
           "pregnancy": "গর্ভাবস্থা", "chronic_kidney_disease": "কিডনি রোগ",
           "hyperkalemia": "রক্তে পটাশিয়াম বেশি",
           "knee_osteoarthritis": "হাঁটুর অস্টিওআর্থ্রাইটিস"},
}

_BMI_CATEGORIES = {
    "bn": {"underweight": "কম ওজন", "normal": "স্বাভাবিক ওজন", "overweight": "অতিরিক্ত ওজন",
           "obese": "স্থূলতা"},
}


def _term(table: dict, lang: str, key: str) -> str:
    """Look a key up in a bilingual table, falling back to English and then to
    a de-underscored version of the key itself, so an engine value we have not
    translated yet still reads as words rather than a raw identifier."""
    for candidate in (lang, "en"):
        text = table.get(candidate, {}).get(key)
        if text:
            return text
    return key.replace("_", " ")

_MEAL_NAMES = {
    "en": {"breakfast": "Breakfast", "lunch": "Lunch", "dinner": "Dinner", "snack": "Snack"},
    "bn": {"breakfast": "সকালের নাস্তা", "lunch": "দুপুরের খাবার", "dinner": "রাতের খাবার", "snack": "হালকা নাস্তা"},
}

_WEEKDAY_NAMES = {
    "en": {"saturday": "Saturday", "sunday": "Sunday", "monday": "Monday", "tuesday": "Tuesday",
           "wednesday": "Wednesday", "thursday": "Thursday", "friday": "Friday"},
    "bn": {"saturday": "শনিবার", "sunday": "রবিবার", "monday": "সোমবার", "tuesday": "মঙ্গলবার",
           "wednesday": "বুধবার", "thursday": "বৃহস্পতিবার", "friday": "শুক্রবার"},
}

# recipe dataset vocabularies (data/recipe/schema.md); English is the source
_RECIPE_CATEGORIES = {
    "bn": {
        "Vegetable": "সবজি", "Fish": "মাছ", "Meat": "মাংস", "Bhorta": "ভর্তা",
        "Rice & Grain": "ভাত ও শস্য", "Bread & Pitha": "রুটি ও পিঠা",
        "Leafy Green": "শাক", "Sweet": "মিষ্টি", "Dal": "ডাল", "Snack": "নাস্তা",
        "Egg": "ডিম", "Beverage": "পানীয়", "Salad & Chutney": "সালাদ ও চাটনি",
    },
}
_FREQUENCY_TIERS = {
    "en": {
        "Daily staple": "an everyday staple", "Near-daily": "cooked almost daily",
        "Very frequent": "cooked most days", "Frequent": "cooked a few times a week",
        "Weekly": "cooked about weekly", "Regular": "cooked a few times a month",
        "Occasional": "cooked occasionally", "Festive/seasonal": "a festive or seasonal dish",
        "Rare/special": "a special-occasion dish",
    },
    "bn": {
        "Daily staple": "প্রতিদিনের প্রধান খাবার", "Near-daily": "প্রায় প্রতিদিন রান্না হয়",
        "Very frequent": "সপ্তাহের বেশিরভাগ দিন রান্না হয়",
        "Frequent": "সপ্তাহে কয়েকবার রান্না হয়", "Weekly": "সপ্তাহে প্রায় একবার রান্না হয়",
        "Regular": "মাসে কয়েকবার রান্না হয়", "Occasional": "মাঝে মাঝে রান্না হয়",
        "Festive/seasonal": "উৎসব বা মৌসুমি রান্না", "Rare/special": "বিশেষ উপলক্ষের রান্না",
    },
}
_TOP_FOODS_IN_REPORT = 8
_TOP_RECIPES_IN_REPORT = 6


def _exercise_lines(lines: list[str], t: dict, lang: str, exercises: list[dict],
                    name_key: str) -> None:
    """One line per exercise with its dose, then what the patient should do
    differently: the easier version at 65 and over or with an injury it is
    rated "modify" for (engine 0.16.0, with a line to stay pain-free), and
    the exercise dataset's note for each of their conditions it is rated
    "modify" for. The dataset's text is English; the Bangla report uses the
    project's Bangla for it where the plan carries one (engine 0.17.0), the
    English where not (an exercise planned before engine 0.12.0 has only a
    name)."""
    def say(item: dict, key: str) -> str:
        return (item.get(f"{key}_bn") if lang == "bn" else None) or item.get(key) or ""

    for ex in exercises:
        label = ex.get(name_key) or ex["name_en"]
        dose = say(ex, "dose")
        lines.append(f"  - {label}" + (f": {dose}" if dose else ""))
        if ex.get("use_easier_version") and ex.get("easier_version"):
            lines.append("    - " + t["easier"].format(text=say(ex, "easier_version")))
        if ex.get("injury_modify"):
            lines.append("    - " + t["with_injury"].format(
                regions=", ".join(injury_label(r, lang) for r in ex["injury_modify"])))
        for note in ex.get("condition_notes") or []:
            if note.get("modify"):
                lines.append("    - " + t["with_condition"].format(
                    condition=_term(_CONDITIONS, lang, note["condition"]), note=say(note, "note")))


def template_report(patient_name: str, result: dict, lang: str = "en",
                    comment: str = "") -> str:
    t = _LABELS.get(lang, _LABELS["en"])
    meal_names = _MEAL_NAMES.get(lang, _MEAL_NAMES["en"])
    name_key = "name_bn" if lang == "bn" else "name_en"

    lines = [t["greeting"].format(name=patient_name), "", t["intro"], ""]

    lines.append(f"## {t['findings']}")
    anthro = result.get("anthropometrics", {})
    if anthro:
        lines.append("- " + t["bmi"].format(
            bmi=anthro.get("bmi"),
            category=_term(_BMI_CATEGORIES, lang, anthro.get("bmi_category") or "")))
    flags = result.get("risk_flags", [])
    abnormal = [f for f in flags if f.get("risk") != "none"]
    if abnormal:
        for f in abnormal:
            name = _term(_BIOMARKERS, lang, f["biomarker"])
            status = _term(_RISK_LABELS, lang, f["label"])
            lines.append(f"- {name}: {f['value']} {f['unit']} — {status}")
    else:
        lines.append("- " + t["no_flags"])
    conditions = result.get("conditions") or []
    if conditions:
        lines.append("- " + t["conditions"].format(
            items=", ".join(_term(_CONDITIONS, lang, c) for c in conditions)))
    injuries = result.get("injuries") or []
    if injuries:
        lines.append("- " + t["injuries"].format(
            items=", ".join(injury_label(r, lang) for r in injuries)))
    lines.append("")

    rationales = result.get("nutrition", {}).get("rationales") or {}
    # engine 0.7.0 onwards: each finding in the patient's words and language;
    # older assessments carry only the rules file's wording for the physician
    in_patient_words = result.get("nutrition", {}).get("patient_rationales") or {}
    if rationales:
        lines.append(f"## {t['why']}")
        for finding, why in rationales.items():
            said = (in_patient_words.get(finding) or {}).get(lang)
            lines.append(f"- {said}" if said else f"- {_term(_CONDITIONS, lang, finding)}: {why}")
        lines.append("")

    meal_plan = result.get("nutrition", {}).get("meal_plan", {})
    target = meal_plan.get("target_kcal", anthro.get("target_kcal", ""))

    def meal_lines(meals: dict, indent: str) -> None:
        for meal, items in meals.items():
            item_text = ", ".join(
                f"{item.get(name_key) or item['name_en']} ({item['qty_g']} g)" for item in items
            )
            lines.append(f"{indent}- {meal_names.get(meal, meal)}: {item_text}")

    def salt_line(day: dict, indent: str) -> None:
        # engine 0.6.0 onwards: the cooking salt that keeps the day under the
        # sodium limit, which can be less than the recipes as written use. The
        # plan has it in grams; the patient reads a teaspoon measure
        if day.get("salt_g") is None:
            return
        percent = cut_percent(day) if day["salt_g"] > 0 else 0
        lines.append(f"{indent}- " + t["salt_less" if percent else "salt"].format(
            spoons=teaspoons(day["salt_g"], lang), percent=percent))

    totals = meal_plan.get("totals") or {}
    if meal_plan.get("days"):
        # engine 0.4.0 onwards: a week, Saturday to Friday
        weekdays = _WEEKDAY_NAMES.get(lang, _WEEKDAY_NAMES["en"])
        lines.append(f"## {t['diet_week'].format(kcal=target)}")
        for day in meal_plan["days"]:
            lines.append(f"- {weekdays.get(day.get('weekday'), day.get('day'))}")
            meal_lines(day.get("meals") or {}, "  ")
            salt_line(day, "  ")
        if totals.get("kcal"):
            lines.append("- " + t["diet_week_total"].format(kcal=round(totals["kcal"])))
    else:
        lines.append(f"## {t['diet'].format(kcal=target)}")
        meal_lines(meal_plan.get("meals") or {}, "")
        salt_line(meal_plan, "")
        if totals.get("kcal"):
            lines.append("- " + t["diet_total"].format(kcal=round(totals["kcal"])))
    if meal_plan.get("salt_g") is not None:
        lines.append("- " + t["salt_note"])
        lines.append("- " + t["salt_measure"].format(g=grams_per_teaspoon()))
    lines.append("")

    nutrition = result.get("nutrition", {})
    top_foods = (nutrition.get("top_foods") or [])[:_TOP_FOODS_IN_REPORT]
    if top_foods:
        lines.append(f"## {t['foods']}")
        lines.append("- " + ", ".join(f.get(name_key) or f["name_en"] for f in top_foods))
        lines.append("")

    top_recipes = (nutrition.get("top_recipes") or [])[:_TOP_RECIPES_IN_REPORT]
    if top_recipes:
        lines.append(f"## {t['recipes']}")
        for recipe in top_recipes:
            category = recipe.get("category") or ""
            tier = recipe.get("frequency_tier") or ""
            lines.append("- " + t["recipe_line"].format(
                name=recipe.get(name_key) or recipe["name_en"],
                category=_term(_RECIPE_CATEGORIES, lang, category) if category else "",
                grams=round(recipe.get("serving_size_g") or 0),
                kcal=round(recipe.get("per_serving_kcal") or 0),
                tier=_term(_FREQUENCY_TIERS, lang, tier) if tier else "",
            ))
        lines.append("")

    plan = result.get("exercise_plan", {})
    lines.append(f"## {t['exercise']}")
    if plan.get("time"):
        hr_lo, hr_hi = plan["intensity"]["target_hr_bpm"]
        lines.append("- " + t["aerobic"].format(
            min=plan["time"]["aerobic_min_per_session"],
            days=plan["frequency"]["aerobic_days"],
            lo=hr_lo, hi=hr_hi,
        ))
        _exercise_lines(lines, t, lang, plan.get("type", {}).get("aerobic", []), name_key)
        groups = [("strength", "strength_days"), ("flexibility", "flexibility_days"),
                  ("balance", "balance_days")]
        for group, days_key in groups:
            if days_key not in plan["frequency"]:
                continue  # balance is planned from 65
            lines.append("- " + t[group].format(days=plan["frequency"][days_key]))
            _exercise_lines(lines, t, lang, plan.get("type", {}).get(group, []), name_key)
        if plan.get("progression"):
            lines.append("- " + t["progression"].format(text=plan["progression"]))
    lines.append("")

    exclusions = result.get("exclusions") or {}
    if exclusions.get("food_tags") or exclusions.get("exercise_tags"):
        lines.append(t["safety"])
        lines.append("")
    if comment.strip():
        lines.append(t["comment"].format(comment=comment.strip()))
        lines.append("")
    lines.append(t["closing"])
    return "\n".join(lines)
