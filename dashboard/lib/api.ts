const API = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

export class ApiError extends Error {
  status: number;
  constructor(status: number, detail: string) {
    super(detail);
    this.status = status;
  }
}

// --- session storage ---------------------------------------------------------

export type Role = "admin" | "doctor" | "patient";

export interface User {
  id: number;
  /** a patient may have only a phone number; staff always have an email */
  email: string | null;
  /** +8801712345678 */
  phone?: string | null;
  name: string;
  role: Role;
  status: "active" | "pending" | "rejected";
  specialty: string;
  license_no: string;
  patient_id: number | null;
  created_at: string;
  /** signed in with a temporary password: the app asks for a new one first */
  must_change_password?: boolean;
}

/** What an account signs in with, for display. */
export const signInName = (user: Pick<User, "email" | "phone">) => user.email ?? user.phone ?? "";

/** "01712 345678" or "x@y.z" -> which field the API takes it as. */
export const asSignInFields = (text: string): { email?: string; phone?: string } =>
  text.includes("@") ? { email: text.trim() } : { phone: text.trim() };

export interface Session {
  token: string;
  user: User;
}

const SESSION_KEY = "hs_session";

export function loadSession(): Session | null {
  if (typeof window === "undefined") return null;
  try {
    return JSON.parse(localStorage.getItem(SESSION_KEY) ?? "null");
  } catch {
    return null;
  }
}

export function saveSession(session: Session) {
  localStorage.setItem(SESSION_KEY, JSON.stringify(session));
}

export function clearSession() {
  localStorage.removeItem(SESSION_KEY);
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const session = loadSession();
  const auth: Record<string, string> = session ? { Authorization: `Bearer ${session.token}` } : {};
  let res: Response;
  try {
    res = await fetch(`${API}${path}`, {
      ...init,
      headers:
        init?.body instanceof FormData
          ? { ...auth, ...init?.headers }
          : { "Content-Type": "application/json", ...auth, ...init?.headers },
    });
  } catch {
    throw new ApiError(0, "Cannot reach the API — is the backend running on " + API + "?");
  }
  if (!res.ok) {
    // expired/invalid session: drop it and return to the portal chooser
    if (res.status === 401 && session && !path.startsWith("/auth/")) {
      clearSession();
      window.location.href = "/login";
    }
    let detail = res.statusText;
    try {
      const body = await res.json();
      if (body.detail) detail = typeof body.detail === "string" ? body.detail : JSON.stringify(body.detail);
    } catch {
      /* keep statusText */
    }
    throw new ApiError(res.status, detail);
  }
  return res.json();
}

export interface Biomarkers {
  fasting_glucose?: number | null;
  systolic_bp?: number | null;
  diastolic_bp?: number | null;
  hemoglobin?: number | null;
  /** engine 0.15.0 onwards */
  hba1c?: number | null;
  creatinine?: number | null;
  egfr?: number | null;
  potassium?: number | null;
  total_cholesterol?: number | null;
  ldl_cholesterol?: number | null;
  hdl_cholesterol?: number | null;
  triglycerides?: number | null;
}

/** The ACSM 2015 pre-exercise screening as the record holds it (engine
 * 0.15.0); null for a question not asked. */
export interface ExerciseScreeningRecord {
  exercises_regularly: boolean | null;
  cardiovascular_disease: boolean | null;
  /** keys of data/reference/exercise_screening.yaml */
  symptoms: string[];
}

/** Whether the patient will fast in Ramadan, and the IDF-DAR 2021 answers
 * (keys of data/reference/ramadan_risk.yaml); HbA1c and eGFR come from the
 * visit (engine 0.15.0). */
export interface RamadanRecord {
  fasting: boolean;
  diabetes_type?: string | null;
  duration?: string | null;
  hypoglycaemia?: string | null;
  treatment?: string | null;
  smbg?: string | null;
  acute_complications?: string | null;
  macrovascular?: string | null;
  frailty?: string | null;
  physical_labour?: string | null;
  previous_ramadan?: string | null;
  fasting_hours?: string | null;
  pregnancy?: string | null;
}

