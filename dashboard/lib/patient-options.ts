/* What a patient record can hold, as the forms offer it. The keys mirror the
 * engine's reference files - conditions: data/reference/contraindications.yaml,
 * dietary restrictions: data/reference/dietary_restrictions.yaml, activity
 * levels: src/clinical/bmi.py - and tests/test_contraindication.py fails if a
 * key is added there and not here. Labels only; the rules stay in the engine. */

export interface Option {
  key: string;
  label: string;
  /** shown under the label where the choice needs explaining */
  hint?: string;
}

/** Diagnosed conditions a physician records. Pregnancy is its own field. */
export const CONDITION_OPTIONS: Option[] = [
  { key: "hypertension", label: "Hypertension" },
  { key: "diabetes", label: "Diabetes" },
  { key: "high_cholesterol", label: "High cholesterol" },
  { key: "anemia", label: "Anaemia" },
  { key: "chronic_kidney_disease", label: "Chronic kidney disease" },
  {
    key: "hyperkalemia",
    label: "High blood potassium",
    hint: "Now or in the past. With kidney disease, potassium-rich vegetables, fruit and dal leave the plan",
  },
  { key: "knee_osteoarthritis", label: "Knee osteoarthritis" },
];

/** The same conditions in the words a patient uses for them. */
export const CONDITION_OPTIONS_PLAIN: Option[] = [
  { key: "hypertension", label: "High blood pressure" },
  { key: "diabetes", label: "Diabetes" },
  { key: "high_cholesterol", label: "High cholesterol" },
  { key: "anemia", label: "Anaemia" },
  { key: "chronic_kidney_disease", label: "Kidney disease" },
  { key: "hyperkalemia", label: "High blood potassium (a doctor told me)" },
  { key: "knee_osteoarthritis", label: "Knee osteoarthritis" },
];

/** Body regions with a current injury or pain (engine 0.16.0): the exercise
 * gate leaves out what the exercise dataset rates "avoid" there
 * (data/reference/contraindications.yaml `injuries`; tests/test_contraindication.py
 * keeps the keys in step). */
export const INJURY_OPTIONS: Option[] = [
  { key: "neck", label: "Neck" },
  { key: "shoulder", label: "Shoulder" },
  { key: "chest", label: "Chest" },
  { key: "upperarm_elbow", label: "Upper arm or elbow" },
  { key: "forearm_wrist_hand", label: "Forearm, wrist or hand" },
  { key: "upper_back", label: "Upper back" },
  { key: "lower_back", label: "Lower back" },
  { key: "waist_core", label: "Waist or abdomen" },
  { key: "hip", label: "Hip" },
  { key: "knee", label: "Knee" },
  { key: "ankle", label: "Ankle" },
  { key: "foot", label: "Foot" },
];

/** What the patient does not eat, for faith, choice or allergy. */
export const DIETARY_RESTRICTION_OPTIONS: Option[] = [
  { key: "vegetarian", label: "Vegetarian", hint: "No meat or fish; eggs and dairy eaten" },
  { key: "vegan", label: "Vegan", hint: "No animal foods" },
  { key: "no_beef", label: "No beef" },
  { key: "no_pork", label: "No pork" },
  { key: "no_egg", label: "No eggs" },
  { key: "no_dairy", label: "No milk or dairy" },
  { key: "no_fish", label: "No fish" },
  { key: "no_shellfish", label: "No prawn, crab or shellfish" },
  { key: "no_nuts", label: "No nuts or peanuts" },
  { key: "no_gluten", label: "No wheat or gluten" },
];

/** A usual day, for the energy target. "" = not recorded: the engine then
 * assumes light activity and the report says it was assumed. */
export const ACTIVITY_OPTIONS: Option[] = [
  { key: "sedentary", label: "Sedentary", hint: "Mostly sitting; little walking" },
  { key: "light", label: "Light", hint: "On the feet part of the day; housework, short walks" },
  { key: "moderate", label: "Moderate", hint: "Walking or manual work most of the day" },
  { key: "active", label: "Active", hint: "Heavy manual work or daily sport" },
];

export const TRIMESTER_OPTIONS: Option[] = [
  { key: "1", label: "First (to week 13)" },
  { key: "2", label: "Second (weeks 14 to 27)" },
  { key: "3", label: "Third (week 28 on)" },
];

/** Signs and symptoms of cardiovascular, metabolic or renal disease, at
 * rest or during activity: the ACSM 2015 pre-exercise screening's list
 * (data/reference/exercise_screening.yaml; tests/test_lab_rules.py keeps the
 * keys in step). */
