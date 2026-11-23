# Physician-Supervised Health System

A physician-supervised diet & lifestyle recommendation web app (Bangladesh
context). All medical decisions come from a **deterministic, cited rule
engine**; lab-report photos are read on the server by an open-source OCR
engine (RapidOCR), optionally by Claude, and an LLM otherwise only phrases
reports, before approval, for the physician to read; and **no patient ever
sees a report, or a sentence of one, that their physician hasn't approved**.

## Architecture

```mermaid
flowchart LR
    subgraph Input
        A[Manual biomarker entry] --> C
        B[Lab report image] -->|local OCR or Claude - prefill only| A
    end
    C[Deterministic clinical engine\nsrc/clinical + diet + lifestyle] --> D[Assessment: pending]
    D --> E{Physician review\nedit / preview the report's wording\napprove / reject}
    E -.->|plan as edited| W[Report wording\nLLM or template, en + bn]
    W -.->|read before approving| E
    E -->|approved: plan + that wording| F[Report\nthe approved wording, stored]
    E -->|rejected| G[No report - 403]
    H[(Audit log\nappend-only)] -.records.- D & E & F
```

Three hard guarantees, each enforced by a test:

| Guarantee | Enforcement |
|---|---|
| Clinical logic never depends on an LLM | `tests/test_llm_isolation.py` — AST scan: `src/clinical`, `src/diet`, `src/lifestyle` never import `src.llm` |
| Contraindicated items never reach recommendations | `src/clinical/contraindication.py` gate runs before ranking; `tests/test_contraindication.py` |
| No report without physician approval | `GET /report/{visit_id}` returns 403 until an `Approval` row exists; `tests/test_api_gate.py`. The report's text is the wording the physician read and approved, stored with the approval; the report route writes none and imports no LLM code (`tests/test_report_wording.py`) |

Every threshold is cited in `data/reference/*.yaml` (ADA 2024 glucose, ACC/AHA
2017 blood pressure, WHO 2011 hemoglobin, NIH/IOM RDAs, ACSM exercise
prescription). The app runs fully without an Anthropic API key — lab slips are
read on the server (see "Lab-slip reading" below) and reports are worded by a
deterministic Bangla/English template.

## Quickstart

### Backend (FastAPI + SQLite — no external services needed)

```powershell
# one-time setup (from the project root) — requires 64-bit Python 3.13+
py -3.13 -m venv .venv
.venv\Scripts\python.exe -m pip install -e ".[dev,ocr]"   # ocr: the local lab-slip reader

# create + seed the database with 4 synthetic demo patients
.venv\Scripts\python.exe scripts\seed_db.py

# run the API  →  http://localhost:8000/docs
.venv\Scripts\python.exe -m uvicorn src.api.main:app --reload
```