export interface Patient {
  id: number;
  /** the doctor whose patient this is; null = not yet with a doctor */
  doctor_id: number | null;
  name: string;
  sex: "male" | "female";
  birth_year: number;
  height_cm: number;
  pregnant: boolean;
  /** 1-3 while pregnant; null when not pregnant or not recorded */
  pregnancy_trimester: number | null;
  conditions: string[];
  /** keys of the engine's dietary restrictions, e.g. "no_beef" */
  dietary_restrictions: string[];
  /** the single foods and dishes the patient does not eat, beyond those */
  excluded_foods: ExcludedFood[];
  fitness_level: string;
  /** sedentary | light | moderate | active; null = not recorded */
  activity_level: string | null;
  /** null = not asked (engine 0.15.0 onwards) */
  exercise_screening?: ExerciseScreeningRecord | null;
  ramadan?: RamadanRecord | null;
  /** body regions with a current injury or pain (engine 0.16.0 onwards) */
  injuries?: string[];
  notes: string;
  created_at: string;
}

/** A patient with no doctor yet, as a doctor sees them before taking them on. */
export interface UnassignedPatient {
  id: number;
  name: string;
  sex: "male" | "female";
  birth_year: number;
  created_at: string;
}

/** A food or dish a patient does not eat. A food stands for every form of it
 * in the food table, and takes every dish that uses it along. */
export interface ExcludedFood {
  /** a food-table or recipe id; the forms send it back with the name */
  id: string;
  kind: "food" | "recipe";
  name_en: string;
  name_bn: string;
}

/** Something the patient forms can exclude (GET /foods/catalogue). */
export interface ExcludableFood extends ExcludedFood {
  /** food group, or the dish's recipe category */
  food_group: string;
  /** table rows left out with the food: raw and boiled, each cultivar, and
   * every row named as a form of it */
  forms: number;
  /** dishes left out with it; 1 for a dish */
  dishes: number;
  /** the names of those rows, so a search finds the food by any of them */
  keywords: string;
}

/** A chosen food or dish as the forms send it: the id, with the name it was
 * shown under. After a food-table replacement an id can be another food; the
 * name lets the API tell an entry sent back unchanged from a fresh pick. */
export type ExcludedFoodPick = Pick<ExcludedFood, "id" | "name_en">;

/** A patient as the forms send one: excluded foods go by id and name. */
export type PatientIn = Omit<Patient, "id" | "doctor_id" | "created_at" | "excluded_foods"> & {
  excluded_foods: ExcludedFoodPick[];
};

/** A change to a patient's record: only the fields sent are changed. */
export type PatientUpdate = Partial<
  Pick<
    PatientIn,
    | "name"
    | "height_cm"
    | "pregnant"
    | "pregnancy_trimester"
    | "conditions"
    | "dietary_restrictions"
    | "excluded_foods"
    | "fitness_level"
    | "activity_level"
    | "exercise_screening"
    | "ramadan"
    | "injuries"
    | "notes"
  >
>;

export interface Visit {
  id: number;
  patient_id: number;
  weight_kg: number;
  biomarkers: Record<string, number>;
  /** a visit that rebuilt an approved plan on a newer engine: the visit its
   * values came from (engine 0.15.0 onwards) */
  reissue_of_visit_id?: number | null;
  created_at: string;
  /** from GET /patients/{id}/visits: where the visit's plan stands */
  assessment_status?: "pending" | "approved" | "rejected" | null;
  engine_version?: string | null;
  /** approved by an older engine, with no rebuild of it awaiting review */
  can_reissue?: boolean;
}

export interface RiskFlag {
  biomarker: string;
  value: number;
  unit: string;
  label: string;
  risk: "none" | "low" | "moderate" | "high" | "critical";
}

export interface RecommendedFood {
  food_id: string;
  name_en: string;
  name_bn: string;
  score: number;
  tags: string[];
  // present on assessments generated after kcal was added to the ranking
  food_group?: string;
  kcal_per_100g?: number;
}

/** A food or dish one of the patient's conditions rules out, with the
 * excluded tags it carries (high_sodium, high_sugar, solid_fat, liver...). */
export interface ConditionAvoidItem {
  food_id?: string;
  recipe_id?: string;
  name_en: string;
  name_bn: string;
  food_group?: string;
  category?: string;
  reasons: string[];
}

/** One condition's foods: what to eat for it (real sources of its
 * nutrients, the most often eaten first) and what its rule leaves out
 * (engine 0.13.0 onwards). */
export interface ConditionFoods {
  condition: string;
  nutrients: string[];
  eat: RecommendedFood[];
  avoid_tags: string[];
  avoid_foods: ConditionAvoidItem[];
  avoid_dishes: ConditionAvoidItem[];
  /** what to keep away from meals, told and not gated (tea for anaemia;
   * engine 0.15.0 onwards) */
  avoid_advice?: { en: string; bn: string };
}

