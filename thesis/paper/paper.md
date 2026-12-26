---
title: "Physician-approved diet and exercise recommendations from Bangladeshi home dishes: a rule-based design with a hard contraindication gate, evaluated on synthetic patients"
author: "TODO(author): authors, affiliations, supervisor and corresponding author"
date: "Working draft, 26 December 2026"
bibliography: references.bib
---

<!--
Working draft. Read thesis/paper/README.md first: it lists the decisions
still open (venue, format, citation style, authors), how every number here
was produced, and the TODOs that must be cleared before submission.
Citations use pandoc keys ([@key]) resolved from references.bib, so the
citation style is a build option, not an edit.
-->

## Abstract

**Background.** Diet-related conditions are common in Bangladesh, and physicians there have
little time for individual advice. Diet recommender systems rarely use local dishes, rarely
handle several conditions at once, and do not require a clinician to approve each plan. Large
language models (LLMs) write fluent advice but are not reliable enough to make clinical
decisions.

**Objective.** To describe a system that prepares a week of meals, ranked food and recipe lists
and an exercise prescription for Bangladeshi patients for physician approval, with every
clinical decision made by cited rules, and to evaluate its design properties on synthetic
patients.

**Methods.** The engine places laboratory values in guideline bands, removes contraindicated
foods, dishes and exercises with a hard tag-based gate before any ranking, ranks what remains
with monotonic gradient-boosting models (or a deterministic formula when no model is present),
plans a Saturday-to-Friday week of home dishes with each day's cooking salt fitted under
2,000 mg of sodium, and prescribes exercise following the FITT-VP method of the American
College of Sports Medicine. An optional LLM only phrases the patient's report, before approval,
and the physician approves the exact wording. Three properties are enforced by automated tests.
We assessed 896 synthetic patient types (seven age, sex and pregnancy groups; every combination
of six conditions; two body sizes) with the production engine to (1) count, with the gate
switched off, how many excluded items reached each output, (2) audit each planned week against
fixed targets, and (3) measure, by nested grouped cross-validation, how faithfully the
re-ranking models reproduce the synthetic function that labelled their training data.

**Results.** With the gate on, none of the 244,992 items in 1,792 assessments carried an excluded
tag. With it switched off, high-sodium dishes entered the week of all 448 patient types with high
blood pressure under both rankers, and exercises rated avoid entered the prescription for up to
12.5% of the patient types with knee osteoarthritis, aged 65 and over or pregnant, at intermediate
or advanced fitness only; for the other rules, other parts of the engine already kept the excluded
items out. No planned day exceeded 2,000 mg of sodium (6,272 patient-days), 95.1% of days were
within 10% of the energy target, no week held more meat or egg than the national household survey's
weekly figure, and every week served 42 different non-staple dishes. Targets for protein, fibre,
zinc and vitamin C were met for every patient type with the trained models, iron for 86.2%, vitamin
A for 78.6% (12.3% without the vitamin A of one small fish, mola), calcium for 34.6% and folate for
29.9% (counted only where the food table reports it). The shipped models reproduced their labelling
function with Spearman correlations of 0.998 (foods), 0.997 (recipes) and 0.982 (exercises), against
0.84, 0.79 and 0.77 for the formula.

**Conclusions.** On synthetic patients the design properties held, and the ablation located where
the gate is the only barrier between an excluded item and a plan. The results say nothing about
clinical benefit, physician agreement or patient acceptance; a blinded rating study with Bangladeshi
physicians and dietitians is the next step.

**Keywords:** clinical decision support; diet recommender system; contraindication; human
oversight; large language models; synthetic data; Bangladesh

## 1 Introduction

Diet-related conditions are a large and growing burden in Bangladesh. An estimated 13.9 million
adults had diabetes in 2024, and 39.1% of them did not know it [@idf2025]. The 2022 Bangladesh
Demographic and Health Survey measured diabetes in 17% of women and 15% of men aged 18 and over,
and high blood pressure in 23% of women and 17% of men [@bdhs2022]. In the 2018 WHO STEPS survey,
adults ate a mean of 9.0 g of salt a day, and 89.6% ate fewer than five servings of fruit and
vegetables a day [@steps2018]. Changing what a patient eats and how active they are is central to
managing these conditions, but individual advice takes time that the health system does not
have: Bangladesh has about seven medical doctors per 10,000 people [@who_gho_doctors], and its
average primary-care consultation, 48 seconds, was the shortest of the 67 countries in a
systematic review [@irving2017].

Phone-based programmes have been tried. In the DMagic trial, voice messaging had no effect on
diabetes and intermediate hyperglycaemia, while community groups did [@fottrell2019], and for
rural adults with high blood pressure, text messages added nothing over health education alone
[@jahan2020]. One reading of these results is that a digital tool may contribute more when it
supports a health professional than when it sends general advice straight to patients.

Diet recommender systems could prepare such support, but the field has gaps that matter here. A
2026 scoping review of diet recommenders for people with chronic conditions kept 15 systems: none
had been tested in a randomised trial, accuracy was the most common evaluation criterion, and
dietitians checked the recommendations in only three evaluations [@dong2026]. The systems closest
to this work remove unsuitable items before choosing among the rest
[@agapito2018; @stefanidis2022; @yeratoledo2019], but they use foods from other countries, cover a
few conditions, and do not require a clinician to approve each plan before the user sees it.
LLMs are an obvious alternative and an obvious risk. They followed neither diagnostic nor
treatment guidelines in a clinical decision-making study [@hager2024]; ChatGPT's dietary advice
for non-communicable diseases was appropriate in 55.5% to 73.3% of cases and became contradictory
or inappropriate for patients with several conditions [@ponzo2024]; and errors appeared even when
an LLM only rewrote clinical text for patients [@zaretsky2024]. WHO guidance states that humans
should remain in control of health-care systems and medical decisions [@who2021].

This paper describes a system built on those constraints and evaluates its design on synthetic
patients. A physician enters a patient's weight, fasting glucose, blood pressure, haemoglobin and,
where measured, HbA1c, kidney function, potassium and lipids, together with the patient's
conditions and the foods the patient does not eat. The
engine prepares a week of meals from Bangladeshi home dishes, ranked lists of suitable foods and
recipes, foods to eat and avoid for each condition, and an exercise prescription. The physician
edits the plan, reads the exact report the patient will receive, in English and Bangla, and
approves or rejects it; the patient sees nothing before approval. The contributions are:

1. **An architecture in which the clinical path contains no learned or generative component that
   can add an item.** Every clinical decision is a deterministic rule with a cited threshold; a
   hard contraindication gate removes items before any ranking; trained models only re-order what
   the gate allowed; and an LLM, when one is configured, only phrases a report whose exact wording
   the physician approves. Each property is enforced by an automated test.
2. **Bangladeshi datasets for the task:** 672 foods, 250 home recipes whose nutrition is computed
   from their ingredients, and 408 exercises rated safe, modify or avoid for named conditions, with
   every correction to the sources logged.
3. **A simulation study of the design on 896 synthetic patient types:** a gate ablation that
   locates where the gate is the only barrier between an excluded item and the patient, an audit
   of every planned week against fixed targets, and a measurement of how faithfully the
   re-rankers reproduce the function that labelled their training data.