export const SYMPTOM_OPTIONS: Option[] = [
  { key: "chest_pain", label: "Pain or discomfort in the chest, neck, jaw or arms" },
  { key: "breathless", label: "Shortness of breath at rest or with mild exertion" },
  { key: "dizziness", label: "Dizziness or fainting" },
  { key: "orthopnoea", label: "Breathless lying flat, or waking at night breathless" },
  { key: "ankle_oedema", label: "Ankle swelling" },
  { key: "palpitations", label: "Palpitations or a racing heart" },
  { key: "claudication", label: "Leg pain on walking that stops with rest" },
  { key: "heart_murmur", label: "A known heart murmur" },
  { key: "unusual_fatigue", label: "Unusual tiredness or breathlessness with usual activities" },
];

/** The IDF-DAR 2021 Ramadan risk questions the record answers, each with its
 * answers (data/reference/ramadan_risk.yaml, Table 2 of the guideline);
 * HbA1c and eGFR are read from the visit. tests/test_lab_rules.py keeps the
 * keys in step. */
export const RAMADAN_QUESTIONS: { key: string; label: string; answers: Option[] }[] = [
  {
    key: "diabetes_type",
    label: "Diabetes type",
    answers: [
      { key: "type1", label: "Type 1" },
      { key: "type2", label: "Type 2" },
    ],
  },
  {
    key: "duration",
    label: "Years with diabetes",
    answers: [
      { key: "10_or_more", label: "10 years or more" },
      { key: "under_10", label: "Under 10 years" },
    ],
  },
  {
    key: "hypoglycaemia",
    label: "Hypoglycaemia",
    answers: [
      { key: "unawareness", label: "Hypoglycaemia unawareness" },
      { key: "recent_severe", label: "Recent severe hypoglycaemia" },
      { key: "multiple_weekly", label: "Several times a week" },
      { key: "under_weekly", label: "Less than once a week" },
      { key: "none", label: "None" },
    ],
  },
  {
    key: "treatment",
    label: "Treatment",
    answers: [
      { key: "multiple_daily_mixed_insulin", label: "Mixed insulin, several injections a day" },
      { key: "basal_bolus_or_pump", label: "Basal-bolus insulin or insulin pump" },
      { key: "once_daily_mixed_insulin", label: "Mixed insulin once a day" },
      { key: "basal_insulin", label: "Basal insulin" },
      { key: "glibenclamide", label: "Glibenclamide" },
      { key: "gliclazide_glimepiride_repaglinide", label: "Gliclazide, glimepiride or repaglinide" },
      { key: "other", label: "Other, no sulphonylurea or insulin" },
    ],
  },
  {
    key: "smbg",
    label: "Home blood glucose checks",
    answers: [
      { key: "not_conducted", label: "Needed but not done" },
      { key: "suboptimal", label: "Done, but less than needed" },
      { key: "as_indicated", label: "Done as advised" },
    ],
  },
  {
    key: "acute_complications",
    label: "Ketoacidosis or hyperosmolar state",
    answers: [
      { key: "last_3_months", label: "In the last 3 months" },
      { key: "last_6_months", label: "In the last 6 months" },
      { key: "last_12_months", label: "In the last 12 months" },
      { key: "none", label: "None" },
    ],
  },
  {
    key: "macrovascular",
    label: "Heart, brain or leg artery disease",
    answers: [
      { key: "unstable", label: "Unstable" },
      { key: "stable", label: "Stable" },
      { key: "none", label: "None" },
    ],
  },
  {
    key: "frailty",
    label: "Frailty and memory",
    answers: [
      { key: "impaired_or_frail", label: "Frail, or memory or thinking impaired" },
      { key: "over_70_no_support", label: "Over 70 with no help at home" },
      { key: "none", label: "None" },
    ],
  },
  {
    key: "physical_labour",
    label: "Physical labour",
    answers: [
      { key: "highly_intense", label: "Hard physical labour" },
      { key: "moderately_intense", label: "Moderate physical labour" },
      { key: "none", label: "None" },
    ],
  },
  {
    key: "previous_ramadan",
    label: "Last Ramadan",
    answers: [
      { key: "negative", label: "Went badly overall" },
      { key: "not_negative", label: "No problems" },
    ],
  },
  {
    key: "fasting_hours",
    label: "Length of the fast",
    answers: [
      { key: "16_or_more", label: "16 hours or more" },
      { key: "under_16", label: "Under 16 hours" },
    ],
  },
];

/** Pregnancy within its targets (asked only while pregnant). */
export const RAMADAN_PREGNANCY_ANSWERS: Option[] = [
  { key: "within_targets", label: "Within targets" },
  { key: "not_within_targets", label: "Not within targets" },
];

const label = (options: Option[], key: string) => options.find((o) => o.key === key)?.label ?? key.replace(/_/g, " ");

export const dietaryRestrictionLabel = (key: string) => label(DIETARY_RESTRICTION_OPTIONS, key);
export const activityLabel = (key: string | null | undefined) => (key ? label(ACTIVITY_OPTIONS, key) : "Not recorded");