/** One of today's tasks: a meal of today's plan, or an exercise group the
 * weekly schedule puts on today (src/api/daily_tasks.py). */
export interface DailyTask {
  key: string;
  kind: "meal" | "exercise";
  /** breakfast | lunch | dinner | snack, or aerobic | strength | flexibility | balance */
  group: string;
  items: (Pick<MealItem, "food_id" | "recipe_id" | "name_en" | "name_bn" | "qty_g" | "servings" | "kcal"> & {
    exercise_id?: string;
    dose?: string;
    dose_bn?: string;
    use_easier_version?: boolean;
    easier_version?: string;
    easier_version_bn?: string;
  })[];
  /** a meal's energy */
  kcal?: number;
  /** brisk activity: minutes for the session */
  minutes?: number | null;
  done: boolean;
}

export type DayStatus = "complete" | "partial" | "missed" | "today" | "none";

export interface TodayTasks {
  /** the clinic's calendar day, YYYY-MM-DD */
  date: string;
  weekday: string;
  plan: { visit_id: number; approved_at: string; approved_by: string } | null;
  tasks: DailyTask[];
  done: number;
  total: number;
  streak: { current: number; best: number };
  /** the last seven days, oldest first, today last */
  recent: { date: string; weekday: string; status: DayStatus }[];
}

/** What a patient's doctor sees of their task list (GET /patients/{id}/tasks). */
export interface PatientAdherence {
  /** the clinic's calendar day, YYYY-MM-DD */
  date: string;
  plan: { visit_id: number; approved_at: string; approved_by: string } | null;
  today: { done: number; total: number };
  streak: { current: number; best: number };
  /** the last seven days, oldest first, today last; total is null on a day with no ticks */
  recent: { date: string; weekday: string; status: DayStatus; done: number; total: number | null }[];
  /** the days before today counted, and of those with a plan how each went */
  window: { days: number; with_plan: number; complete: number; partial: number; missed: number };
}

export interface RecipeIngredient {
  name_en: string;
  name_bn: string;
  household_measure: string;
  qty_g: number;
  optional: boolean;
}

/** A ranked household recipe. Fields beyond per_serving_kcal are present on
 * assessments from engine 0.2.0 onwards (the 250-recipe dataset). */
export interface RecommendedRecipe {
  recipe_id: string;
  name_en: string;
  name_bn: string;
  score: number;
  per_serving_kcal: number;
  tags?: string[];
  category?: string;
  diet_type?: string;
  meal_type?: string[];
  /** 1-10: how commonly the dish is cooked at home (10 = most common) */
  weekly_frequency_score?: number | null;
  frequency_tier?: string;
  servings?: number;
  serving_size_g?: number | null;
  cooking_method?: string;
  total_time_min?: number | null;
  per_serving?: Record<string, number>;
  ingredients?: RecipeIngredient[];
  steps?: string[];
  /** every step in Bangla, or empty (engine 0.17.0 onwards) */
  steps_bn?: string[];
  notes?: string;
}

/** One line of the day's meal plan: a household dish (recipe_id; engine
 * 0.3.0 onwards) or a single food (food_id - every line before 0.3.0, and
 * the snack's fruit after). */
export interface MealItem {
  food_id?: string;
  recipe_id?: string;
  name_en: string;
  name_bn: string;
  qty_g: number;
  kcal: number;
  /** the portion's carbohydrate, fat and sodium (engine 0.5.0 onwards) */
  carb_g?: number;
  fat_g?: number;
  sodium_mg?: number;
  /** dishes only: the oil, ghee or butter the portion is cooked in */
  cooking_fat_g?: number;
  /** dishes only: the salt the portion is cooked with (engine 0.6.0 onwards);
   * sodium_mg counts this much salt, which can be less than the recipe lists */
  salt_g?: number;
  /** staple | dal | main | vegetable | side | fruit (engine-planned lines) */
  course?: string;
  category?: string;
  servings?: number;
  serving_size_g?: number;
}

/** A day's cooking salt (engine 0.6.0 onwards): the grams that keep the day
 * under the sodium limit, beside what the recipes as written would use. */
export interface PlanSalt {
  salt_g?: number;
  recipe_salt_g?: number;
}