No real patient has used the system. Nothing in this paper shows a health outcome, physician
agreement or patient preference; Section 7 sets out what the evaluation does and does not show.

## 2 Related work

The literature for this section was searched and checked against primary records in November
2026 (Crossref, OpenAlex, Europe PMC, PubMed, arXiv and publisher pages). IEEE Xplore and DBLP
could not be searched directly and the search was not systematic, so every statement below that
no system was found doing something is a result of this search, not proof of absence.

**Diet recommenders for chronic conditions.** Reviews describe a field dominated by diabetes and
by offline evaluation [@dong2026; @yera2023; @decroon2021]. The closest systems separate what is
allowed from what is preferred. DIETOS filters single foods for chronic kidney disease, high
blood pressure and diabetes with guideline flowcharts built with clinicians, and was tried with
20 patients with kidney disease [@agapito2018]. PROTEIN AI Advisor rejects meals that conflict
with a user's profile with fuzzy expert rules before a weekly-plan optimiser [@stefanidis2022].
Yera Toledo et al. remove foods with a weighted multicriteria pre-filter before an integer
program builds a daily plan [@yeratoledo2019], and Papastratis et al. train a generative model
towards nutritional targets for virtual and real profiles [@papastratis2024]. Gate-then-rank is
therefore not new. What differs here is the gate's kind and its enforcement: the pre-filters
above are weighted scores, fuzzy inference or labels, in which one criterion can offset another,
whereas this system's gate is a set of hard exclusions, each with a cited rule, that runs before
any ranker and is checked by a test. Sodium is usually a per-day threshold or a low-salt label;
we found no recommender that budgets the cooking salt of each day. Linear programming on US diets
found 2,300 mg of sodium a day compatible with nutrient adequacy only with large dietary change
and 1,500 mg a day infeasible [@maillot2012], which is why a sodium ceiling needs a planning
mechanism rather than a filter alone.

**Clinicians, LLMs and oversight.** Clinician roles in diet systems are narrower than approval of
each plan. In Sinedie, rules from clinical guidance prescribe diet for gestational diabetes while
physicians decide insulin [@caballeroruiz2017]; in MAI-DIET, a rule-based module computes
Mediterranean plans and an LLM performs operator-supervised tasks, and 103 professionals rated
acceptability [@divanis2026]. Hard constraints placed inside an LLM pipeline still leave
violations: NutriOrion, which injects contraindications as constraints during generation,
reported a remaining drug-food interaction violation rate [@wu2026], and in FITTER, removing a
deterministic audit-and-repair step reduced safety-constraint compliance [@li2026]; both are
preprints. Physician review is itself fallible. Physicians who edited LLM-drafted replies stayed
close to the drafts' content [@chen2024], radiologists' accuracy fell when an AI suggestion was
wrong [@dratsch2023], and a systematic review describes automation bias and its mitigators,
including the provision of information rather than recommendation [@goddard2012].

**Exercise prescription.** The American College of Sports Medicine describes prescription with
the FITT-VP framework [@acsm2021]. The EXPERT tool encodes literature-based dosing and safety
rules for cardiovascular disease and its risk factors, at the level of the condition
[@hansen2017], and P3-EX adds a medical-clearance step before a clinician prescribes
[@chen2025]. We found no system that rates each exercise as safe, needing modification, or to be
avoided for named conditions, as the dataset used here does.

**Bangladesh and South Asia.** FoodNetBD compiles 600 Bangladeshi foods from the same three
composition sources and tags them by condition; it is a dataset, not a recommender [@suma2026].
India's food composition database pairs its composition table with over a thousand recipes and
documents how hard it is to match recipe ingredients to retention factors [@vijayakumar2024].

In short, earlier diet systems either constrain learned models with expert rules without
clinician sign-off, or put clinicians over generated content without deterministic clinical
logic. This system joins the two, for Bangladeshi home dishes and several conditions at once.

## 3 System design

### 3.1 Architecture and workflow

The system has three layers (Figure 1). A web dashboard (Next.js) has one portal per role: an
administrator approves doctor accounts and reads the audit log; a doctor registers patients,
enters visits, reviews plans and approves reports; a patient reads approved reports and follows a
daily checklist. A backend API (Python, FastAPI) holds the clinical engine, the review and
approval workflow, and the report wording. A SQL database stores patients,
visits, assessments, approvals and an append-only audit log, beside the datasets, the cited
reference files and the trained models. Each patient belongs to one doctor, and other doctors
cannot open the record.

<!-- TODO(figure): Figure 1, architecture. The Phase-I report's Figure 1
(thesis/phase1_report/phase1_report.html) can be redrawn for the venue's
format and saved in thesis/diagrams/. -->

A visit moves through five steps. (1) Intake: the physician enters the values. (2) The engine produces an
assessment: findings, nutrient targets, food and recipe rankings, foods to eat and avoid per
condition, a week of meals and an exercise prescription. (3) The assessment waits in the doctor's
review queue, highest risk first. (4) The physician reads the plan beside its coverage of each
daily nutrient target, edits it where needed, previews the report's wording and approves or
rejects it. (5) After approval the patient can open the report, the week of meals,
the recipes, the exercise plan and a daily checklist. Every assessment, edit, report wording and
decision is written to the audit log. An assessment takes about 0.18 s with the trained models and
0.09 s with the formula. An approved plan stays as it was signed off when the engine changes; the
physician can rebuild it on the current engine as a new visit holding the same values, which goes
through review like any other while the patient keeps the approved plan.

### 3.2 Three guarantees

The design rests on three properties, each enforced by an automated test that runs on every
change (Section 6.2).

1. **Clinical logic never depends on an LLM.** The clinical, diet and lifestyle modules may not
   import the LLM module; a test scans their source for such imports.
2. **Contraindicated items never reach recommendations.** The gate removes every item carrying an
   excluded tag before any ranking, and the models only re-order what it allowed.
3. **No report without physician approval.** The report endpoint answers HTTP 403 until an approval
   exists, and the text it returns is the wording the physician previewed and approved, stored with
   the approval. The wording is written when the physician previews it, by a fixed English and
   Bangla template or, if configured, by an LLM; the approval records the wording's fingerprint, so
   a report cannot be approved on text the physician did not see, and the report route writes none.

The system also runs with no LLM at all: reports are then worded by the template.

## 4 Datasets

All three datasets are produced from their raw sources by a conversion script that documents every
decision; the generated tables are never edited by hand. A validation script checks types, ranges,
identifiers and the links between tables (every recipe ingredient must exist in the food table),
and all three datasets passed with no errors or warnings. Table 1 summarises them.

**Foods.** 672 foods with energy and 12 nutrients per 100 g, from a 700-row compilation of the
Food Composition Table for Bangladesh [@shaheen2013] (381 rows in the final table), the Indian
Food Composition Tables 2017 [@longvah2017] (266), USDA SR Legacy [@usda_sr] (23) and the
literature (2). Twenty-eight duplicate cultivar rows were left out.

