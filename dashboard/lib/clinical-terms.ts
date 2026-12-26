import type { MealItem, PlanSalt } from "@/lib/api";
import type { Lang } from "@/lib/use-lang";

/* Patient-facing wording for engine identifiers. Display vocabulary only -
 * it mirrors the tables in src/api/report_template.py so the screens and the
 * written report use the same words. No thresholds or clinical logic belong
 * here; the engine decides every level and label. */

const BIOMARKERS: Record<Lang, Record<string, string>> = {
  en: {
    fasting_glucose: "Fasting blood glucose",
    systolic_bp: "Blood pressure, upper",
    diastolic_bp: "Blood pressure, lower",
    hemoglobin: "Haemoglobin",
    hba1c: "HbA1c (average blood sugar)",
    creatinine: "Serum creatinine",
    egfr: "Kidney function (eGFR)",
    potassium: "Blood potassium",
    total_cholesterol: "Total cholesterol",
    ldl_cholesterol: "LDL cholesterol",
    hdl_cholesterol: "HDL cholesterol",
    triglycerides: "Triglycerides",
  },
  bn: {
    fasting_glucose: "খালি পেটে রক্তে গ্লুকোজ",
    systolic_bp: "রক্তচাপ (উপরের)",
    diastolic_bp: "রক্তচাপ (নিচের)",
    hemoglobin: "হিমোগ্লোবিন",
    hba1c: "এইচবিএওয়ানসি (গড় রক্তে শর্করা)",
    creatinine: "সিরাম ক্রিয়েটিনিন",
    egfr: "কিডনির কার্যক্ষমতা (ইজিএফআর)",
    potassium: "রক্তে পটাশিয়াম",
    total_cholesterol: "মোট কোলেস্টেরল",
    ldl_cholesterol: "এলডিএল কোলেস্টেরল",
    hdl_cholesterol: "এইচডিএল কোলেস্টেরল",
    triglycerides: "ট্রাইগ্লিসারাইড",
  },
};

const FINDINGS: Record<Lang, Record<string, string>> = {
  en: {
    normal: "Normal",
    elevated: "Slightly raised",
    prediabetes: "Pre-diabetes range",
    diabetes_range: "Diabetes range",
    hypoglycemia: "Low blood sugar",
    hypertension_stage1: "High blood pressure, stage 1",
    hypertension_stage2: "High blood pressure, stage 2",
    hypertensive_crisis: "Dangerously high blood pressure",
    mild_anemia: "Mild anaemia",
    moderate_anemia: "Moderate anaemia",
    severe_anemia: "Severe anaemia",
    mildly_decreased: "Mildly lower than a young adult's",
    ckd_g3a: "Kidney function moderately reduced (stage 3a)",
    ckd_g3b: "Kidney function reduced (stage 3b)",
    ckd_g4: "Kidney function severely reduced (stage 4)",
    kidney_failure: "Kidney failure range (stage 5)",
    hyperkalemia: "High potassium",
    hyperkalemia_over_5_5: "High potassium, above 5.5",
    desirable: "Desirable",
    optimal: "Optimal",
    near_optimal: "Near optimal",
    borderline_high: "Borderline high",
    high_total_cholesterol: "High",
    high_ldl: "High",
    very_high_ldl: "Very high",
    low_hdl: "Low",
    high_hdl: "High (protective)",
    high_triglycerides: "High",
    very_high_triglycerides: "Very high",
  },
  bn: {
    normal: "স্বাভাবিক",
    elevated: "কিছুটা বেশি",
    prediabetes: "প্রি-ডায়াবেটিসের মাত্রা",
    diabetes_range: "ডায়াবেটিসের মাত্রা",
    hypoglycemia: "রক্তে শর্করা কম",
    hypertension_stage1: "উচ্চ রক্তচাপ, ধাপ ১",
    hypertension_stage2: "উচ্চ রক্তচাপ, ধাপ ২",
    hypertensive_crisis: "বিপজ্জনকভাবে উচ্চ রক্তচাপ",
    mild_anemia: "মৃদু রক্তস্বল্পতা",
    moderate_anemia: "মাঝারি রক্তস্বল্পতা",
    severe_anemia: "তীব্র রক্তস্বল্পতা",
    mildly_decreased: "তরুণ বয়সের তুলনায় সামান্য কম",
    ckd_g3a: "কিডনির কার্যক্ষমতা মাঝারি কম (ধাপ ৩ক)",
    ckd_g3b: "কিডনির কার্যক্ষমতা কম (ধাপ ৩খ)",
    ckd_g4: "কিডনির কার্যক্ষমতা অনেক কম (ধাপ ৪)",
    kidney_failure: "কিডনি বিকলের মাত্রা (ধাপ ৫)",
    hyperkalemia: "পটাশিয়াম বেশি",
    hyperkalemia_over_5_5: "পটাশিয়াম বেশি, ৫.৫-এর উপরে",
    desirable: "কাম্য",
    optimal: "সর্বোত্তম",
    near_optimal: "প্রায় সর্বোত্তম",
    borderline_high: "সীমারেখায় বেশি",
    high_total_cholesterol: "বেশি",
    high_ldl: "বেশি",
    very_high_ldl: "অনেক বেশি",
    low_hdl: "কম",
    high_hdl: "বেশি (উপকারী)",
    high_triglycerides: "বেশি",
    very_high_triglycerides: "অনেক বেশি",
  },
};