export interface AssessmentResult {
  age: number;
  anthropometrics: {
    bmi: number;
    bmi_category: string;
    target_kcal: number;
    ree_kcal: number;
    tdee_kcal: number;
    /** what the target was worked out from (engine 0.5.0 onwards) */
    basis?: {
      weight_kg: number;
      height_cm: number;
      age: number;
      sex: string;
      equation: string;
      activity: string;
      activity_factor: number;
      /** no activity level was given, so the engine's default was used */
      activity_assumed: boolean;
      adjustment_kcal: number;
      floor_kcal: number;
      floor_applied: boolean;
      /** pregnancy only (engine 0.7.0 onwards): the trimester's extra energy */
      pregnancy?: { trimester: number | null; extra_kcal: number };
    };
  };
  risk_flags: RiskFlag[];
  bp_category: string | null;
  overall_risk: string;
  conditions: string[];
  /** the body regions with an injury the exercise gate read (engine 0.16.0 onwards) */
  injuries?: string[];
  /** what the patient does not eat (engine 0.7.0 onwards) */
  dietary_restrictions?: string[];
  /** the single foods and dishes the patient does not eat (engine 0.11.0 onwards) */
  excluded_foods?: ExcludedFood[];
  /** what the reviewing physician should check before approving (engine
   * 0.7.0 onwards); never sent to the patient */
  cautions?: string[];
  /** kidney function as scored: the laboratory's eGFR or the engine's
   * estimate from the creatinine (engine 0.15.0 onwards) */
  egfr?: { value: number; source: "reported" | "ckd_epi_2021" };
  /** for the reviewing physician only (engine 0.15.0 onwards) */
  exercise_screening?: {
    recorded: boolean;
    known_disease: string[];
    symptoms: string[];
    clearance: "not_needed" | "before_vigorous" | "before_any" | null;
    start_light: boolean;
    recommendation_en: string | null;
  };
  ramadan?: {
    score: number;
    complete: boolean;
    possible_max: number;
    category: "low" | "moderate" | "high";
    advice_en: string;
    elements: { element: string; label: string; answer: string | null; answer_label?: string; score: number | null; source: string }[];
    missing: string[];
  };
  exclusions: {
    food_tags: string[];
    exercise_tags: string[];
    /** every row and dish the patient's excluded foods take out (engine 0.11.0 onwards) */
    food_ids?: string[];
    recipe_ids?: string[];
  };
  nutrition: {
    group: string;
    targets: Record<string, number>;
    limits: Record<string, number>;
    /** the findings behind the emphasis (engine 0.8.0 onwards) */
    findings?: string[];
    emphasize: string[];
    /** nutrients a condition rules out as a target: potassium with kidney
     * disease or a high potassium (engine 0.18.0 onwards) */
    ruled_out?: string[];
    rationales: Record<string, string>;
    /** each finding in the patient's words (engine 0.7.0 onwards) */
    patient_rationales?: Record<string, { en: string; bn: string }>;
    scoring_backend?: "ml" | "linear";
    recipe_scoring_backend?: "ml" | "linear";
    top_foods: RecommendedFood[];
    top_recipes: RecommendedRecipe[];
    /** per condition, what to eat and what to avoid (engine 0.13.0 onwards) */
    condition_foods?: ConditionFoods[];
    meal_plan: {
      /** a week, Saturday to Friday (engine 0.4.0 onwards) */
      days?: ({
        day: number;
        weekday: string;
        meals: Record<string, MealItem[]>;
        totals: Record<string, number>;
      } & PlanSalt)[];
      /** a single day's plan, for every day (assessments before engine 0.4.0) */
      meals?: Record<string, MealItem[]>;
      /** a week plan's average day */
      totals: Record<string, number>;
      /** a week plan's average day; a one-day plan's own salt */
      salt_g?: number;
      recipe_salt_g?: number;
      target_kcal: number;
      coverage: Record<string, number>;
      /** nutrients the food table records for no food (no coverage figure) */
      untracked?: string[];
      /** the week's meat and egg against HIES 2022's national grams (engine
       * 0.15.0 onwards); no egg entry for a patient who eats no fish or meat */
      household_caps?: Record<string, { planned: number; cap: number }>;
      note?: string;
    };
  };
  exercise_plan: {
    note?: string;
    /** balance_days only for patients 65 and over (engine 0.12.0 onwards) */
    frequency?: { aerobic_days: number; strength_days: number; flexibility_days: number; balance_days?: number };
    intensity?: { level: string; target_hr_bpm: [number, number] };
    time?: { aerobic_min_per_session: number; aerobic_min_per_week: number };
    type?: Record<string, ExerciseItem[]>;
    volume?: { met_min_per_week: number; est_kcal_per_week: number; volume_factor: number };
    progression?: string;
    /** "ml" when the trained exercise model ranked the plan */
    scoring_backend?: string;
  };
}