The compilation had lost part of what the Bangladeshi table prints. That table lists each food
three times, for energy and macronutrients, minerals, and vitamins, and the compilation had dropped
a food's whole row from one of these lists when a single cell in it was blank, as well as 22
complete mineral rows; some of the gaps had then been filled from Indian foods with a similar
English name. Mola (*Amblypharyngodon mola*), a small fish eaten whole, thus had no calcium, iron
or zinc, because its copper value is blank, and no vitamin A, because most of its other vitamins
are. We read the printed values of all 381 foods
from the table's PDF and restored 420 cells of 169 foods: 347 had been left out, 64 held another
food's value and 9 were garbled. The extracted values were checked against the energy and
macronutrients the compilation had kept, against the sum of each food's water, protein, fat,
carbohydrate, fibre and ash (96 to 105 g per 100 g in the 378 foods with all six), and, for ten small
fish, against the page images.

The other corrections reach only cells that the Bangladeshi table leaves blank and foods it does not
cover: Indian vitamin A values given as β-carotene equivalents (93 cells) and the same fault in
vitamin A gap fills (4), gap fills from another species removed (11), values of the same species
moved to the row's own water content by the FAO/INFOODS dry-matter conversion
[@fao_infoods_conversion2012] (10), values from a published analysis of the same species from
Bangladesh [@bogard2015] (5), and energy recomputed from the macronutrients (9). Each of the 552
changed cells (273 foods) is logged with its evidence. A nutrient that no source gives for a food
(254 cells of 106 foods, most often folate or vitamin A) counts as zero and is marked as not
reported. 400 foods are tagged Bangladeshi (listed in the Bangladeshi table or used
in a household recipe); only these are recommended on their own. The compiled source had no folate
column, although the Bangladeshi table reports folate for 296 of its 381 foods; each row's folate
was taken from its own table and code (the Bangladeshi table, read from its PDF; the Indian table
[@longvah2017], read from a machine-readable copy [@sahu_ifct2017_npm]; USDA SR28 [@usda_sr28]),
borrowing nothing from other foods, so 416 foods (289 of the 400 Bangladeshi foods) have a value
above zero. Total food folate was taken as dietary folate equivalents, which holds for foods
without added folic acid [@iom1998folate]. The source has no saturated fat or cholesterol values.

**Recipes.** 250 Bangladeshi home dishes with 2,349 ingredient rows using 172 foods and 1,105
method steps, from the Bangladeshi Recipe Dataset 250 (version 2). TODO(author): state who
compiled this dataset and the food compilation, and how. Recipes store no nutrients: nutrition per
serving is computed from the ingredients against the food table with the dataset's FAO/INFOODS
mixed-recipe method and USDA retention factors for vitamins A and C [@usda_retention2007]; with the
corrected food values put back to what the compilation had, the calculation reproduces the source
workbook's per-serving values for all 250 dishes. Each dish
carries the dataset author's 1–10 score of how commonly it is cooked at home and its region;
113 dishes are eaten nationwide and cooked at least a few times a month ("everyday" dishes).

**Exercises.** 408 exercises (239 strength, 109 flexibility, 30 aerobic, 24 balance, 6 breathing)
from an exercise safety dataset drawn from 88 cited sources, such as NHS pages, AAOS OrthoInfo,
the US National Institute on Aging and the Otago programme. TODO(author): state who compiled this
dataset and how. Each exercise is rated safe, modify or avoid for pregnancy, high blood pressure,
diabetes, anaemia and knee osteoarthritis; every "avoid" becomes a tag the gate excludes. Aerobic
exercises take their energy cost from the 2024 Compendium of Physical Activities [@herrmann2024].
Each exercise is also rated for an injury at 12 body regions; these ratings are applied like the
condition ratings (Section 5.2). The source has no Bangla names; one was written for each exercise
for this project and has not been reviewed by a native-speaking clinician.

**Reference values and household fruit.** Seven reference files hold every clinical constant with
its citation: glucose bands from the American Diabetes Association [@ada2024], blood pressure
categories from the 2017 ACC/AHA guideline [@whelton2018], haemoglobin cut-offs from WHO
[@who2011hb], body mass index cut-offs for Asian populations [@who2004bmi], dietary reference
intakes by age band [@nih_ods_dri], the WHO sodium limit [@who2012sodium] and the contraindication
rules (Table 2). A fruit is offered only if the Household Income and Expenditure Survey names it
among households' fruit purchases [@bbs_hies2016] and it is grown in Bangladesh, and the week's
fruit must be in season in the month of the visit [@banglapedia_fruit].

| Dataset | Size | Source | Processing |
|---|---|---|---|
| Foods | 672 foods; energy and 12 nutrients per 100 g | FCTB 2013 (381), IFCT 2017 (266), USDA SR Legacy (23), literature (2) | 28 duplicate rows left out; 552 values of 273 foods corrected and logged, 420 of them restored from the Bangladeshi table; folate from each row's own table (416 foods above zero); no saturated fat or cholesterol |
| Recipes | 250 dishes; 2,349 ingredient rows; 172 foods; 1,105 steps | Bangladeshi Recipe Dataset 250, version 2 | Nutrition per serving computed from ingredients with retention factors; household frequency score 1–10 |
| Exercises | 408 exercises | Exercise safety dataset, 88 cited sources | Safe, modify or avoid for five conditions; each "avoid" is a gate tag; energy cost from the 2024 Compendium |
| Reference values | 7 files | ADA 2024, ACC/AHA 2017, WHO 2011, WHO 2004, NIH/IOM, WHO 2012, ACSM and the rule sources of Table 2 | Each value stored with its citation |

Table: Table 1. Data used by the engine. Counts from `thesis/results/dataset_facts.csv`.

## 5 Methods

### 5.1 Clinical rules

Each laboratory value is placed in the band its guideline defines: fasting glucose of 100–125
mg/dL is prediabetes and 126 mg/dL or more the diabetes range [@ada2024]; blood pressure follows
the ACC/AHA categories, the more severe of systolic and diastolic deciding [@whelton2018]; and
anaemia follows the WHO haemoglobin cut-offs for men, women and pregnancy [@who2011hb]. HbA1c is
banded as fasting glucose is (5.7–6.4% prediabetes, 6.5% or more the diabetes range) [@ada2024];
the estimated glomerular filtration rate (eGFR) on the KDIGO 2024 categories, G3a to G5 (below 60
mL/min/1.73 m²) making the kidney condition, with the race-free 2021 CKD-EPI equation estimating it
from serum creatinine when no eGFR is given [@kdigo2024; @inker2021]; serum potassium above 5.0
mmol/L is hyperkalaemia [@kdigo2024]; and LDL cholesterol of 160 mg/dL or more or total
cholesterol of 240 mg/dL or more makes the high-cholesterol condition [@ncep2002]. A borderline
lipid value, and a kidney condition that rests on one eGFR (KDIGO asks for three months), are shown
to the physician as cautions rather than decided. Body mass
index uses the WHO cut-offs for Asian populations, 23.0 for overweight and 27.5 for obesity
[@who2004bmi]. Daily energy need is estimated with the Mifflin–St Jeor equation [@mifflin1990] and
an activity factor, with extra energy in the second and third trimesters, and nutrient targets are
the reference intakes for the patient's age band and sex [@nih_ods_dri]. Findings and recorded
conditions decide which nutrients are emphasised: for example, iron with anaemia, and fibre with
high cholesterol. High cholesterol and chronic kidney disease come from the laboratory values or are
recorded, and knee osteoarthritis is recorded; kidney disease, or a high potassium, stops the
planner emphasising potassium. Pregnancy emphasises iron, protein and folate, whose reference
intakes rise most (27 mg, 71 g and 600 µg DFE a day), and anaemia comes with advice to drink tea between meals, since tea
taken with a meal lowers the iron absorbed from it [@disler1975] and an hour's gap halved that
effect [@ahmadfuzi2017]; the advice removes nothing from the plan.