const CONDITIONS: Record<Lang, Record<string, string>> = {
  en: {
    diabetes: "Diabetes",
    hypertension: "High blood pressure",
    high_cholesterol: "High cholesterol",
    anemia: "Anaemia",
    pregnancy: "Pregnancy",
    chronic_kidney_disease: "Kidney disease",
    hyperkalemia: "High blood potassium",
    knee_osteoarthritis: "Knee osteoarthritis",
  },
  bn: {
    diabetes: "ডায়াবেটিস",
    hypertension: "উচ্চ রক্তচাপ",
    high_cholesterol: "উচ্চ কোলেস্টেরল",
    anemia: "রক্তস্বল্পতা",
    pregnancy: "গর্ভাবস্থা",
    chronic_kidney_disease: "কিডনি রোগ",
    hyperkalemia: "রক্তে পটাশিয়াম বেশি",
    knee_osteoarthritis: "হাঁটুর অস্টিওআর্থ্রাইটিস",
  },
};

/* Body regions an injury is recorded at: data/reference/contraindications.yaml
 * `injuries` (tests/test_contraindication.py keeps the keys in step). */
const INJURIES: Record<Lang, Record<string, string>> = {
  en: {
    neck: "Neck",
    shoulder: "Shoulder",
    chest: "Chest",
    upperarm_elbow: "Upper arm or elbow",
    forearm_wrist_hand: "Forearm, wrist or hand",
    upper_back: "Upper back",
    lower_back: "Lower back",
    waist_core: "Waist or abdomen",
    hip: "Hip",
    knee: "Knee",
    ankle: "Ankle",
    foot: "Foot",
  },
  bn: {
    neck: "ঘাড়",
    shoulder: "কাঁধ",
    chest: "বুক",
    upperarm_elbow: "বাহু বা কনুই",
    forearm_wrist_hand: "কনুইয়ের নিচের হাত, কবজি বা আঙুল",
    upper_back: "পিঠের উপরের অংশ",
    lower_back: "কোমর বা পিঠের নিচের অংশ",
    waist_core: "পেট ও কোমরের চারপাশ",
    hip: "নিতম্ব বা হিপ জয়েন্ট",
    knee: "হাঁটু",
    ankle: "গোড়ালি",
    foot: "পায়ের পাতা",
  },
};

/* The engine's body mass index categories (src/clinical/bmi.py). */
const BMI_CATEGORIES: Record<Lang, Record<string, string>> = {
  en: { underweight: "Underweight", normal: "Normal", overweight: "Overweight", obese: "Obese" },
  bn: { underweight: "কম ওজন", normal: "স্বাভাবিক ওজন", overweight: "অতিরিক্ত ওজন", obese: "স্থূলতা" },
};

/* The nutrients with a daily target (data/reference/rdi_values.yaml), by the
 * engine's column name; nutrient-coverage.test.ts keeps the keys in step. */
const NUTRIENTS: Record<Lang, Record<string, string>> = {
  en: {
    protein_g: "Protein",
    fiber_g: "Fibre",
    iron_mg: "Iron",
    calcium_mg: "Calcium",
    zinc_mg: "Zinc",
    potassium_mg: "Potassium",
    folate_ug: "Folate",
    vit_a_ug: "Vitamin A",
    vit_c_mg: "Vitamin C",
  },
  bn: {
    protein_g: "প্রোটিন",
    fiber_g: "আঁশ",
    iron_mg: "আয়রন",
    calcium_mg: "ক্যালসিয়াম",
    zinc_mg: "জিংক",
    potassium_mg: "পটাশিয়াম",
    folate_ug: "ফোলেট",
    vit_a_ug: "ভিটামিন এ",
    vit_c_mg: "ভিটামিন সি",
  },
};