/** One exercise of the prescription. Everything after `equipment` comes from
 * the exercise safety dataset (engine 0.12.0); older plans have only a name. */
export interface ExerciseItem {
  exercise_id: string;
  name_en: string;
  name_bn: string;
  /** aerobic exercises only (2024 Compendium) */
  met_value: number | null;
  equipment: string;
  category?: string;
  intensity_level?: string;
  fitness_level?: string;
  /** the dose as a patient reads it (none for an aerobic activity: its
   * minutes are the prescription's) */
  dose?: string;
  /** the dataset's dose text as the source gives it, for staff */
  dose_source?: string;
  how_to?: string;
  easier_version?: string;
  safety_notes?: string;
  /** the same in Bangla where the project has it (engine 0.17.0 onwards), else "" */
  dose_bn?: string;
  how_to_bn?: string;
  easier_version_bn?: string;
  safety_notes_bn?: string;
  /** the dataset's note for each of the patient's conditions it has one for;
   * `modify`: the exercise is allowed with care for that condition */
  condition_notes?: { condition: string; note: string; note_bn?: string; modify: boolean }[];
  /** the patient's injured body regions the dataset rates it "modify" for
   * (engine 0.16.0 onwards): start easier, stay pain-free */
  injury_modify?: string[];
  /** start with the easier version: 65 and over and suitable at that age
   * only in it, or an injury it is rated "modify" for */
  use_easier_version?: boolean;
  video?: { url: string; title: string; channel: string; match: string } | null;
  source?: { name: string; url: string };
}

export interface Assessment {
  id: number;
  visit_id: number;
  status: "pending" | "approved" | "rejected";
  result: AssessmentResult;
  engine_version: string;
  created_at: string;
}

export interface QueueItem {
  assessment: Assessment;
  patient: Patient;
  visit: Visit;
}

export interface DoctorNote {
  id: number;
  visit_id: number;
  physician_name: string;
  note: string;
  created_at: string;
  updated_at: string | null;
}

/** One language's wording of a patient's report. */
export interface ReportWordingText {
  text: string;
  source: "llm" | "template";
  /** why the standard wording stands where the AI's was asked for */
  fallback: "refused" | "incomplete" | "unavailable" | null;
}

/** A patient's report as they would read it, written for the physician to
 * read first (POST /review/{id}/wording). An approval names the wording it
 * releases by `fingerprint`, and the patient is shown exactly that text. */
export interface ReportWording {
  fingerprint: string;
  texts: Record<"en" | "bn", ReportWordingText>;
  /** this server has an LLM to word reports with */
  ai_available: boolean;
}

export interface Report {
  visit_id: number;
  patient_name: string;
  lang: string;
  /** who worded `text`, the wording approved with the plan */
  source: "llm" | "template";
  text: string;
  approved_by: string;
  approved_at: string;
  /** the engine that built this plan, and the one running now */
  engine_version?: string;
  current_engine_version?: string;
  comment: string;
  visit_date: string | null;
  result: AssessmentResult;
  notes: DoctorNote[];
}

export interface PatientProfileIn {
  sex: "male" | "female";
  birth_year: number;
  height_cm: number;
  pregnant?: boolean;
  pregnancy_trimester?: number | null;
  conditions?: string[];
  dietary_restrictions?: string[];
  /** picks from the food catalogue */
  excluded_foods?: ExcludedFoodPick[];
  fitness_level?: string;
  activity_level?: string | null;
  injuries?: string[];
}

export interface RegisterIn {
  name: string;
  /** a patient gives an email, a phone number or both; a doctor an email */
  email?: string;
  phone?: string;
  password: string;
  role: "doctor" | "patient";
  specialty?: string;
  license_no?: string;
  profile?: PatientProfileIn;
}

export interface AdminStats {
  patients: number;
  doctors_active: number;
  doctors_pending: number;
  visits: number;
  assessments_pending: number;
  assessments_approved: number;
  assessments_rejected: number;
}

export interface AuditEntry {
  id: number;
  actor: string;
  action: string;
  entity: string;
  entity_id: number | null;
  detail: Record<string, unknown>;
  created_at: string;
}

export interface VisitStatusItem {
  visit: Visit;
  status: "pending" | "approved" | "rejected";
  assessment_id: number | null;
  report_ready: boolean;
}

export interface PatientDashboard {
  patient: Patient;
  items: VisitStatusItem[];
}