### 5.2 Contraindication gate

Every food, dish and exercise carries tags, and every condition lists the tags it excludes
(Table 2), each rule with its citation in a reference file. The gate takes the union of the
exclusions of the patient's conditions, dietary restrictions, population (adults 65 and over;
exercises written for one sex) and recorded injuries, together with the foods the patient does
not eat, and removes
every item that carries an excluded tag before anything is ranked or planned. It is hard: no
score can bring an excluded item back, and nothing downstream sees it.

| Condition or group | Removed from foods and dishes | Removed from exercises | Source |
|---|---|---|---|
| High blood pressure | high-sodium items | rated avoid for hypertension | [@who2012sodium; @acsm2021] |
| Diabetes | high-sugar items | none rated avoid | [@ada2024] |
| High cholesterol | dishes cooked in solid fats (ghee, butter, vanaspati, coconut or palm oil) | none | [@lichtenstein2021] |
| Anaemia | none | rated avoid for anaemia (vigorous work) | [@acsm2021] |
| Pregnancy | liver, high-mercury fish, alcohol | rated avoid in pregnancy; done lying on the back, from the second trimester or with no trimester recorded | [@acog2020; @nhs_pregnancy_exercise] |
| Chronic kidney disease | none (potassium no longer emphasised) | none | [@ikizler2020; @kdigo2024] |
| Kidney disease with potassium above 5.0 mmol/L | potassium-rich vegetables, fruit and pulses (200 mg or more per 100 g), and dishes in which they give 200 mg or more a serving | none | [@kdigo2024; @nkf2023potassium] |
| Knee osteoarthritis | none | rated avoid for knee osteoarthritis (high impact, deep loaded knee bends) | [@bannuru2019] |
| Age 65 and over | none | rated unsuitable for older adults | [@who2020pa] |
| Injury at a body region (12 regions) | none | rated avoid with an injury there (none for the neck, upper back, waist or hip); a "modify" rating starts in the easier version | exercise dataset; [@aaos_knee_conditioning] |

Table: Table 2. Exclusions applied by the gate (`data/reference/contraindications.yaml`).

### 5.3 Ranking

After the gate, foods and dishes are ranked in one of two ways. The **formula** scores how well an
item's nutrients meet the emphasised targets. A dish's score is multiplied by a familiarity factor,
0.25 + 0.75 × (s − 1)/9, where s is its 1–10 household frequency score, and a food's score by the
share of a week's 21 main meals at which households eat it; the multiplier only scales a positive
score, so a dish that does nothing for the patient's targets is never lifted by being common.

The **trained models** are HistGradientBoosting regressors that predict an item's suitability for a
patient from the item's nutrients, the formula's own score and the patient's targets, emphasis,
findings and sodium limit.
They are fitted under monotonic constraints, so more of a helpful nutrient never lowers a score
and more sodium never raises one, and the same familiarity multiplier is applied to their output.
No real physician decisions exist yet, so the training labels are synthetic: they come from a
hand-written suitability function, the formula plus guideline-based adjustments (saturation caps,
a haem-iron bonus, a sodium penalty and food-group priors by finding), computed for synthetic
patient archetypes (144 for foods and recipes, 1,120 for exercises). The archetypes for foods and
recipes cover every reference-intake group, pregnancy included, with every combination of findings,
and each is scored under every kind of list the engine ranks (the suggestions, the foods for one
condition, and a sample of the shorter lists the planner works through as a day fills up): 580
lists in all. A test runs the engine for every kind of patient and requires each list of suggestions
and of foods for a condition to be one the models are trained on. If no model file is present
the engine falls back to the formula, and each assessment records which one ranked it. The models
exist so that the ranking step can later learn from physicians' edits while keeping its
constraints; until then, they reproduce the labelling function, and Section 6.5 measures how
closely.

### 5.4 Week of meals

The planner builds Saturday to Friday from the gated dishes. Breakfast is a staple with an egg or
vegetable side; lunch is rice, dal, a fish, meat or egg main and a vegetable; dinner is a staple, a
main and a vegetable; the snack is a fruit. Each meal is sized to a share of the day's energy
target (25%, 35%, 30% and 10%) by choosing the staple's servings and scaling the sides. Everyday
dishes are planned before regional or festive ones; breakfast changes from morning to morning;
across the week a course works through different dishes before repeating one, a repeat comes at
least three days after the last, and nothing is served more than twice. Sweets, drinks and
high-sugar dishes are never planned automatically. The week holds no more meat or egg than an
average person in Bangladesh eats in a week, seven times the national per-person grams a day of
the 2022 Household Income and Expenditure Survey (meat 40.05 g, eggs 12.73 g) [@bbs_hies2022]: the
planner counts the meat and egg in every dish at the servings it plans them and takes a dish only
while both stay within the week's figure, so fish, dal or a vegetable dish fills the other main
courses. A patient who eats no fish or meat is not held to the egg figure.

Sodium is then budgeted day by day. In the 227 of 250 recipes that add salt, a median of 88% of a
serving's sodium is that salt, so choosing dishes cannot bring a day under the limit; the salt in
the pot can. If a day's dishes, cooked as written, reach the 2,000 mg limit [@who2012sodium], every
dish on that day is cooked with the same reduced share of its recipe's salt, the most that fits
once the sodium already in the other ingredients is counted. A day whose other ingredients alone
reach the limit is given no salt and is shown to the reviewing physician as over the limit.

### 5.5 Exercise prescription

Aerobic, strength and flexibility exercises, and balance work from age 65, are chosen from the
gated list following FITT-VP [@acsm2021]. An exercise is plannable only if it can be done at home,
is no harder than the patient's fitness level allows, and, for aerobic work, has a Compendium
energy cost at an intensity the patient's starting level allows (a patient with a high-risk
finding starts light). Each group is ranked by the trained exercise model or the formula and
picked for variety, and every pick carries its dose, method, an easier version, the notes for the
patient's conditions and a demonstration video. A scheduler spreads the week and never places
strength work on consecutive days.

Before exercise, the 2015 ACSM preparticipation screening is worked out from three answers on the
record (regular exercise, known cardiovascular disease, and signs or symptoms; diabetes and kidney
disease come from the record and the visit) [@riebe2015; @whitfield2017]. Where it asks for medical
clearance before exercise of any intensity, the prescription starts light and the review screen
says that approving it is that clearance; vigorous work is never planned automatically. For a
patient with diabetes who will fast in Ramadan, the engine adds up the IDF-DAR 2021 risk score from
the visit's HbA1c and eGFR, the pregnancy record and twelve answers on the record, and shows the
category (low 0–3, moderate 3.5–6, high above 6) with the guideline's advice [@idfdar2021].
Unanswered elements count nothing and are listed, so an incomplete score is a lower bound. Both are
for the physician only; the meal plan is not re-timed for Ramadan.