const RISK_LEVELS: Record<Lang, Record<string, string>> = {
  en: {
    none: "Normal",
    low: "Slightly outside the normal range",
    moderate: "Needs attention",
    high: "High",
    critical: "Needs prompt medical attention",
  },
  bn: {
    none: "স্বাভাবিক",
    low: "স্বাভাবিকের সামান্য বাইরে",
    moderate: "মনোযোগ প্রয়োজন",
    high: "বেশি",
    critical: "দ্রুত চিকিৎসা প্রয়োজন",
  },
};

const MEALS: Record<Lang, Record<string, string>> = {
  en: { breakfast: "Breakfast", lunch: "Lunch", dinner: "Dinner", snack: "Snack" },
  bn: { breakfast: "সকালের নাস্তা", lunch: "দুপুরের খাবার", dinner: "রাতের খাবার", snack: "হালকা নাস্তা" },
};

/** Falls back to English, then to the identifier as words, so an engine
 * value we have not translated yet still reads as language. */
function term(table: Record<Lang, Record<string, string>>, lang: Lang, key: string) {
  const text = table[lang][key] ?? table.en[key] ?? key.replace(/_/g, " ");
  return text.charAt(0).toUpperCase() + text.slice(1);
}

export const biomarkerName = (key: string, lang: Lang = "en") => term(BIOMARKERS, lang, key);
export const findingName = (label: string, lang: Lang = "en") => term(FINDINGS, lang, label);
export const conditionName = (key: string, lang: Lang = "en") => term(CONDITIONS, lang, key);
export const injuryName = (key: string, lang: Lang = "en") => term(INJURIES, lang, key);
export const bmiCategoryName = (key: string, lang: Lang = "en") => term(BMI_CATEGORIES, lang, key);
export const nutrientName = (key: string, lang: Lang = "en") => term(NUTRIENTS, lang, key);
export const riskWords = (risk: string, lang: Lang = "en") => term(RISK_LEVELS, lang, risk);
export const mealName = (key: string, lang: Lang = "en") => term(MEALS, lang, key);

export const MEAL_ORDER = ["breakfast", "lunch", "dinner", "snack"] as const;

/* Weekly plans run Saturday to Friday, the Bangladeshi week (engine 0.4.0). */
const WEEKDAYS: Record<Lang, Record<string, string>> = {
  en: {
    saturday: "Saturday", sunday: "Sunday", monday: "Monday", tuesday: "Tuesday",
    wednesday: "Wednesday", thursday: "Thursday", friday: "Friday",
  },
  bn: {
    saturday: "শনিবার", sunday: "রবিবার", monday: "সোমবার", tuesday: "মঙ্গলবার",
    wednesday: "বুধবার", thursday: "বৃহস্পতিবার", friday: "শুক্রবার",
  },
};

const WEEKDAYS_SHORT: Record<Lang, Record<string, string>> = {
  en: {
    saturday: "Sat", sunday: "Sun", monday: "Mon", tuesday: "Tue",
    wednesday: "Wed", thursday: "Thu", friday: "Fri",
  },
  bn: {
    saturday: "শনি", sunday: "রবি", monday: "সোম", tuesday: "মঙ্গল",
    wednesday: "বুধ", thursday: "বৃহঃ", friday: "শুক্র",
  },
};

export const weekdayName = (key: string, lang: Lang = "en", short = false) =>
  term(short ? WEEKDAYS_SHORT : WEEKDAYS, lang, key);

/** Today's weekday key; Date.getDay() counts from Sunday = 0. */
const JS_DAY_KEYS = ["sunday", "monday", "tuesday", "wednesday", "thursday", "friday", "saturday"];
export const todayWeekday = () => JS_DAY_KEYS[new Date().getDay()];

/** Whether an assessment was built by engine `minimum` or later. Compared
 * number by number: as text, "0.10.0" sorts before "0.3.0". */