// --- the plan assistant and questions to the doctor ----------------------------

/** The approved plan an assistant answer was read from. */
export interface ChatPlanRef {
  visit_id: number;
  approved_at: string;
  approved_by: string;
}

/** Something the patient named: a dish, a food, a kind of food, an exercise. */
export interface ChatSubject {
  key: string | null;
  kind: "dish" | "food" | "food_kind" | "exercise" | "exercise_kind" | "unknown";
  name_en: string;
  name_bn: string;
}

export interface ChatNamed {
  food_id?: string;
  recipe_id?: string;
  exercise_id?: string;
  name_en: string;
  name_bn: string;
}

export interface ChatWhen {
  day: string;
  meal: string;
}

/** A food or dish the plan leaves out, and the conditions or food choices that do. */
export interface ChatLeftOut extends ChatNamed {
  tags: string[];
  conditions: string[];
  restrictions: string[];
}

/** An exercise of the approved plan, its group and the days it falls on. */
export interface ChatPlannedExercise {
  group: string;
  days: string[];
  item: ExerciseItem;
}

/** What the approved plan says about one thing the patient named
 * (src/chat/answer.py check_food, check_exercise). */
export interface ChatCheck {
  subject: ChatSubject | null;
  status: "planned" | "suitable" | "avoid" | "not_eaten" | "not_in_plan" | "unknown";
  own?: (ChatNamed & { contains?: boolean })[];
  avoid?: ChatLeftOut[];
  /** foods: the week's lines with their days; exercises: the plan's entries */
  planned?: ((ChatNamed & { when?: ChatWhen[] }) | ChatPlannedExercise)[];
  suitable?: ChatNamed[];
  /** the week has it, and the gate's tags now leave it out */
  conflict?: boolean;
}

export type ChatRecipe = Omit<RecommendedRecipe, "score"> & { when: ChatWhen[] };
type Relative = "today" | "tomorrow" | null;

/** One answer of the plan assistant: its kind and the parts of the approved
 * plan that answer the question (POST /me/chat). */
export type ChatReply = {
  /** offer to send the question to the doctor */
  forward: boolean;
  /** who worked out what was asked: keyword rules, or the AI service */
  understood_by: "keywords" | "ai";
  plan: ChatPlanRef | null;
  doctor_available: boolean;
} & (
  | {
      kind: "meals";
      day: string;
      relative: Relative;
      meal: string | null;
      meals: Record<string, MealItem[]>;
      kcal: number;
      target_kcal?: number | null;
      salt_g?: number | null;
      recipe_salt_g?: number | null;
      unplanned: boolean;
    }
  | {
      kind: "exercise_day";
      day: string;
      relative: Relative;
      groups: { group: string; items: ExerciseItem[]; minutes: number | null }[];
      target_hr_bpm?: [number, number] | null;
      unplanned: boolean;
    }
  | {
      kind: "recipe";
      recipes: ChatRecipe[];
      checks: ChatCheck[];
      day?: string;
      relative?: Relative;
      meal?: string | null;
    }
  | { kind: "exercise"; items: ChatPlannedExercise[]; checks: ChatCheck[] }
  | { kind: "check"; checks: ChatCheck[] }
  | {
      kind: "avoid_list";
      conditions: Pick<ConditionFoods, "condition" | "avoid_foods" | "avoid_dishes" | "avoid_advice">[];
      own: ChatNamed[];
      restrictions: string[];
    }
  | {
      kind: "eat_list";
      foods: (ChatNamed & { food_group?: string })[];
      conditions: { condition: string; nutrients: string[]; eat: ChatNamed[] }[];
    }
  | {
      kind: "why";
      topic: string | null;
      reasons: { condition: string; en: string; bn: string }[];
      topic_found: boolean;
      conditions: string[];
      gate_applied: boolean;
    }
  | {
      kind: "salt";
      day: string;
      relative: Relative;
      salt_g?: number | null;
      recipe_salt_g?: number | null;
      sodium_limit_mg?: number | null;
    }
  | {
      kind: "doctor_notes";
      comment: string;
      notes: { note: string; physician_name: string; created_at: string; updated_at: string | null }[];
    }
  | { kind: "red_flag"; emergency_number: string }
  | { kind: "help" | "medicine" | "out_of_scope" | "not_understood" | "no_plan" }
);