## 6 Evaluation

The evaluation is a simulation study in the sense of Morris et al. [@morris2019]: the data are
generated, so what the engine should do with them is known in advance. Its aims were to check that
the three guarantees and the guideline thresholds hold, to find where the gate is the only barrier
between an excluded item and an output, to measure each planned week against fixed targets, and to
measure how faithfully the trained models reproduce their labelling function. All patients are
synthetic.

### 6.1 Synthetic patients

The plan audit and the gate ablation used a grid of 896 synthetic patient types: the seven
reference-intake groups (men and women aged 30, 60 and 75, and a pregnant woman aged 28 in the
second trimester) × every combination of six conditions (64) × two body sizes (body mass index 22
and 29, normal and obese by the Asian cut-offs). Diabetes, high blood pressure and anaemia were
given as laboratory values inside the guideline band (fasting glucose 140 mg/dL; blood pressure
145/92 mmHg; haemoglobin 9.5 g/dL), so the engine derived them itself; high cholesterol, chronic
kidney disease and knee osteoarthritis were recorded conditions, as the intake form records them.
Clinically unusual combinations were kept, to test the engine on everything it can be given. Each
patient was assessed by the production function that the API calls, as of a visit on 15 November
2026 (the month decides the fruit in season), with a light activity level and a beginner fitness
level. Because the prescription caps exercise difficulty by fitness level, each patient's
prescription was also made at intermediate and advanced level, with the same function the engine
uses; at beginner level this reproduced the engine's own prescription exactly for every patient.
Every evaluation ran twice, with the trained models as shipped and with the formula.

### 6.2 Guarantee tests and threshold validation

The three guarantees are checked by four test files (Table 3), which run with the rest of the
suite on every change. Guideline thresholds are checked by a validation table of 68 cases at and
around each band boundary (7 for fasting glucose, 8 for systolic and 4 for diastolic blood
pressure, 10 for haemoglobin across men, women and pregnancy, 4 for HbA1c, 11 for eGFR, 5 for
potassium and 19 for the lipids); the engine placed all 68 in the band the guideline defines.

| Test file | What it checks | Tests |
|---|---|---|
| `test_llm_isolation.py` | The clinical, diet and lifestyle modules never import LLM code (guarantee 1) | 2 |
| `test_contraindication.py` | Gated items never reach a recommendation (guarantee 2) | 13 |
| `test_api_gate.py` | No report (HTTP 403) before approval (guarantee 3) | 6 |
| `test_report_wording.py` | The report is exactly the approved wording; no LLM in the report route (guarantee 3) | 26 |
| `test_risk_scoring.py` | Thresholds match the cited guidelines (validation table) | 74 |
| `test_lab_rules.py` | The kidney, potassium, lipid, meat-and-egg, screening, Ramadan and re-issue rules work as cited | 24 |
| `test_food_table.py` | The food table holds what the printed Bangladeshi table gives and marks what no source gives (Section 4) | 19 |
| `test_evaluate_plans.py` | The ablation switches restore the gate and the models; no excluded item with the gate on; how coverage is counted (Section 6.4) | 10 |
| `test_nested_cv.py` | No held-out list, nor a twin of it, reaches the training or tuning of the model judged on it (Section 6.5) | 12 |
| `test_training_grid.py` | For every kind of patient, each list of suggestions and of foods to eat is one the food and recipe models are trained on (Section 5.3) | 7 |

Table: Table 3. Automated tests behind the guarantees and the evaluation. All 609 tests of the backend suite passed on 26 December 2026.

### 6.3 Gate ablation