export function engineAtLeast(version: string | undefined, minimum: string): boolean {
  const numbers = (v: string) => v.split(".").map((part) => Number.parseInt(part, 10) || 0);
  const have = numbers(version ?? "");
  const need = numbers(minimum);
  for (let i = 0; i < Math.max(have.length, need.length); i++) {
    const difference = (have[i] ?? 0) - (need[i] ?? 0);
    if (difference !== 0) return difference > 0;
  }
  return true;
}

/** One day of a plan, whatever the plan's age: a week plan's day, or the
 * single "every day" plan of an assessment made before engine 0.4.0. */
export interface PlanDayView extends PlanSalt {
  day: number;
  /** absent for a one-day plan, which applies to every day */
  weekday?: string;
  meals: Record<string, MealItem[]>;
  totals?: Record<string, number>;
}

export function planDays(plan: ({
  days?: PlanDayView[];
  meals?: Record<string, MealItem[]>;
  totals?: Record<string, number>;
} & PlanSalt) | undefined): PlanDayView[] {
  if (!plan) return [];
  if (plan.days?.length) return plan.days;
  return plan.meals
    ? [{ day: 1, meals: plan.meals, totals: plan.totals, salt_g: plan.salt_g, recipe_salt_g: plan.recipe_salt_g }]
    : [];
}

/** How much less cooking salt a day takes than its recipes list, in percent;
 * 0 when the day is cooked as written, or carries no salt figures (plans
 * from before engine 0.6.0). */
export function saltCutPercent(day: PlanSalt): number {
  if (day.salt_g == null || !day.recipe_salt_g || day.salt_g >= day.recipe_salt_g) return 0;
  return Math.round((1 - day.salt_g / day.recipe_salt_g) * 100);
}

/** Which day to open on: today, if the plan has a day for it. */
export function todayIndex(days: PlanDayView[]): number {
  const today = todayWeekday();
  const index = days.findIndex((d) => d.weekday === today);
  return index >= 0 ? index : 0;
}

/** Mirrors src.diet.food_db.display_name: a food-table row as a person says
 * it ("Guava, green, raw" -> "Guava, green"). The engine names plan foods
 * this way; the editor's catalogue keeps the full table names. */
export function foodDisplayName(name: string): string {
  const kept = name
    .replace(/\s*\([^)]*\)/g, "")
    .split(",")
    .map((part) => part.trim())
    .filter((part) => part && part.toLowerCase() !== "raw");
  return kept.length ? kept.join(", ") : name;
}

/** A plan line's identity: dishes carry a recipe_id, single foods a food_id. */
export const mealItemKey = (item: { recipe_id?: string; food_id?: string }) =>
  item.recipe_id ?? item.food_id ?? "";

const FRACTIONS: Record<number, string> = { 0.25: "¼", 0.5: "½", 0.75: "¾" };

/** 1.5 -> "1½", 0.75 -> "¾"; other values to one decimal place. Bangla gets
 * Bangla digits, the fraction signs are shared. */
function servingAmount(servings: number, lang: Lang): string {
  const whole = Math.floor(servings + 1e-9);
  const rest = Math.round((servings - whole) * 100) / 100;
  const digits = (n: number) => n.toLocaleString(lang === "bn" ? "bn-BD" : "en");
  if (rest === 0) return digits(whole);
  if (FRACTIONS[rest]) return `${whole > 0 ? digits(whole) : ""}${FRACTIONS[rest]}`;
  return servings.toLocaleString(lang === "bn" ? "bn-BD" : "en", { maximumFractionDigits: 1 });
}

/** How much of a plan line to eat: a dish in household servings with its
 * weight ("1½ servings, 365 g"), a single food by weight ("130 g"). */
export function portionText(
  item: { servings?: number; qty_g: number; recipe_id?: string },
  lang: Lang = "en"
): string {
  const grams = lang === "bn" ? `${Math.round(item.qty_g).toLocaleString("bn-BD")} গ্রাম` : `${Math.round(item.qty_g)} g`;
  if (!item.recipe_id || item.servings == null) return grams;
  const amount = servingAmount(item.servings, lang);
  const unit = lang === "bn" ? "পরিবেশন" : item.servings > 1 ? "servings" : "serving";
  return `${amount} ${unit}, ${grams}`;
}

/** Food and exercise names in the reader's language, English as fallback. */
export const localName = (item: { name_en: string; name_bn?: string }, lang: Lang) =>
  (lang === "bn" && item.name_bn) || item.name_en;