/** A question a patient sent their doctor, and the doctor's reply. */
export interface PatientQuestion {
  id: number;
  question: string;
  /** the kind of assistant answer it was sent from, and the plan then current */
  context: { kind?: string | null; visit_id?: number | null };
  asked_at: string;
  answer: string | null;
  answered_by: string | null;
  answered_at: string | null;
  /** when the patient read the reply */
  seen_at: string | null;
}

export interface StaffQuestion extends PatientQuestion {
  patient_id: number;
  patient_name: string;
}

/** Something the plan editor can add: a household dish or a single food. */
export interface AllowedFood {
  kind?: "food" | "recipe";
  food_id?: string;
  recipe_id?: string;
  name_en: string;
  name_bn: string;
  /** food group, or the dish's recipe category */
  food_group: string;
  kcal_per_100g: number;
  serving_size_g?: number;
  /** other names a search should find it by */
  keywords?: string;
}

type PlanEditItem = { food_id?: string; recipe_id?: string; qty_g: number; name_en?: string };

export interface PlanEdit {
  /** a week plan, one meals mapping per day in plan order */
  days?: Record<string, PlanEditItem[]>[];
  /** a one-day plan from an assessment made before weekly plans */
  meals?: Record<string, PlanEditItem[]>;
  exercise?: {
    aerobic_days: number;
    strength_days: number;
    flexibility_days: number;
    balance_days?: number;
    aerobic_min_per_session: number;
    type: Record<string, string[]>;
  };
}