**Method.** Each patient was assessed twice: as the engine runs, and with the gate replaced, inside
the evaluation script only, by one that applies the same conditions but excludes no tag. For each
output (the ten top foods, the ten suggested dishes, the foods to eat for each condition, the 70
lines of the week's meals, and the prescription at each fitness level) we counted the items
carrying a tag the patient's real exclusions name. The production engine has no way to switch the
gate off; the switch, and a test that it is always restored, live in the evaluation code.

**Results.** With the gate on, no excluded item reached any output: none of the 244,992 items in
the 1,792 assessments (896 patient types under each ranker) carried a tag the patient's
exclusions name. With the gate switched off, the outputs differed (Table 4, Figure 2).

*The short lists stayed nearly clean.* No excluded item reached the ten top foods or the foods to
eat for a condition, for any rule, under either ranker, nor the ten suggested dishes under the
trained models. Under the formula, high-sodium dishes (Beef Curry with Potato, Dry Spiced Beef)
reached the suggested dishes of 48 of the 64 pregnant patient types with high blood pressure, for
whom the iron and protein emphasis of pregnancy favours red meat.

*The week of meals did not.* For all 448 patient types with high blood pressure, under both
rankers, the planner put high-sodium dishes into the week: 1.6 dish lines a week on average with the
trained models and 1.4 with the formula. They were three of the four high-sodium dishes that count
as everyday dishes, all meat curries: with the models, Country Chicken Curry in 386 of the 448
weeks, Beef Curry with Potato in 254 and Dry Spiced Beef in 94; with the formula, Beef Curry with
Potato in 272, Dry Spiced Beef in 256 and Country Chicken Curry in 120. The weekly meat cap kept
the count per week down, not out. The planner serves 14 different main dishes a week, and the
trained models, which take the sodium limit into account under a constraint that more sodium never
raises a score, did not keep these dishes out any more than the formula did.

*Exercises.* Exercises rated avoid for the patient reached the prescription only at intermediate or
advanced fitness level, and only for patient types with no abnormal laboratory value. A high-risk
laboratory finding starts the prescription at light intensity, which on its own kept these
exercises out. At advanced level they reached 12.5% of the patient types with knee
osteoarthritis, of those aged 65 and over, and of the pregnant patient types, under both rankers;
the most frequent were a single-leg chair squat with the trained models (56 patient types) and a
weighted wood chop with lunge and a weighted step-up with knee lift with the formula (80 each), all
three of which the dataset rates avoid with knee osteoarthritis and in pregnancy and unsuitable
from 65. Under the formula, one exercise done lying on
the back (elevated knee rolls) reached the prescription of 8 of the 128 pregnant patient types
(second trimester) at intermediate and advanced level.

*Rules with a second barrier.* For diabetes, high cholesterol, anaemia and the sex rules, no
excluded item reached any output even with the gate off, because other parts of the engine already
removed or bypassed the items: none of the 39 high-sugar dishes or 2 liver dishes is ever planned
or suggested automatically (sweets, drinks and high-sugar dishes are never planned, and no serving
may exceed the vitamin A upper limit); only 1 of the 25 dishes cooked in solid fats is an everyday
dish; no recipe contains alcohol or high-mercury fish; and anaemia, a laboratory finding, starts the
prescription at light intensity, under which no exercise rated avoid with anaemia was plannable.

| Rule → output (gate switched off) | Patient types | Trained models | Formula |
|---|---|---|---|
| High blood pressure → week of meals | 448 | 448 (100%) | 448 (100%) |
| Knee osteoarthritis → exercises, intermediate | 448 | 48 (10.7%) | 48 (10.7%) |
| Knee osteoarthritis → exercises, advanced | 448 | 56 (12.5%) | 56 (12.5%) |
| Age 65 and over → exercises, intermediate | 256 | 32 (12.5%) | 32 (12.5%) |
| Age 65 and over → exercises, advanced | 256 | 32 (12.5%) | 32 (12.5%) |
| Pregnancy → exercises, intermediate | 128 | 0 | 16 (12.5%) |
| Pregnancy → exercises, advanced | 128 | 16 (12.5%) | 16 (12.5%) |
| Pregnancy, lying on the back (second trimester) → exercises, intermediate or advanced | 128 | 0 | 8 (6.3%) |
| High blood pressure → suggested dishes | 448 | 0 | 48 (10.7%) |
| Every other rule and output | | 0 | 0 |

Table: Table 4. Patient types with at least one excluded item in an output when the gate was switched off. With the gate on, every count was 0. Source: `thesis/results/gate_ablation_summary.csv`; tag counts from `thesis/results/dataset_facts.csv`.

![Figure 2. Where the gate was the only barrier: share of the patient types a rule applies to with at least one excluded item in an output, with the gate switched off, under each ranker. With the gate on, no excluded item reached any output.](../figures/gate_ablation.png)

### 6.4 Plan audit

**Method.** For each patient's week (gate on), we measured each day's sodium against the 2,000 mg
limit, each day's energy against the patient's target, the week's average day against each
nutrient target, the week's meat and egg against the household survey's weekly figures, the
variety of dishes across the week, and the courses left empty for want of an allowed dish. A
nutrient that a condition rules out as a target is not counted for that patient: potassium with
kidney disease, which leaves 448 patient types with a potassium target. We also worked out each
week's vitamin A without the share of mola, whose value the food table prints in brackets
(Section 7.3).

**Results.** No planned day exceeded the 2,000 mg sodium limit under either ranker (Table 5,
Figure 3a). The limit was met by rationing salt, not by choosing low-sodium dishes: with the trained
models, the cooking salt was cut below what the recipes call for on 5,258 of 6,272 days (83.8%), to
a mean of 4.21 g of salt a day against 5.79 g as written, and the median day carried 1,977 mg of
sodium. Planned energy was within 10% of the patient's target on 95.1% of days, and ranged from
85.5% to 110.9% of it (Figure 3b). No week held more meat or egg than the survey's weekly figures
(280.4 g and 89.1 g); the median week held 211 g of meat and 73 g of egg with the models. No week
had an empty course, every week's 42 non-staple dishes
(breakfast sides, dal, main dishes and vegetables) were all different, and the daily fruit was
always one in season in November (two different fruits in the median week).

Coverage of the nutrient targets by the week's average day divided the nutrients (Figure 3c).
With the trained models, protein, fibre, zinc and vitamin C targets were met for every patient type
(at least 99.6% with the formula). Iron was met for 86.2% overall, but for 53.1% of the patient
types of women aged 30 and 50.0% of the pregnant ones, whose targets are highest. Potassium was met
for 81.7% of the 448 types with a potassium target. Calcium was met for 34.6% (median 88% of the
target): for every pregnant type and 100 of the 128 types of men aged 30, but for none of those of
women aged 60 and 75 or of men aged 75, whose target is highest (1,200 mg). Folate, counted only
for the foods whose own table reports it (416 of 672), was met for 29.9%: for all 128 patient types
of men aged 30, but for 6 of the 512 types of women, none of them pregnant (median 78% of the
600 µg target in pregnancy). The review screen shows the physician these figures for each plan.

*Vitamin A came from one fish.* The vitamin A target was met for 78.6% of the patient types (median
115% of the target). Every planned week, under both rankers, held half to one serving of a mola
dish, and one serving of Mola Carplet Medley alone carries 2,021 µg of vitamin A, more than two
days' target. Without mola's vitamin A, 12.3% of the patient types would have met the target (median
82%) with the models and 5.4% (median 73%) with the formula.

*What the food table decided.* The same audit had been run on the food table as it stood before the
printed values were restored (Section 4). Calcium and vitamin A had then been met for no patient
type under either ranker. The formula and the planning rules are the same in both runs, so under the
formula the difference comes from the food values alone: calcium rose from 0% to 30.4% of the
patient types (median from 69.5% to 87% of the target) and vitamin A from 0% to 69.6% (median from
44.5% to 108.5%). No dish gained or lost a tag that the gate excludes on, and the results of the
gate ablation did not change under the formula.

| Measure | Trained models | Formula |
|---|---|---|
| Patient-days | 6,272 | 6,272 |
| Days over 2,000 mg of sodium | 0 | 0 |
| Highest daily sodium, mg | 2,000.0 | 1,999.7 |
| Days whose cooking salt was cut below the recipes' | 5,258 (83.8%) | 5,164 (82.3%) |
| Mean daily cooking salt, g (as the recipes are written) | 4.21 (5.79) | 4.20 (5.70) |
| Days within ±10% of the energy target | 5,964 (95.1%) | 6,020 (96.0%) |
| Lowest and highest day, % of the energy target | 85.5–110.9 | 85.9–109.9 |
| Weeks over the meat or egg figure (280.4 g, 89.1 g) | 0 | 0 |
| Median week's meat and egg, g | 211, 73 | 195, 83 |
| Weeks with an empty course | 0 | 0 |
| Different non-staple dishes per week (of 42) | 42 in every week | 42 in every week |
| Patient types meeting the target: protein, fibre, zinc, vitamin C | 100%, 100%, 100%, 100% | 100%, 99.6%, 100%, 100% |
| Patient types meeting the target: iron | 86.2% | 86.2% |
| Patient types meeting the target: potassium (of the 448 with one) | 81.7% | 81.7% |
| Patient types meeting the target: folate (median coverage) | 29.9% (88%) | 27.2% (87%) |
| Patient types meeting the target: calcium (median coverage) | 34.6% (88%) | 30.4% (87%) |
| Patient types meeting the target: vitamin A (median coverage) | 78.6% (115%) | 69.6% (108.5%) |
| The same without the vitamin A of mola | 12.3% (82%) | 5.4% (73%) |
| Before the food values were restored: calcium; vitamin A | 0% (70%); 0% (47%) | 0% (69.5%); 0% (44.5%) |

Table: Table 5. Audit of the planned weeks of 896 synthetic patient types. Source: `thesis/results/plan_audit_summary.csv`, `plan_audit_patients.csv` and `plan_audit_days.csv`; last row, `plan_audit_summary_engine_0_17_1.csv`.

![Figure 3. The planned weeks against fixed targets (trained models): (a) sodium per planned day against the 2,000 mg limit; (b) energy per day as a percentage of the patient's target, with the ±10% band shaded; (c) each nutrient's coverage by the week's average day (median and 10th–90th percentile over patient types). Folate counts only the foods whose own table reports it; potassium is shown for the 448 patient types without kidney disease, since the others have no potassium target.](../figures/plan_audit.png)

### 6.5 Fidelity of the re-ranking models to their labelling function

**Method.** The models were compared with a tuned random forest, an untuned gradient-boosting
regressor, linear regression and the formula by nested, grouped cross-validation [@varma2006]: the
synthetic archetypes were split into five groups, each held out in turn, and the hyperparameter
search (three inner folds, eight candidates per model) ran only on the other four, so no held-out
archetype took part in tuning. Each archetype was a distinct patient type: combinations that give
a model identical inputs (women aged 51–70 and over 70 share their reference intakes, and kidney
disease and a high serum potassium change the emphasis in the same way) were built once.

Distinct archetypes can still have the same right answer, because the labelling function takes no
account of some of what describes a patient: of sex for the exercises, for example, or of the
intake group for the foods when no nutrient is emphasised. Had each archetype been held out by
itself, 50% of the held-out food and recipe lists and 99.9% of the exercise lists would have had a
twin in the training data: a list of another archetype with the same items, scored the same up to a
constant. Archetypes with a twin list between them were therefore held out together [@roberts2017],
in the outer and the inner folds (32 groups for foods and for recipes, 10 for exercises), and a test
checks that no twin is left. Such reuse is a known weakness of the field: in a scoping review of
diet recommenders for chronic conditions, four of the five offline evaluations used the same data
for training and testing [@dong2026]. The foods, dishes and exercises were the same in training and
test by design, since the engine always ranks the same catalogue.

For each held-out archetype we compared
the model's ranking with the noise-free label's over the items the engine itself offers (133
foods and 207 dishes before a patient's own exclusions; the exercises the gate and the
prescription's rules allow) by the Spearman rank correlation, the overlap of the top 10 items (top
3 for exercises, because the prescription lists two to four per group) and nDCG at the same depth
[@jarvelin2002].

**Results.** Table 6 gives the results. The shipped models followed the label most closely for all
three item types, with a standard deviation across the five outer folds of 0.0006 (foods), 0.0011
(recipes) and 0.0086 (exercises) in Spearman correlation. Tuning the hyperparameters on every
archetype instead, without nesting, gave nearly the same figures (foods 0.9979 nested against
0.9979, recipes 0.9969 against 0.9969, exercises 0.9816 against 0.9797), so nesting changed them by
at most 0.0019. The models did not depend on having seen an answer: over the held-out lists whose
right order was nowhere in the training data (97% of the food lists, all of the recipe lists and
74% of the exercise lists), the correlations were 0.9978, 0.9969 and 0.9814. By intake group they ran
from 0.997 to 0.998 for foods and from 0.996 to 0.997 for recipes; for the pregnant archetypes they
were 0.997 and 0.996, against 0.82 and 0.66 for the formula. By exercise group they were 0.973
(aerobic, lists of only four to eight exercises), 0.989 (strength), 0.982 (flexibility) and 0.995
(balance). The formula, which the engine uses when no model is present, agreed with the label
at 0.84 (foods), 0.79 (recipes) and 0.77 (exercises); its score is among each model's inputs and the
label starts from it, so the difference is what the models add to it.

| Model | Foods: Spearman (top-10, nDCG@10) | Recipes: Spearman (top-10, nDCG@10) | Exercises: Spearman (top-3, nDCG@3) |
|---|---|---|---|
| HistGradientBoosting (shipped) | **0.998** (0.97, 0.999) | **0.997** (0.94, 0.998) | **0.982** (0.97, 0.996) |
| Random forest | 0.982 (0.94, 0.988) | 0.968 (0.87, 0.989) | 0.878 (0.85, 0.967) |
| Gradient boosting (untuned) | 0.971 (0.93, 0.987) | 0.981 (0.88, 0.990) | 0.930 (0.93, 0.992) |
| Deterministic formula | 0.841 (0.75, 0.880) | 0.785 (0.73, 0.932) | 0.771 (0.55, 0.896) |
| Linear regression | 0.525 (0.59, 0.636) | 0.479 (0.31, 0.681) | 0.846 (0.81, 0.966) |

Table: Table 6. Agreement with the synthetic labelling function on held-out archetypes (nested cross-validation; means over the held-out lists). Source: `thesis/results/*_recommender_comparison.csv`.

These figures measure fidelity to a known function, as a metamodel is validated against the model
it emulates [@degeling2020], and nothing more. The labelling function is a hand-written
combination of cited guidance; that the models reproduce it says nothing about whether its
rankings are good for real patients or whether physicians would agree with them.

## 7 Discussion

### 7.1 Principal findings

On 896 synthetic patient types the design properties held: with the gate on, no excluded item
reached any output; no planned day exceeded the sodium limit; and planned energy stayed near the
target. The gate ablation adds what a test of the gate alone cannot show, namely where the gate does
work that nothing else in the engine does. In this grid that was in two places: high-sodium meat
curries in the weeks of every patient type with high blood pressure (and, under the formula, in the
suggested dishes of pregnant ones), and exercises rated avoid at higher fitness levels for patient
types with knee osteoarthritis, aged 65 and over or pregnant when no laboratory value was abnormal. For the other rules, other parts of the engine removed the same
items: the planner never schedules sweets, high-sugar dishes or a serving over the vitamin A upper
limit, everyday dishes come first, and a high-risk finding starts exercise at light intensity. The
engine therefore has a second line of protection for most rules but not for all, and the ablation
names the exceptions. Which rules have one depends on the data (which dishes count as everyday, for
instance), so the ablation has to be rerun whenever the datasets change; the script makes that a
single command.

The rankers did not substitute for the gate. The trained models take the patient's sodium limit
into account under a constraint that more sodium never raises a score, yet with the gate off they
placed the same high-sodium dishes in the week as the formula did. A ranker that prefers suitable
items is not a filter that excludes unsuitable ones, and separating what is allowed (the gate) from
what is preferred (the ranking) is what kept these dishes out of the plan. This agrees with the
view that safety should not rest on the learned component [@li2026], although that preprint's
pipeline, task and data differ from ours and its numbers are not comparable.

The plan audit shows what a week of Bangladeshi home dishes, planned this way, does not supply.
Calcium fell short for about two thirds of the patient types, among them every one whose target is
1,200 mg; iron fell short in 47% of the weeks of women aged 30 and half of those of pregnant patient
types; and folate fell short in nearly every week planned for a woman, although it counts only the
foods whose own table reports it, so these weeks may hold more. Vitamin A mostly reached its target,
but on the strength of one small fish, whose vitamin A the body may use poorly (Section 7.3). A
dietitian's review of these plans is needed. The shortfalls
are decisions for the physician, for example about supplements, and the review screen now shows
them for each plan before it is approved.

A food table can decide such a result as much as the dishes do. Restoring what the compilation had
lost from the printed table took vitamin A from met for no patient type to met for most, with no
change to a dish, a rule or the formula. A food table that
stores an unknown value as zero hides such a loss, because the plan then looks poor rather than
unmeasured. The table now marks the 254 values that no source gives, and a test holds it to the
printed book; systems that plan meals from a compiled food table may need the same two safeguards.

The models' fidelity to their labelling function is near its ceiling, as expected of a flexible
model fitted to a known function [@degeling2020]. Training on labels produced by hand-written rules
resembles weak supervision [@ratner2017], but without an independent reference standard such
figures cannot speak to plan quality. The baselines were also not equally tuned or constrained, and
tuned simple models often match complex ones [@ferraridacrema2019]; a tuned, unconstrained
HistGradientBoosting model is the missing comparison. Section 6.5 gives the results by intake group
and by exercise group; per-archetype distributions, as TRIPOD+AI recommends [@collins2024], should
accompany the next retraining.

### 7.2 Comparison with prior work

No published system shares this task and data, so no numeric comparison is made. Diet recommenders
that filter before ranking [@agapito2018; @stefanidis2022; @yeratoledo2019] establish the
gate-then-rank shape; this system differs in that its gate is hard and cited, runs before any
ranker, and is checked by a test, and in that we measured where it is the only barrier. We found no
diet recommender that reports a test enforcing that excluded items never appear, or an ablation of
its pre-filter; the closest precedent is the ablation of a rule layer in an exercise prescriber
[@li2026], a preprint. Unlike systems in which a clinician reviews generated content
[@divanis2026; @chen2024], the physician here reviews deterministic output that can be traced to a
guideline, which is the "information rather than recommendation" mitigation of automation bias
[@goddard2012]; whether it reduces automation bias in practice was not measured.

### 7.3 Limitations

- **No real patients and no clinical evaluation.** Nothing here shows a health outcome, physician
  agreement or patient preference.
- **Synthetic labels.** The models learn a hand-written suitability function built from cited
  guidance. The figures in Table 6 say how faithfully it is recovered, not that the rankings are
  good. Synthetic data used as if it were real yields models that do not generalise to real data
  [@vanbreugel2023], and holding out groups of archetypes from a full factorial grid still tests
  interpolation more than extrapolation [@saeb2017; @roberts2017]. Every item was in both training
  and test, so nothing is known about how the models would score a food, dish or exercise added
  later.
- **The gate is only as good as its tags and rules.** The ablation shows that the gate removes what
  its tags name; whether every unsuitable item carries the right tag was not tested. An audit
  against an independently hand-labelled set of contraindications is needed, and rule compliance
  is not clinical safety [@li2026].
- **The plan audit measures targets the engine was built to meet.** Sodium and energy are planned
  quantities, so meeting them shows that the planner does what it was designed to do. The nutrient
  coverage figures depend on a food table with no saturated fat or cholesterol values, and with
  folate only where a row's own table reports it; the high-cholesterol plan therefore excludes
  solid-fat dishes instead of counting saturated fat. Matched by species to the Indian table or
  USDA SR28, ingredients with a saturated-fat candidate carried a median 99.6% of each recipe's fat
  (`thesis/results/fat_coverage_summary.csv`), but each match still needs checking by hand. Dried
  fish values are for unsalted samples; salted dried fish carries much more sodium. A nutrient no
  source reports for a food counts as zero (254 values of 106 foods), so real coverage may be higher.
  The vitamin A figure rests on the value of mola, 2,680 µg per 100 g, which the Bangladeshi table
  prints in brackets, its sign for an alternative analytical method or low quality. A later analysis
  found 2,226 µg in pond-raised mola [@bogard2015]. Most of mola's vitamin A is 3,4-dehydroretinol,
  counted at 40% of retinol's activity, and in a trial with 196 Bangladeshi children nine weeks of
  mola curry did not raise serum retinol [@kongsbak2008], so a week that meets the target through
  mola may give less usable vitamin A than the figure says.
- **Exercise.** The injury ratings are the dataset author's, and neither they nor the Bangla
  exercise names have been reviewed by a clinician. The ACSM
  screening is only as good as the answers recorded, and the physician's approval stands in for
  medical clearance.
- **Kidney, Ramadan and household rules.** The potassium rule reads raw food-table potassium, so
  what cooking leaches out is not counted, and it leaves a hyperkalaemic kidney patient no dal; it
  is a coarse stand-in for the individual assessment by a renal dietitian that KDIGO advises. The
  Ramadan score is shown to the physician but the plan is not re-timed for suhoor and iftar. The
  weekly meat and egg caps are national per-person survey figures [@bbs_hies2022], not adult
  needs.
- **Language.** The Bangla interface and report wording have not been reviewed by a clinician.
- **Physician approval is a workflow gate, not a validation of the engine.** Reviewers may approve
  drafts without enough checking [@goddard2012; @dratsch2023]; review time and edit rates have not
  been measured.
- **Access and cost.** Smartphone ownership in Bangladesh is 25% among women against 40% among men
  [@gsma2025]; the printable report and clinic workflow help, but some patients will remain hard to
  reach. The food table has no prices, so affordability is not considered.

### 7.4 Ethics

All patients and labels in this work are synthetic, and no personal data was collected.
Before real patient data is used the study needs ethics approval and informed consent. An
optional cloud LLM, when configured, sends text to an outside company and should stay switched off
for real patients unless a consent policy covers it. International guidance on AI in health care, such as WHO's [@who2021], served as a
reference standard; it does not govern Bangladesh, and the system is not presented as a medical
device.

## 8 Future work

The next study should test the labelling function itself, since it is what the models learned. In a
blinded rating study, Bangladeshi physicians and dietitians would rate top-10 lists for a
stratified sample of synthetic vignettes, drawn without labels from the shipped model, the
labelling function, the formula and a dietitian, following the design of Kim et al. [@kim2024],
with agreement between raters measured. A shadow-mode study would follow, in which physicians draft
their own selection before seeing the engine's and their edits are logged as preference labels,
reported under DECIDE-AI [@vasey2022]. Three further steps need no participants: an audit of the
gate's tags against an independently hand-labelled contraindication set, a comparison of the
week planner with an exact linear or integer program [@maillot2012], and retraining the models with
blocked hold-outs (one condition or one intake group at a time) to test extrapolation
[@roberts2017].

## 9 Conclusion

We described a physician-supervised diet and exercise recommender for Bangladeshi patients in which
every clinical decision is a cited rule, a hard gate removes contraindicated items before any
ranking, learned models only re-order what the gate allowed, and an LLM can only phrase text that
the physician approves word for word. On 896 synthetic patient types the gate let no excluded item
through. Switching it off showed it to be the only barrier for high-sodium dishes in the weeks of
patients with high blood pressure and for some exercises at higher fitness levels, and showed that
the rankers, trained or not, did not keep those items out. The planned weeks stayed under the sodium
limit and near their energy targets, but most fell short of the calcium and folate targets, and most
met the vitamin A target only through one small fish.
These results describe the design, not its clinical value. The next step is a blinded rating study
of the labelling function and the plans by Bangladeshi physicians and dietitians.

## Data and code availability

TODO(author): repository link and licence. The engine, datasets, reference files, trained models,
the evaluation script (`scripts/evaluate_plans.py`) and every result file cited here are in the
project repository; all patient data in it are synthetic.

## Use of AI tools

TODO(author): state how AI assistants were used in building the software and preparing the
manuscript. The system itself uses an LLM only, and optionally, to phrase report text that the
physician approves.

## Conflicts of interest and funding

TODO(author).

## References