> **64-bit Python required.** `scikit-learn`/`scipy` (the recommender
> models' training dependencies, see below) have no prebuilt wheels for
> 32-bit Windows Python and this machine has no C compiler to build them
> from source — use a 64-bit interpreter.

### Dashboard (Next.js — http://localhost:3000)

```powershell
cd dashboard
npm install
npm run dev
```

### Run both together

`npm run dev` from the project root (`scripts/dev.ps1`) starts the API in its
own window, waits for `/health`, then runs the dashboard in the foreground —
useful once both are set up so you don't have to juggle two shells.

> **Known quirk:** this can report a failed exit code (e.g. exit 4) even
> when both servers started fine. `dev.ps1` sets
> `$ErrorActionPreference = "Stop"`, and Windows PowerShell 5.1 treats
> `npm`'s informational `npm notice run ...` lines (written to stderr) as
> terminating errors — the wrapper aborts, but the API (its own process) and
> `next dev` (already attached to your terminal) keep running unaffected.
> If a background/CI runner reports this task as "failed," check
> `http://localhost:8000/health` and `http://localhost:3000` directly before
> assuming the app didn't start.

### Accounts, roles & dashboards

The app has three role-based dashboards, each with its own sign-in page
(chosen from the portal page at `/login`):

| Role | Dashboard | How you get an account |
|---|---|---|
| **Admin** | `/admin` — platform stats, doctor approvals, users, audit feed | Created automatically at first API startup from `ADMIN_EMAIL` / `ADMIN_PASSWORD` in `.env` (default `admin@health.local` / `admin12345`) |
| **Doctor** | `/doctor` — patients, intake, review queue, reports | Self-registers at `/register/doctor` → lands in the admin's **pending approvals**; can sign in only after the admin approves |
| **Patient** | `/patient` — own visits, review status, approved reports | Self-registers at `/register/patient` (active immediately; account is linked to a new patient record) |

`scripts\seed_db.py` also seeds demo logins: `doctor@health.local` /
`doctor12345` (active), `pending.doctor@health.local` / `doctor12345`
(awaiting approval — use it to demo the approval flow), and
`patient@health.local` / `patient12345` (linked to the first demo patient).

All workflow API routes require a signed-in doctor or admin; patients can
only read their own dashboard and their own **approved** reports (the 403
report gate is unchanged).

**A patient belongs to one doctor** (`patients.doctor_id`, rule in
`src/api/access.py`, tests in `tests/test_patient_access.py`). A doctor's
patient list, review queue, visits, notes and reports hold their own patients
only; another doctor's record answers 404, the same as one that does not
exist. A patient a doctor registers is theirs. A patient who registers
themselves has no doctor: doctors see them by name, sex and year of birth
under **Patients → Not yet with a doctor** and take them on there
(audited as `patient.claim`). After that only an admin can move the patient
(**Admin → Patients**, audited as `patient.assign`). Admins reach every
record. Migration 0005 links existing patients to the doctor who first
decided one of their assessments or edited their record, read from the audit
log; the rest start unassigned. Sessions are HMAC-signed tokens (stdlib-only, no
extra dependencies).

**Deploying.** Set your own `SECRET_KEY` and `ADMIN_PASSWORD` in `.env`. The
API refuses to start on the published defaults whenever the setup is not a
local one: `ENVIRONMENT` is anything but `development`, `DATABASE_URL` is not
SQLite, or `CORS_ORIGINS` names a host other than localhost. On your own
machine the defaults only log a warning.

### Database migrations

The schema is managed with Alembic and applied at API startup, so an existing
`health.db` picks up new columns the next time the API (or `seed_db.py`)
runs — nothing to do by hand. To change the schema, see
`src/db/migrations/README.md`.

### Lab-slip reading (OCR)

A photo of a lab report prefills the intake form; the physician still
confirms every value before anything is scored. By default the photo is read
**on this server** by [RapidOCR](https://github.com/RapidAI/RapidOCR)
(PaddleOCR's PP-OCRv6 models on ONNX Runtime, Apache-2.0, installed with the
backend's `ocr` extra, models inside the wheel, about 1.5 s a photo on a CPU;
the Vercel deployment leaves it out, see below), so it never
leaves the clinic and needs no key. `src/ocr/lab_report.py` then picks out
fasting glucose, haemoglobin and blood pressure by rule: it straightens a
tilted photo, rebuilds the table's rows, skips look-alikes (2-hour and random
sugar, HbA1c, MCH, reference ranges), converts mmol/L glucose to mg/dL
(× 18.016), and leaves out impossible values, saying all of it in the notes
beside the form. Since engine 0.15.0 it also reads HbA1c, serum creatinine,
eGFR, serum potassium and the lipid profile (total, LDL and HDL cholesterol,
triglycerides) under the same rules: a label of its own, look-alikes left
out (urine creatinine, creatine kinase, the LDL/HDL ratio, VLDL, non-HDL, the
estimated average glucose under an HbA1c), an eGFR printed only as a bound
(">60") left empty, and a unit printed in the row deciding a conversion
(cholesterol mmol/L × 38.67, triglycerides × 88.57, creatinine µmol/L ÷ 88.4);
with no unit read, only a value too low to be mg/dL is converted, and the
note says so. An HbA1c in mmol/mol (IFCC) is left out, not converted. These
fields were tested only on rows built by hand in `tests/test_ocr.py`, not
on the 351-field benchmark below.

- **Any way up.** A photo taken on its side or upside down (with no EXIF
  turn) is detected and read again turned; an upside-down page is never
  just mirrored back, because "9.9" upside down reads "6.6".
- **PDF reports.** The PDF a lab sends is read by
  [pypdfium2](https://github.com/pypdfium2-team/pypdfium2) (Chrome's PDFium):
  its own text, exactly as printed, with no OCR; a scanned page saved as PDF
  is rendered at 200 dpi and read like a photo. PDFs are always read on this
  server, whatever `OCR_ENGINE` says.
- **Never a guess.** The first number after a label is its result: when it
  can't be read cleanly the field stays empty rather than taking the next
  column's number (the previous visit's result). The reader's slips inside
  numbers ("5..2", "5,2") are mended; "HbAlc", Hb electrophoresis fractions
  (Hb A, A2, E, F, all percentages) and a haemoglobin over 25 not marked g/L
  are never haemoglobin. A "Fasting" row under a "BLOOD GLUCOSE" heading is
  the fasting glucose.

Measured on 2026-11-09 against 351 fields on made-up slips (five layouts,
three fonts, nine kinds of photo damage: tilt, upside down, on its side,
perspective, shadow, small and blurred, far away): 73.8% right before these
rules, 99.7% after; the one miss is left empty, not wrong.

Chosen on 2026-11-08 against the other open-source engines on GitHub:
PaddleOCR (most accurate, but PaddlePaddle has no Python 3.14 build),
Tesseract (needs a separate native install and does worse on phone photos),
EasyOCR, docTR and Surya (each pulls in PyTorch; Surya's weights carry their
own licence). RapidOCR runs PaddleOCR's models without Paddle.

`OCR_ENGINE` in `.env` picks the reader: `auto` (default — local when
installed, else Claude), `local`, or `claude` (needs `ANTHROPIC_API_KEY`;
the image is sent to Anthropic).

### Optional: enable LLM features

Copy `.env.example` to `.env` and set `ANTHROPIC_API_KEY`. This enables
**LLM-phrased reports** in plain Bangla/English (otherwise a deterministic
template is used) and Claude as a lab-slip reader (`OCR_ENGINE=claude`).
The LLM words a report once, when the reviewing physician asks to preview it,
and that wording is what they approve and what the patient reads (see
"Workflow" below): it is never asked for anything when a report is opened.
If it declines, fails or is cut off, the standard wording stands in and the
review screen says why.

### Optional: PostgreSQL

`docker compose up -d`, then set `DATABASE_URL` in `.env` (see
`docker-compose.yml`). The driver (`psycopg`) is installed with the backend.
A URL as hosts hand it out (`postgres://...`) works as it is.

### Deploying on Vercel

`vercel.json` deploys the dashboard and the API as one Vercel project with
two [Services](https://vercel.com/docs/services): the Next.js dashboard at
`/` and the FastAPI backend at `/api` on the same domain (so no CORS setup;
`dashboard/.env.production` points the dashboard at `/api`). The backend
runs as a Vercel Function on Python 3.14 (`.python-version`) without the
local lab-slip reader: Vercel installs only the base dependencies, and the
reader (the `ocr` extra, about 270 MB of OpenCV and ONNX Runtime) would take
the function past its 500 MB limit (549 MB was measured). On the live site
a lab-report photo is read by Claude when `ANTHROPIC_API_KEY` is set, a
lab's text PDF is still read on the server, and otherwise the physician
types the values in. Vercel's disk does not keep files, so the data lives in
Postgres; the API refuses to start there without one.

1. **Import the repository** at vercel.com → Add New → Project → the GitHub
   repository. Vercel reads `vercel.json`; change no build settings.
2. **Add a database**: the project's Storage tab → Neon (Postgres) → connect
   it to the project. It sets `DATABASE_URL`.
3. **Set the environment variables** (Settings → Environment Variables):

   | Variable | Value |
   |---|---|
   | `SECRET_KEY` | a long random value: `python -c "import secrets; print(secrets.token_urlsafe(48))"` |
   | `ADMIN_PASSWORD` | the admin login's password (`ADMIN_EMAIL` defaults to `admin@health.local`) |
   | `ENVIRONMENT` | `production` |
   | `SEED_DEMO_DATA` | `1` to start with the synthetic demo patients and the demo logins above (anyone with the address can use those); leave unset for an empty site |
   | `ANTHROPIC_API_KEY` | optional: AI wording for reports, and reading lab-report photos |

4. **Redeploy** (Deployments → the latest → Redeploy) so the variables and
   the database apply. Every push to `main` deploys again from then on.

Things that differ from a local run: a request body is limited to 4.5 MB
on Vercel, so a larger lab-slip photo is refused before it reaches the API;
the first request after the site has been idle takes several seconds (the
models and the food tables load, and pending migrations run); the trained
models in `data/models/` are committed for this, so retrain, then commit
them again. All patients in a demo deployment are synthetic: do not enter
real patient data.

## Datasets

Foods, recipes and exercises are separate datasets, each with its own folder,
raw source, `schema.md`, snapshots and validation report:

| Dataset | Contents | Source (in `raw/`) |
|---|---|---|
| `data/food/bd_food.csv` | 672 foods, nutrients per 100 g | 700-food compilation of FCTB 2013 (Bangladesh), IFCT 2017 (India), USDA SR Legacy |
| `data/recipe/` (`recipes.csv`, `recipe_ingredients.csv`, `recipe_steps.csv`) | 250 Bangladeshi home recipes, 2,349 ingredient rows, 1,105 method steps | Bangladeshi Recipe Dataset 250 v2 (workbook + CSV exports) |
| `data/lifestyle/exercises.csv` | 408 exercises: aerobic, strength (pelvic floor included), flexibility and mobility, balance, breathing | Exercise safety dataset (`exercise_safety_dataset.csv`): 88 cited sources (NHS, AAOS OrthoInfo, NIA, ACE, Otago, the 2024 Compendium...), each exercise rated safe / modify / avoid for pregnancy, hypertension, diabetes, anaemia and knee osteoarthritis and for 12 body regions, with dose, method, easier version, safety notes and a demonstration video |

Every recipe carries a **household frequency score** (`weekly_frequency_score`,
1–10, **10 = the most commonly cooked dish**), which the recipe ranking uses
(see below). Recipe nutrition is never stored: it is computed from the
ingredients against `bd_food.csv` with the dataset's own method (FAO/INFOODS,
USDA retention factors), and reproduces the source workbook exactly for every
recipe that uses no corrected food. The food converter fixes a set of
demonstrable source errors (unconverted IFCT vitamin A, gap fills taken from
the wrong food, blank or placeholder minerals) and logs every changed cell to
`data/food/corrections_log.csv` — see `data/food/schema.md`. Since engine
0.16.0 it also adds the folate each row's own table reports
(`data/food/raw/folate_sources.csv`, written by `scripts/extract_folate.py`
from FCTB 2013, IFCT 2017 and USDA SR28), which the compiled file had left
out (see "Data and injuries in 0.16.0" below).

The exercise converter keeps every source row and id (EX001-EX469) and turns
each "avoid" rating into a tag the safety gate excludes for that condition
(`data/reference/contraindications.yaml`); the age and sex rules (no exercise
the dataset rates unsuitable from 65; postnatal and men's pelvic floor rows to
the right sex) are applied through the same gate. Aerobic exercises take
their MET from the 2024 Compendium of Physical Activities
(`data/reference/exercise_met.yaml`: the value the row states, or the code
that names the activity); nine warm-up drills the Compendium has no code for
are never planned as the week's aerobic activity. The source has no Bangla
names; since engine 0.16.0 each exercise has one from
`data/lifestyle/raw/exercise_names_bn.csv`, written for this project and not
reviewed by a native-speaking clinician. The dataset's instructions stay
English in both languages. Its per-body-region injury ratings are read since
0.16.0, when the patient record gained injured regions (below).

To update a dataset:

1. Put the new raw export in the dataset's `raw/` folder and regenerate:
   `.venv\Scripts\python.exe scripts\convert_datasets.py` (never hand-edit the
   generated CSVs — fix the converter, which documents every decision).
2. Validate: `.venv\Scripts\python.exe scripts\validate_datasets.py` — checks
   types, ranges, ID formats, the frequency score, and referential integrity
   (every `recipe_ingredients.food_id` must exist in `bd_food.csv`), and
   writes a `validation_report.md` into each dataset folder.
3. Snapshot the version: copy the CSVs into the `snapshots/` folders with a
   dated name (e.g. `v1.0_2026-10-08.csv`).
4. Retrain the recommenders (below), then bring the review queue up to date:
   `.venv\Scripts\python.exe scripts\refresh_assessments.py` (add `--dry-run`
   to preview) regenerates every **pending** assessment with the current
   engine and data, audit-logs it, and backs up `health.db` first. Approved
   and rejected assessments are never changed. To start over instead, delete
   `health.db` and run `scripts\seed_db.py`.

`data/reference/*.yaml` (biomarker ranges, RDIs, contraindication rules) are
**real cited clinical constants**, not demo data — edit only with a citation.

## Food and recipe recommendation models

Foods and recipes are ranked as **separate sections** (`src/diet/matcher.py`),
each by its own trained model when one is available, otherwise by a
deterministic formula — same optional-and-gracefully-degrading shape as the
LLM features. The contraindication gate (`src/clinical/contraindication.py`)
is unaffected either way: it always runs first, and the models only ever
re-rank items the gate already allowed.

- **Foods** (per usual portion): only foods tagged `bangladeshi` (listed in FCTB 2013
  or used in a household recipe — 400 of 672) are recommended on their own,
  and seasonings, cooking aromatics (onion, garlic, ginger, chilli) and tea /
  coffee powder never appear in "top foods". A food's fit is multiplied by
  the share of a week's 21 main meals households eat it at
  (`src/diet/habits.py`, `meals_per_week`): every dish that uses it in a
  portion counts, at the meals-per-week midpoint of its frequency score from
  the recipe workbook's `Frequency_Scale` sheet, combined so overlapping
  dishes never pass 21. Rice is eaten at about 15 meals a week, potato 20,
  lentils and eggs 12, a fish one weekly curry uses 1.5, so a food eaten
  twice as often scores twice as high (engine 0.13.0; before that foods took
  the highest 1–10 score of their dishes, which put nearly every food at 3–6
  and let nutrient density pick catla, ash gourd and buttermilk over dal and
  eggs). Whole fruit, which no dish uses, takes the median, 0.7 meals a week,
  and is offered only if a household would buy it (engine 0.14.0, see "The
  week of meals" below).
- **Foods by condition** (`nutrition.condition_foods`, `src/diet/condition_foods.py`):
  for each of the patient's conditions, what to eat and what to avoid, shown
  on the patient's Meals page, the report and the review page. *Eat*: foods
  that are a "source of" one of that condition's nutrients by the EU claim
  thresholds (`data/reference/nutrient_sources.yaml`: 15% of the reference
  value per 100 g, fibre 3 g/100 g or 1.5 g/100 kcal), ranked like top foods
  (most-eaten first), taken from what the patient's whole gate allowed, and
  never a `high_fat` food (no saturated-fat data). *Avoid*: the foods and
  dishes carrying the tags that condition excludes in
  `contraindications.yaml`, the most commonly eaten first. A condition with
  neither (knee osteoarthritis) gets no entry; anaemia excludes nothing, and
  the page says so.
- **Recipes** (per serving): nutritional fit × household familiarity. The
  recipe dataset scores each dish 1–10 for how commonly it is cooked at home
  (10 = most common); the fit is multiplied by 0.25 + 0.75 × (score − 1)/9,
  so among dishes that suit the patient the common ones come first, and a
  dish that does nothing for the patient's targets is never lifted. A trained
  model's fit is multiplied exactly as the formula's is: the models learn
  what suits a patient, not how common a dish is.

### The week of meals

`src/diet/meal_plan.py` builds Saturday to Friday from the gated dishes:
breakfast is a staple with an egg or vegetable side; lunch is rice, dal, a
fish, meat or egg main and a vegetable; dinner is a staple, a main and a
vegetable; the snack is a fruit. Within a course the scorer above picks, and
the rules below keep the week to what an ordinary household eats (engine
0.14.0, after a review found the same breakfast every day, Haash-baash at
dinner and lychee in a November plan):

- **Everyday dishes first.** A dish the recipe dataset places "Nationwide"
  (`region_or_occasion`) and scores 4 or more for household frequency (a few
  times a month) is planned before any other. The patient's region is not
  recorded, so regional dishes (Haash-baash, a Sylheti duck and bamboo shoot
  curry; Mezbani beef; Chakma dishes of the Hill Tracts) and festive or
  occasional ones (scores 1–3) are planned only for a course with no
  everyday dish left at all. The physician's plan editor can add any of them.
  Each course still prefers a dish not served yet that week, then repeats
  one at most twice, three days apart.
- **Breakfast changes every morning.** The side alternates between an egg
  dish and a vegetable bhaji or curry and prefers one not yet served (the
  dataset tags only four egg dishes and potato bhaji for breakfast, which had
  made every breakfast ruti with egg or potato). Each breakfast staple is
  served on no more mornings than households eat it, spread through the
  week: ruti, "most days of the week" (5 meals), takes five mornings and
  leaves two to paratha, chira pulao, egg-stuffed paratha, rice-flour ruti or
  panta bhat. When a patient's breakfast staples have all had their mornings
  (no wheat leaves panta bhat and rice-flour ruti, once a week each), plain
  rice with an egg or a bhaji fills the rest. Dal stays at lunch.
- **Fruit a household buys, in season** (`src/diet/household_fruit.py`,
  `data/reference/household_fruits.yaml`). A fruit is offered by itself (the
  plan, "top foods", the condition lists) only if the national Household
  Income and Expenditure Survey names it among its fruit items (BBS HIES
  2016, food items 131–147; everything else is "Others") and it is grown in
  Bangladesh: orange, apple, pomegranate and grape are imported (Banglapedia)
  and left to the physician, the food table having no prices. The plan's
  fruit must also be harvested in the visit's month (Bangladesh time) by
  Banglapedia's months: banana and papaya all year, mango June–August,
  jackfruit June–September, litchi June–July, guava July–September, black
  berry July, pineapple mid-May to mid-June. A November plan therefore
  alternates banana and papaya. Fruits the source gives no months for
  (melons, palm fruit, hog plum, star fruit) appear in the lists but are not
  planned. Pomelo and jujube are survey "others" and are not offered;
  sapodilla is year-round but has no food-table row.
- **Meat and egg as households eat them** (engine 0.15.0,
  `data/reference/household_intake.yaml`). The week holds no more meat or egg
  than an average person in Bangladesh eats in a week: 7 × the HIES 2022
  national grams a day (BBS, Final Report, Table 5.2: meat 40.05 g, being
  beef 11.66, chicken and duck 26.17, mutton 1.28 and other 0.94; eggs
  12.73 g), so 280.4 g of meat and 89.1 g of egg. The planner counts the meat
  and egg ingredients of every dish at the servings it plans them (a staple
  at its largest portion, since its size is set after the meal's dishes) and
  takes a dish only while both stay within the week's figure; fish, dal or a
  vegetable dish then fills the course. Before 0.15.0 a week held fish at
  lunch and meat or egg at most dinners and alternate breakfasts. The figures
  are per person of every age, not per adult. A patient who eats no fish or
  meat is not held to the egg figure (the survey's average is for households
  that eat them, and egg and dal are then the main dishes). The plan reports
  the week's grams against both figures (`household_caps`); the physician's
  plan editor is not held to them.

The list a food model is judged on is the one the assessment ranks: both take
it from `src.diet.offered.offered_foods` (133 foods before a patient's own
exclusions). Until 2026-11-22 the training script kept its own copy of the
rule, which 0.14.0 had not updated, so the model was judged over 157 foods:
the 22 fruits this rule stopped offering and two livers (no serving may
exceed the vitamin A upper limit) as well
(`tests/test_household_fruit.py`).

A model scores an item for one patient: the nutrient targets, which nutrients
are emphasized, the patient's findings (anaemia, hypertension, diabetes, high
cholesterol) and the sodium limit. Both models are fitted under monotonic constraints, so more
of a nutrient never lowers a score and more sodium never raises one
(`tests/test_trained_models.py` checks this on the real food and recipe
tables). A plan's dishes are scored in a handful of batched calls: an
assessment takes about 0.15 s with the models, 0.08 s on the formula.

To train all three (the exercise model is below):
`.venv\Scripts\python.exe scripts\train_recommenders.py` (about 90 minutes on
16 cores since the search is nested: food 50, recipes 18, exercises 19;
`--only food`, `--only recipe` or `--only exercise` for one). Each model
is trained on a synthetic patient-archetype set built from the app's own cited
reference data (no real preference data exists yet): every reference-intake
group × every combination of findings × kidney disease or a high serum
potassium where it changes the emphasis, each scored under its full emphasis
and under the shorter lists the meal planner moves through as a day fills up.
Each patient type is built once (144 archetypes): women 51–70 and over 70 have
the same reference intakes, and kidney disease and a high potassium take
potassium out of the emphasis alike, so those combinations would otherwise be
built twice. Until 2026-11-22 they were (168 archetypes, 24 of them copies;
224 with 80 copies once 0.15.0 added the potassium rule), and a held-out
archetype could have its copy among the training ones
(`tests/test_nested_cv.py`). A
`RandomForestRegressor` and a `HistGradientBoostingRegressor` are tuned
(randomized search, grouped by archetype) alongside an untuned
`GradientBoostingRegressor` and a `LinearRegression` baseline, and compared
against the deterministic formula on patient archetypes held out of training,
by **nested cross-validation**: each of five outer folds holds a fifth of the
archetypes out and runs the search again on the rest (three grouped inner
folds, eight candidates per model), so the archetypes a tuned model is judged
on took no part in choosing its hyperparameters, or in choosing which tuned
model to keep (Varma & Simon 2006, BMC Bioinformatics 7:91). The shipped model
comes out of the same search run once more on every archetype.
The models are judged as they are used — one patient, one list — over the
items the app actually ranks (the 133 offered foods, the 207 plannable
dishes): the Spearman correlation with the noise-free
label and, in brackets, how much of a model's top ten the label also ranks in
its own top ten.

| Model (held out by patient type) | Food | Recipe |
|---|---|---|
| `HistGradientBoostingRegressor` (shipped) | **0.999** (0.98) | **0.998** (0.95) |
| `RandomForestRegressor` | 0.987 (0.97) | 0.977 (0.87) |
| `GradientBoostingRegressor` (untuned) | 0.974 (0.94) | 0.986 (0.88) |
| deterministic formula | 0.833 (0.76) | 0.806 (0.72) |
| `LinearRegression` | 0.518 (0.57) | 0.462 (0.31) |

Before 2026-11-17 one search ran over every archetype and the evaluation then
held out archetypes that search had already scored its candidates on. The
script still works out that figure beside the nested one
(`nested_cv.tuned_on_all_archetypes` in the metrics file), so the size of the
optimism is on record: at most 0.0003 either way. Food 0.9986 nested and
0.9987 the earlier way, recipes 0.9981 and 0.9979, exercises 0.9864 and
0.9867. In every fold of all three the search kept
`HistGradientBoostingRegressor`. What each fold's search chose and how it
scored are in `thesis/results/<kind>_recommender_nested_cv.csv`.

The models were retrained on 2026-11-22 for engine 0.16.0, and the food and
recipe models again after the two fixes above (each patient type once; the
food list the app offers). Before the fixes the same data gave the shipped
models 0.9985 (food) and 0.9983 (recipes) and the formula 0.843 and 0.813:
removing the copies lowered the recipe model's figure by 0.0002, and the food
model's, with its list changed as well, rose by 0.0001. The
recipe model's search now settles on 31 leaves and 500 iterations without L2
regularization (before: 63 leaves, 300 iterations, L2 1.0); the food model's
hyperparameters are unchanged.

These figures are not comparable with the 0.957 / 0.914 this table showed
before engine 0.8.0. Those were one correlation pooled over every row of every
patient and all 672 foods, so they also counted telling one patient's scores
from another's, and spices from everything else.

Writes `data/models/{food,recipe}_recommender.joblib` (regenerable, but
committed so a deployment built from GitHub ranks with them: retrain, then
commit them again), `..._metrics.json` (tuned hyperparameters and
permutation feature importance, for the thesis record) and
`thesis/results/{food,recipe}_recommender_comparison.csv` with
`..._nested_cv.csv` beside it. A model that does
not rank held-out patients better than the formula is not saved, and the
model from an earlier run is removed, so the app scores with the formula. Every
assessment records which backend produced each section:
`result.nutrition.scoring_backend` (foods) and `recipe_scoring_backend` are
`"ml"` or `"linear"`. See `notebooks/04_recommender_training.ipynb` for the
thesis figures.

**Known limitation:** the labels are synthetic. The models learn a
hand-written suitability function (the formula plus saturation caps, a
heme-iron bonus, a sodium penalty and food-group priors by finding — see
`compute_food_label()` in the training script), so the table says how
faithfully a model recovers that function for patient types it has not seen,
not whether patients or physicians prefer its rankings. Labels from real use
(which planned dishes physicians replace at review, for instance) do not
exist yet.

### Exercise model

Each group of the exercise prescription (aerobic, strength, flexibility,
balance) is ranked the same way: by `data/models/exercise_recommender.joblib`
when present, otherwise by the formula in `src/lifestyle/ranking.py` (needs
no modification for the patient's conditions or age, at the patient's level,
no equipment to buy, a dose and a video in the source). Either way it only
orders what the gate and the plannable rules allowed. The label adds what a
guideline singles out for a patient, read off traits the converter derives
from the dataset's own notes: pelvic floor training and the pregnancy-guide
exercises in pregnancy (2019 Canadian guideline, ACOG 804), quadriceps and
hip strengthening and low-impact activity with knee osteoarthritis (OARSI
2019), walking after meals with diabetes, no held positions with
hypertension, gentler aerobic work with anaemia, falls-prevention work from
65 (Cochrane 2019, WHO 2020), low-impact work with obesity. It is trained on
1,120 patient types (sex and age, pregnancy, every combination of four
conditions, fitness level and starting intensity, obesity), each put through
the app's own gate, and judged within each group of a held-out patient type
(top-3: the prescription lists 2-4 per group):

| Model (held out by patient type) | Exercise |
|---|---|
| `HistGradientBoostingRegressor` (shipped) | **0.986** (0.99) |
| `GradientBoostingRegressor` (untuned) | 0.930 (0.91) |
| `RandomForestRegressor` | 0.897 (0.87) |
| `LinearRegression` | 0.859 (0.83) |
| deterministic formula | 0.770 (0.54) |

The same limitation holds: the label is a hand-written function of cited
guidance, so the table says how faithfully the model recovers it, not how
patients or physicians judge the plans. `tests/test_trained_exercise_model.py`
checks the shipped model on real patients: nothing gated or unplannable is
planned, pelvic floor work appears in pregnancy and quadriceps or hip
strengthening with knee osteoarthritis, and its scores move as its monotonic
constraints say.

## Workflow (what the app does)

1. **Intake** — create a patient, then a visit with weight + biomarkers
   (fasting glucose, blood pressure, hemoglobin; since engine 0.15.0 also
   HbA1c, serum creatinine or eGFR, serum potassium and a lipid profile).
   Optionally upload a lab report image to prefill the form via OCR. The patient record also holds
   what the plan depends on: diagnosed conditions, pregnancy and trimester,
   daily activity, and the foods the patient does not eat (vegetarian, no
   beef, allergies…). Beyond those ticks, single foods and dishes can be
   searched for and left out for that patient: a food goes in every form the
   food table has it in, with every dish that uses it, and neither the
   planner nor the plan editor brings it back. Since engine 0.16.0 the record
   also holds the body regions where the patient has an injury or pain now
   (neck to foot, the exercise dataset's 12 regions). The record can be edited
   later; a plan still awaiting review is rebuilt from the edited record.
   High cholesterol is one of the
   conditions ticked there, or comes from the visit's lipid profile (below):
   its plan leaves out every dish cooked in a solid fat — ghee, butter,
   vanaspati, margarine, coconut or palm oil — and favours fibre. The food
   table has no saturated fat or cholesterol values, so neither is counted,
   and the review screen says so. The record also holds the pre-exercise
   screening and, for a patient who will fast, the Ramadan answers (both
   below).
2. **Engine** — the deterministic engine immediately computes BMI (WHO Asian
   cutoffs), risk flags, derived conditions, nutrient targets (RDI by age
   band + emphasis from lab findings and recorded conditions), two
   gate-filtered rankings — **foods** and **home recipes**, separately — a
   week of meals with each day's cooking salt set to stay under the sodium
   limit, and an ACSM FITT-VP exercise prescription: aerobic, strength and
   flexibility work, and balance training from 65 (WHO 2020), each group
   ranked after the gate and picked for variety from exercises done at home
   at the patient's fitness level (beginner exercises only when the plan
   starts light), each with its dose, method, easier version, the dataset's
   notes for the patient's conditions and a demonstration video. Stored as a
   **pending** assessment.
   Since engine 0.15.0 (see "Measured conditions and the rules added in
   0.15.0" below): kidney disease from an eGFR below 60, high cholesterol
   from the lipids, diabetes from HbA1c as from glucose; the potassium,
   protein, pregnancy, tea and lying-on-the-back rules; the week's meat and
   egg; the ACSM pre-exercise screening and the IDF-DAR Ramadan score.
   Since engine 0.16.0: folate counted, and the injured regions' exercise
   rule (see "Data and injuries in 0.16.0").
3. **Review** — the physician sees the queue, inspects the full assessment,
   and approves / edits / rejects. Before approving, the physician previews
   the patient's report (`POST /review/{id}/wording`): it is written from
   the plan as they have it, edits and comment included, in English and
   Bangla, by the LLM when one is configured and otherwise by the template,
   and shown to them to read. An approval names that wording and releases
   exactly it; change the plan, the comment or the patient's name afterwards
   and the report must be previewed again (the API answers 409 otherwise).
   Where the engine worked from an
   assumption, emphasized something that is not safe for everyone or could
   not count what matters (no trimester recorded, a patient under 19,
   potassium for hypertension, saturated fat for high cholesterol, exclusions
   that leave meals without a course), the review screen says what to check
   first. Every decision is written to the
   append-only audit log.
4. **Report** — only after approval, `GET /report/{visit_id}?lang=bn|en`
   returns the patient report: the wording approved with the plan, the same
   on every request. Reports approved before migration 0006 kept no wording
   and show the standard wording of the approved plan. The screening, the
   Ramadan score and the cautions are the physician's and never reach the
   patient (`report_template.STAFF_ONLY`).
   **Re-issue.** A plan approved under an older engine stays as it was
   signed off; the report says which engine made it. On the patient page the
   physician can rebuild it on the current engine
   (`POST /patients/{id}/visits/{visit_id}/reissue`): a new visit with the
   same weight and laboratory values (`reissue_of_visit_id` names the
   visit they came from) is assessed from the record as it is now and queued
   for review like any other. The patient keeps reading the approved plan
   (the latest approved visit) until the new one is approved; only an
   approved plan from an older engine can be rebuilt, one rebuild at a time,
   and the rebuild goes to the audit log (`visit.reissue`).
5. **Today** — the patient portal's daily task list (`/patient/today`, built
   for phones first): today's meals from the approved week plan and the
   exercise groups due today, each ticked off when done, with a streak of
   days on which every task was done and the last seven days at a glance.
   The prescription gives days a week, not days; `src/lifestyle/schedule.py`
   spreads each group over the Saturday-to-Friday week (strength never on
   consecutive days, ACSM). Ticks are kept per patient per day
   (`daily_task_logs`, `GET/PUT /me/tasks`, `src/api/daily_tasks.py`), only
   today can be changed, and "today" is the clinic's day (UTC+6,
   `CLINIC_UTC_OFFSET_HOURS`). Nothing in the engine reads them.

### Measured conditions and the rules added in 0.15.0

Each rule is in a cited reference file; the review screen says what to check
first wherever a rule rests on one value or cannot do what its guideline asks.

- **Kidney function** (`data/reference/biomarker_ranges.yaml`,
  `src/clinical/kidney.py`). An eGFR is banded on KDIGO 2024's GFR
  categories; G3a to G5 (below 60) make the kidney condition. A creatinine
  with no eGFR is turned into one with the 2021 CKD-EPI equation, which has
  no race term (KDIGO Practice Point 1.2.4.2); a laboratory's own eGFR is
  used as printed. KDIGO does not take one value as chronic kidney disease,
  so when the eGFR alone made the condition the review screen says so. With
  kidney disease it also gives the plan's protein in g per kg against
  KDIGO's 0.8 g/kg a day (Recommendation 3.3.1.1) and 1.3 g/kg ceiling; the
  planner does not limit protein.
- **Potassium in kidney disease.** KDIGO 2024 favours plant-rich eating in
  CKD and does not endorse restricting fruit and vegetables (section
  3.11.5), but limits potassium-rich foods with a high potassium (Practice
  Point 3.11.5.2; hyperkalaemia as potassium above 5.0 mmol/L). So a serum
  potassium above 5.0 (or high potassium recorded on the patient) together
  with kidney disease takes out the foods tagged `high_potassium`: a
  vegetable, fruit or pulse with 200 mg or more per 100 g, and a dish in
  which those give 200 mg or more a serving (National Kidney Foundation,
  "200 mg or more per serving"). NKF's list also holds meat and fish, and 175
  of the 207 plannable dishes give 200 mg a serving, so whole dishes could
  not be held to it; meat and fish stay, their amount being the protein
  advice's. The rule leaves 33 fish, 20 vegetable and 19 meat dishes but no
  dal, and the review screen says so and gives the week's potassium. With
  kidney disease and no potassium value the produce stays and the screen
  lists the plan's high-potassium dishes; a high potassium without kidney
  disease stops the potassium emphasis only. Food-table potassium is raw:
  leaching in cooking is not counted.
- **Lipids** (ATP III). LDL 160 mg/dL or more, or total cholesterol 240 or
  more, makes high cholesterol; a borderline LDL is a caution, since ATP III
  sets the goal by risk category (below 100 with diabetes) and the engine
  counts no risk factors. Triglycerides of 500 or more call for a very
  low-fat diet first, which this plan is not; the screen says so.
- **HbA1c** is banded as fasting glucose is (ADA 2024: 5.7–6.4% prediabetes,
  6.5% or more diabetes range).
- **Pregnancy** emphasizes iron and protein, whose reference intakes rise
  most (27 mg and 71 g a day), and so has foods to eat as well as to avoid;
  it is a life stage in `deficiency_map.yaml`, not a finding, so the trained
  models are not told of it and did not need retraining. Exercises done lying
  on the back stay in the first trimester (with the dataset's "modify" note)
  and leave the plan from the second, or when no trimester is recorded
  (population `pregnant_after_first_trimester`; NHS, ACOG 804). Until
  0.15.0 they were out in every trimester.
- **Anaemia: tea between meals.** Tea taken with a meal lowers the non-haem
  iron absorbed from it (Disler et al., Gut 1975); an hour's gap halved the
  effect in a stable-isotope trial (Ahmad Fuzi et al., Am J Clin Nutr 2017).
  The patient is told so with the anaemia foods; nothing leaves the plan.
- **Pre-exercise screening** (`src/lifestyle/screening.py`,
  `data/reference/exercise_screening.yaml`). The 2015 ACSM algorithm, from
  three answers on the record: regular exercise, known cardiovascular
  disease (diabetes and kidney disease come from the record and the visit)
  and symptoms. Where it asks for medical clearance before any exercise (no
  regular exercise with known disease, or any symptom), the plan starts light
  and the review screen says approving it is that clearance; the "before
  vigorous" branch needs nothing, as vigorous work is never planned. An
  unscreened patient gets a caution to ask.
- **Ramadan** (`src/clinical/ramadan.py`, `data/reference/ramadan_risk.yaml`).
  For a patient with diabetes who will fast, the IDF-DAR 2021 risk score
  (Table 2 of the guideline): HbA1c and eGFR from the visit, pregnancy from
  the record, the other twelve answers from the record. Low 0–3, moderate
  3.5–6, high above 6, each with the guideline's advice; unanswered elements
  count 0 and are listed, so the score is then the least the patient could
  have. Only the physician sees it, and the meal plan is not changed.

### Data and injuries in 0.16.0

- **Folate.** FCTB 2013 reports folate for 296 of its 381 foods; the
  compiled 700-food file had dropped the column, so `folate_ug` was 0 for
  every row and folate was left out of every plan (`untracked`). The food
  table now takes each row's folate from its own table and code: FCTB's
  "Folate" column, read from the PDF by character position; IFCT 2017's
  total folates (from the `ifct2017` npm package, whose other values agree
  with the compiled file in all 2,058 shared cells); USDA SR28's folate DFE
  for the 23 USDA rows. Nothing is borrowed from another food: 416 of the 672
  foods have folate above 0 (289 of the 400 that are recommended on their
  own). Folate is therefore counted in coverage and in the emphasis the
  anaemia finding and pregnancy always listed it in (RDA 400 µg DFE, 600 in
  pregnancy, `rdi_values.yaml`).
- **Dried fish.** Dried fesha's minerals had been filled from IFCT's fresh
  Indian anchovy (another species, at 78% water against 10%): its 212 mg
  sodium was a fresh-fish value, and its calcium (37 mg) far from a whole
  dried fish's. Dried silver pomfret had no minerals, so the salt ration
  counted no sodium in Dried Pomfret Bhuna. Both now take the minerals of
  FCTB's fresh row of the same fish, moved to their own water content (the
  FAO/INFOODS dry-matter conversion): fesha 182 mg sodium and 1,609 mg
  calcium per 100 g, so Dried Anchovy Bhorta gives 334 mg calcium a serving;
  pomfret 504 mg sodium, which makes it `high_sodium`, and Dried Pomfret Bhuna
  inherits that tag (a quarter or more of the dish), so the gate leaves it
  out for hypertension. FCTB's ash shows its dried samples were not salted;
  salted shutki carries far more sodium than the table says.
- **Bel and kodbel.** FCTB calls bel (*Aegle marmelos*) "Wood apple" and kodbel
  (*Limonia acidissima*) "Elephant apple", as Bangladeshi English does. The
  Bangla names follow the species and are right; but the compiler filled bel's
  vitamins from IFCT's "Wood apple", which is kodbel. They now come from
  IFCT's bael fruit (the same species): vitamin C 6.1 mg, not 22.2 mg.
- **Injuries** (`data/reference/contraindications.yaml` `injuries`). The
  exercise dataset rates every exercise safe, modify or avoid for an injury at
  each of 12 body regions. An "avoid" is the tag `injury_<region>`, which the
  gate excludes for a patient with an injury recorded there (knee: 31
  exercises, shoulder 29, forearm, wrist or hand 21...; the dataset rates
  nothing "avoid" for the neck, upper back, waist or hip, so there only the
  "modify" rule applies). A "modify" stays,
  ranks lower (the formula's modify penalty) and starts in its easier
  version, with a line to keep to a range that does not hurt and stop if it
  hurts (AAOS OrthoInfo: "You should not feel pain during an exercise"). The
  ratings are the dataset author's; no clinician has reviewed them.
- **Models retrained** (2026-11-22). Folate now counts in the emphasis, so
  the three models were retrained, which also brought in the 0.14.0 and
  0.15.0 rules they had not been trained under. Two faults in how they were
  judged were fixed on the way (see "Food and recipe recommendation models"): each patient
  type is built once, and the food model is judged on the foods the app
  offers.
- **Saturated fat and cholesterol** are still not in the food table.
  `scripts/check_fat_coverage.py` measures how far the same tables could
  supply them (`thesis/results/fat_coverage_summary.csv`, one row per food in
  `fat_coverage_by_food.csv`). FCTB reports fatty acids for 42 foods only,
  but matched by species to IFCT 2017 or USDA SR28, ingredients with a
  saturated-fat candidate carry a median 99.6% of each recipe's fat, and 188
  of the 250 recipes have 95% or more of their fat covered. Cholesterol is
  thinner: 70 of the 254 animal foods have no match, most of them small
  indigenous fish. A species match is a candidate, not a value: the form
  (raw, dried, cooked) and the portion of each still have to be checked by
  hand before the high-cholesterol rule could count saturated fat.

## Tests

```powershell
.venv\Scripts\python.exe -m pytest      # engine and API
cd dashboard; npm test                   # dashboard display helpers
```

`tests/test_lab_rules.py` holds the 0.15.0 rules (kidney function and
potassium, lipids, the meat and egg caps, the pre-exercise screening, the
Ramadan score, re-issuing a plan); `tests/test_exercise_plan.py` the 0.16.0
injury rule (each region removes what the dataset avoids there, an injured
patient is never planned one, a modify starts easier, the API and the plan
editor), and `tests/test_contraindication.py` keeps the dashboard's injury
words in step with the reference file. `tests/test_report_wording.py` holds the
report to the wording the physician approved, and `tests/test_nested_cv.py` holds the model comparison to its
nesting (no outer fold's archetypes reach that fold's search, and no archetype
is a copy of another); `tests/test_household_fruit.py` holds the food model to
being judged on the foods the app offers.
`tests/test_risk_scoring.py` is the threshold validation table (doubles as the
thesis validation table — exported to CSV by `notebooks/03_results_figures.ipynb`).
The Python suite runs against a throwaway database, never your `health.db`,
and on the deterministic scorers; `tests/test_trained_models.py` and
`tests/test_trained_exercise_model.py` run the same rules through the trained
recommenders when `data/models/` has them and are skipped otherwise.

`.github/workflows/ci.yml` runs both suites, the dashboard lint and a
production build on every push to `main` and every pull request.

## Evaluation on synthetic patients (gate ablation and plan audit)

`scripts/evaluate_plans.py` puts a grid of 896 synthetic patient types (the
seven reference-intake groups × every combination of diabetes, high blood
pressure and anaemia, given as lab values, and high cholesterol, kidney disease
and knee osteoarthritis, recorded × two body sizes) through
`build_assessment`, under the trained models and under the formula:

```powershell
.venv\Scripts\python.exe scripts\evaluate_plans.py              # about 13 minutes
.venv\Scripts\python.exe scripts\evaluate_plans.py --limit 20   # a quick check (_sample files, not kept)
.venv\Scripts\python.exe scripts\evaluate_plans.py --facts-only # the dataset counts the paper quotes
```

- **Gate ablation.** Each patient is assessed again with the contraindication
  gate replaced, inside the script only, by one that excludes nothing, and every
  output is checked for items the patient's real exclusions name. The app itself
  has no way to switch the gate off; `tests/test_evaluate_plans.py` checks that
  the script's switch is always restored. Result on 2026-11-22 (engine
  0.16.0, the retrained models): with the gate, 0 of 244,992 items; without it, high-sodium dishes
  (three everyday meat curries) entered the week of all 448 patients with high
  blood pressure under both rankers (1.7 lines a week with the models, 1.4 with
  the formula, the meat cap keeping the count down), and, under the formula, the
  suggested dishes of 48 of the 64 pregnant ones; exercises rated avoid reached
  up to 12.5% of patients with knee osteoarthritis, aged 65+ or pregnant at
  intermediate or advanced fitness (only where no lab value was abnormal: a
  high-risk finding starts light), and one exercise done lying on the back
  reached 8 of the 128 second-trimester patients under the formula. For every
  other rule something else in the engine already kept the items out (no
  high-sugar dish or liver serving is ever planned, everyday dishes come first).
  The grid gives no potassium, eGFR or lipid values and no injuries, so the
  0.15.0 lab rules are tested in `tests/test_lab_rules.py` and the 0.16.0
  injury rule in `tests/test_exercise_plan.py`, not here.
- **Plan audit.** Every planned week against fixed targets: 0 of 6,272 days
  over 2,000 mg sodium (salt cut below the recipes' on 84%), 95.2% of days
  within ±10% of the energy target, no week over the HIES meat or egg figure
  (median 203 g of meat and 73 g of egg a week), 42 different non-staple dishes
  every week, no empty course; protein, fibre, zinc and vitamin C met for every
  patient with the models, iron for 85.0% (45% in pregnancy, 50% for women aged
  30), folate for 29.0% (none in pregnancy; it counts only the foods whose own
  table reports it), calcium and vitamin A for none.

Writes `thesis/results/dataset_facts.csv`, `gate_ablation_*.csv` and
`plan_audit_*.csv`, and the figures `thesis/figures/gate_ablation.png` and
`plan_audit.png` (`scripts/plot_evaluation.py`, also called from notebook 03;
needs the `analysis` extra: `pip install -e ".[analysis]"`). The paper draft
that reports them is in `thesis/paper/`.

## Project layout

```
data/          datasets (schema.md + snapshots + validation reports) and cited reference YAMLs
data/models/   trained food, recipe and exercise recommender artifacts (committed for deployment; regenerable — see scripts/train_recommenders.py)
src/clinical   deterministic rules: BMI, risk scoring, deficiency → targets, contraindication gate
src/diet       food DB, recipe nutrition (computed from ingredients), matcher, meal plan, recommender (ML backend)
src/lifestyle  exercise DB, ranking (formula + optional trained model), ACSM FITT-VP prescription, intensity scaling
src/ocr        local lab-slip reading: RapidOCR + rule-based biomarker parser (prefill only)
src/llm        Claude OCR (optional) + report phrasing before approval (env-gated; app fully works without it)
src/api        FastAPI: intake, review, report (403-gated), patients
src/db         SQLAlchemy models: Patient, Visit, Assessment, Approval, AuditLog; Alembic migrations
src/core       config, logging, append-only audit helpers
dashboard/     Next.js physician UI
tests/         validation tables + gate/isolation tests + synthetic fixtures
scripts/       convert_datasets.py, validate_datasets.py, seed_db.py, train_recommenders.py, evaluate_plans.py + plot_evaluation.py
notebooks/     dataset audit, cross-validation, thesis figure export, recommender training
thesis/        paper (draft) / related_work / diagrams / figures / results
```