export const api = {
  register: (data: RegisterIn) =>
    request<User>("/auth/register", { method: "POST", body: JSON.stringify(data) }),
  /** `login` is an email address or a phone number */
  login: (data: { login: string; password: string; role?: Role }) =>
    request<Session>("/auth/login", { method: "POST", body: JSON.stringify(data) }),
  me: () => request<User>("/auth/me"),
  /** a new password; the answer is a fresh session (the others are signed out) */
  changePassword: (data: { current_password: string; new_password: string }) =>
    request<Session>("/auth/password", { method: "POST", body: JSON.stringify(data) }),

  adminStats: () => request<AdminStats>("/admin/stats"),
  adminDoctors: (status?: "pending" | "active" | "rejected") =>
    request<User[]>(`/admin/doctors${status ? `?status=${status}` : ""}`),
  adminDecideDoctor: (userId: number, decision: "approved" | "rejected") =>
    request<User>(`/admin/doctors/${userId}/decision`, {
      method: "POST",
      body: JSON.stringify({ decision }),
    }),
  adminPatients: () =>
    request<{ patient: Patient; account_email: string | null; account_phone?: string | null }[]>("/admin/patients"),
  /** a temporary password for a doctor or patient, shown once */
  adminResetPassword: (userId: number) =>
    request<{ temporary_password: string }>(`/admin/users/${userId}/password`, { method: "POST" }),
  /** give a patient to a doctor, or to none (null) */
  adminAssignDoctor: (patientId: number, doctorId: number | null) =>
    request<Patient>(`/admin/patients/${patientId}/doctor`, {
      method: "PATCH",
      body: JSON.stringify({ doctor_id: doctorId }),
    }),
  adminUsers: () => request<User[]>("/admin/users"),
  adminAudit: (limit = 25) => request<AuditEntry[]>(`/admin/audit?limit=${limit}`),

  myDashboard: () => request<PatientDashboard>("/me/dashboard"),
  myTasks: () => request<TodayTasks>("/me/tasks"),
  tickTask: (key: string, done: boolean) =>
    request<TodayTasks>(`/me/tasks/${encodeURIComponent(key)}`, {
      method: "PUT",
      body: JSON.stringify({ done }),
    }),
  /** ask the plan assistant; it answers from the approved plan only */
  askAssistant: (message: string) =>
    request<ChatReply>("/me/chat", { method: "POST", body: JSON.stringify({ message }) }),
  myQuestions: () => request<PatientQuestion[]>("/me/questions"),
  sendQuestion: (question: string, contextKind?: string | null) =>
    request<PatientQuestion>("/me/questions", {
      method: "POST",
      body: JSON.stringify({ question, context_kind: contextKind ?? null }),
    }),
  markRepliesSeen: () => request<{ seen: number }>("/me/questions/seen", { method: "POST" }),

  /** the questions a doctor's patients sent (every patient's, for an admin) */
  questions: (status: "open" | "answered" | "all" = "open") =>
    request<StaffQuestion[]>(`/questions?status=${status}`),
  questionCount: () => request<{ open: number }>("/questions/count"),
  answerQuestion: (id: number, answer: string) =>
    request<StaffQuestion>(`/questions/${id}/answer`, { method: "POST", body: JSON.stringify({ answer }) }),

  health: () =>
    request<{
      status: string;
      llm_configured: boolean;
      /** the plan assistant sends a question's text to the AI service to read it */
      assistant_ai?: boolean;
    }>("/health"),

  /** a doctor's own patients (every patient, for an admin) */
  listPatients: () => request<Patient[]>("/patients"),
  /** patients no doctor has yet, by name, sex and year of birth only */
  unassignedPatients: () => request<UnassignedPatient[]>("/patients/unassigned"),
  /** take on a patient who has no doctor */
  claimPatient: (id: number) => request<Patient>(`/patients/${id}/claim`, { method: "POST" }),
  getPatient: (id: number | string) => request<Patient>(`/patients/${id}`),
  createPatient: (data: PatientIn) =>
    request<Patient>("/patients", { method: "POST", body: JSON.stringify(data) }),
  /** every dish and everyday food a patient record can exclude; needs no sign-in */
  foodCatalogue: () => request<ExcludableFood[]>("/foods/catalogue"),
  updatePatient: (id: number | string, data: PatientUpdate) =>
    request<Patient>(`/patients/${id}`, { method: "PATCH", body: JSON.stringify(data) }),
  listVisits: (patientId: number | string) => request<Visit[]>(`/patients/${patientId}/visits`),

  getPatientAccount: (patientId: number | string) =>
    request<{ email: string | null; phone?: string | null }>(`/patients/${patientId}/account`),
  createPatientAccount: (patientId: number | string, data: { email?: string; phone?: string; password: string }) =>
    request<User>(`/patients/${patientId}/account`, { method: "POST", body: JSON.stringify(data) }),
  /** the patient forgot their password: a temporary one to hand over, shown once */
  resetPatientPassword: (patientId: number | string) =>
    request<{ temporary_password: string }>(`/patients/${patientId}/account/password`, { method: "POST" }),

  /** how the patient has kept to their daily tasks (their own ticks) */
  patientTasks: (patientId: number | string) => request<PatientAdherence>(`/patients/${patientId}/tasks`),

  createVisit: (patientId: number | string, data: { weight_kg: number; biomarkers: Biomarkers }) =>
    request<Assessment>(`/patients/${patientId}/visits`, { method: "POST", body: JSON.stringify(data) }),
  /** rebuild an approved plan on the current engine, as a new pending review */
  reissueVisit: (patientId: number | string, visitId: number | string) =>
    request<Assessment>(`/patients/${patientId}/visits/${visitId}/reissue`, { method: "POST" }),

  reviewFoods: (assessmentId: number | string) =>
    request<AllowedFood[]>(`/review/${assessmentId}/foods`),
  recomputePlan: (assessmentId: number | string, data: PlanEdit) =>
    request<AssessmentResult>(`/review/${assessmentId}/recompute`, {
      method: "POST",
      body: JSON.stringify(data),
    }),

  reviewQueue: () => request<QueueItem[]>("/review/queue"),
  getAssessment: (id: number | string) => request<QueueItem>(`/review/${id}`),
  /** word the patient's report for the plan and comment as they stand; the
   * same plan asked twice gets the same wording back */
  wordReport: (
    assessmentId: number | string,
    data: { comment?: string; edited_result?: object | null; use_llm?: boolean }
  ) =>
    request<ReportWording>(`/review/${assessmentId}/wording`, {
      method: "POST",
      body: JSON.stringify(data),
    }),
  /** an approval carries `wording`: the fingerprint of the report it releases */
  decide: (
    assessmentId: number | string,
    data: { decision: "approved" | "rejected"; comment?: string; edited_result?: object | null; wording?: string }
  ) => request(`/review/${assessmentId}/decision`, { method: "POST", body: JSON.stringify(data) }),

  /** the approved report: its text is the wording stored at approval */
  report: (visitId: number | string, lang: "en" | "bn") =>
    request<Report>(`/report/${visitId}?lang=${lang}`),

  listNotes: (visitId: number | string) => request<DoctorNote[]>(`/visits/${visitId}/notes`),
  addNote: (visitId: number | string, data: { note: string }) =>
    request<DoctorNote>(`/visits/${visitId}/notes`, { method: "POST", body: JSON.stringify(data) }),
  updateNote: (visitId: number | string, noteId: number, data: { note: string }) =>
    request<DoctorNote>(`/visits/${visitId}/notes/${noteId}`, {
      method: "PATCH",
      body: JSON.stringify(data),
    }),
};