/** The exercise prescription's groups in plan order. Balance training is
 * planned from 65 (engine 0.12.0), so a plan lists it only when its
 * frequency has balance days. */
export const EXERCISE_GROUPS = ["aerobic", "strength", "flexibility", "balance"] as const;
export type ExerciseGroup = (typeof EXERCISE_GROUPS)[number];

type PlanFrequency = {
  aerobic_days: number;
  strength_days: number;
  flexibility_days: number;
  balance_days?: number;
};

export function planGroups(frequency: PlanFrequency): ExerciseGroup[] {
  return EXERCISE_GROUPS.filter((g) => g !== "balance" || frequency.balance_days != null);
}

/** Days a week for one group of the prescription. */
export function groupDays(frequency: PlanFrequency, group: ExerciseGroup): number {
  return {
    aerobic: frequency.aerobic_days,
    strength: frequency.strength_days,
    flexibility: frequency.flexibility_days,
    balance: frequency.balance_days ?? 0,
  }[group];
}

/** Whether an exercise needs anything beyond the body. Plans before engine
 * 0.12.0 say "none", later ones "none (bodyweight)". */
export const needsEquipment = (equipment: string) => !/^none\b/.test(equipment);

const EQUIPMENT_BN: Record<string, string> = {
  chair: "চেয়ার",
  wall: "দেয়াল",
  mat: "মাদুর",
  table: "টেবিল",
  towel: "তোয়ালে",
  "rolled towel": "গোল করে পাকানো তোয়ালে",
  "water bottle": "পানির বোতল",
  "water bottles": "পানির বোতল",
  step: "সিঁড়ির ধাপ",
  pillow: "বালিশ",
  ball: "বল",
  stick: "লাঠি",
  "resistance band": "রেজিস্ট্যান্স ব্যান্ড",
  dumbbells: "ডাম্বেল",
  bicycle: "সাইকেল",
};

/** "household item (water bottle)" reads as "water bottle" ("পানির বোতল"). */
export const equipmentName = (equipment: string, lang: Lang = "en") => {
  const name = equipment.replace(/^household item \((.*)\)$/, "$1");
  return (lang === "bn" && EQUIPMENT_BN[name]) || name;
};

const EXERCISE_TAGS: Record<string, string> = {
  avoid_pregnancy: "rated avoid in pregnancy",
  avoid_hypertension: "rated avoid with high blood pressure",
  avoid_diabetes: "rated avoid with diabetes",
  avoid_anemia: "rated avoid with anaemia",
  avoid_knee_osteoarthritis: "rated avoid with knee osteoarthritis",
  supine_position: "done lying on the back",
  not_for_older_adults: "not for 65 and over",
  female_only: "for women only",
  male_only: "for men only",
};

/** An exercise exclusion tag as the review screen says it (staff, English). */
export const exerciseTagName = (tag: string) => EXERCISE_TAGS[tag] ?? tag.replace(/_/g, " ");

/* Why a condition leaves a food out: the food tags each condition excludes
 * (data/reference/contraindications.yaml), in the patient's words. */
const AVOID_REASONS: Record<Lang, Record<string, string>> = {
  en: {
    high_sodium: "high in salt",
    high_sugar: "high in sugar",
    solid_fat: "solid cooking fat",
    liver: "liver",
    high_mercury: "high-mercury fish",
    alcohol: "alcohol",
    high_potassium: "rich in potassium",
  },
  bn: {
    high_sodium: "বেশি লবণ",
    high_sugar: "বেশি চিনি",
    solid_fat: "জমাট রান্নার চর্বি",
    liver: "কলিজা",
    high_mercury: "বেশি পারদযুক্ত মাছ",
    alcohol: "অ্যালকোহল",
    high_potassium: "বেশি পটাশিয়াম",
  },
};
export const avoidReasonName = (tag: string, lang: Lang = "en") =>
  AVOID_REASONS[lang][tag] ?? AVOID_REASONS.en[tag] ?? tag.replace(/_/g, " ");

/** Dates as people say them ("30 Aug 2026"), not as 8/30/2026, which reads
 * as 8 March to most of the app's users. */
export function formatDate(value: string | Date, lang: Lang = "en", withYear = true) {
  const d = typeof value === "string" ? new Date(value) : value;
  return d.toLocaleDateString(lang === "bn" ? "bn-BD" : "en-GB", {
    day: "numeric",
    month: "short",
    ...(withYear ? { year: "numeric" } : {}),
  });
}
