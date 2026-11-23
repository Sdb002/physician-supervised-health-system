# Research paper: working draft

`paper.md` is the first full draft of the research paper (started 21 November 2026). It
follows the structure in `CLAUDE.md` ("Writing the paper") and the advice of the literature
synthesis in `thesis/related_work/`, with one change of emphasis: the paper's main claim is the
**safety design** (cited rules, a hard gate before any ranking, an LLM confined to wording the
physician approves, each enforced by a test), and the trained models are presented as a
replaceable re-ranking step whose results measure **fidelity to a synthetic labelling function**,
not plan quality. Two evaluations that do not depend on those labels carry the empirical weight:
a gate ablation and a plan audit over 896 synthetic patient types (Section 6).

| File | What it is |
|---|---|
| `paper.md` | The draft, in Markdown with pandoc citation keys (`[@key]`) |
| `references.bib` | Every reference, taken from `thesis/related_work/notes/`, `data/reference/*.yaml`, the dataset `schema.md` files or a Crossref lookup (each entry says which); unconfirmed fields are marked `TODO(cite)` |

## Still to decide (with the author and supervisor)

- **Venue, format and page limit.** The literature notes suggest health-informatics venues for a
  design paper with synthetic evaluation (JMIR Medical Informatics or Formative Research, BMC
  Medical Informatics and Decision Making, JBI, IJMI, CMPB, PLOS Digital Health, Digital Health)
  or the HealthRecSys workshop. The draft's main text is about 7,200 words (tables included) and its
  structured abstract about 490 words; both will need trimming to the chosen venue's limits, and a
  workshop paper would need about half.
- **Citation style.** Not an edit: with pandoc, pick a CSL file
  (`pandoc paper.md --citeproc --csl ieee.csl -o paper.docx`). Pandoc is not installed on this
  machine; install it, or convert the `.bib` with the venue's LaTeX template.
- **Authors**, affiliations, supervisor and corresponding author.
- **Title.** Working title in `paper.md`. Alternatives: "A hard contraindication gate before
  learned ranking: design and simulation study of a physician-supervised diet and exercise
  recommender for Bangladesh"; "Rule-based, physician-approved diet and exercise plans from
  Bangladeshi home dishes: system design and evaluation on synthetic patients".

## TODOs in the draft (search for `TODO`)

- `TODO(author)`: who compiled the 700-food compilation, the Bangladeshi Recipe Dataset 250 and
  the exercise safety dataset, and how. The repo does not record it, and reviewers will ask.
  If any of them was compiled with an AI assistant, say so and say how it was checked.
- `TODO(author)`: authors, data and code availability (repository link, licence), use of AI tools
  in building the software and writing, conflicts and funding.
- `TODO(figure)`: Figure 1 (architecture). The Phase-I report's Figure 1 can be redrawn.
- `TODO(verify)`: retrain the recommenders (about 110 minutes) so their evaluation pool matches
  the engine's household-fruit rule, then regenerate Table 6 from `thesis/results/`.
- `TODO(cite)` entries in `references.bib`: section and pages for ADA 2024, the NIH ODS DRI
  table URL, the WHO 2020 physical activity guideline ISBN, the MAI-DIET article number, the GHO
  access date, and the FITTER numbers (preprint read through a summarising fetch).
- Before submission, recheck every citation against its source page (CLAUDE.md).

## Where every number comes from

Regenerate, don't edit: if a dataset or the engine changes, rerun the script and update the text
from the files.

| Numbers in the paper | Source | How to regenerate |
|---|---|---|
| Burden and context figures (Introduction, Related work) | `references.bib` entries; `thesis/related_work/` notes | (cited) |
| Dataset counts (Table 1, Section 4), correction categories, recipes with added salt and the 88% salt share (Section 5.4), tagged and everyday dish counts behind the ablation (Section 6.3) | `thesis/results/dataset_facts.csv` | `.venv\Scripts\python.exe scripts\evaluate_plans.py --facts-only` |
| Validation reports pass with 0 errors, 0 warnings | `data/*/validation_report.md` | `scripts\validate_datasets.py` |
| Gate rules (Table 2) | `data/reference/contraindications.yaml` | (reference file) |
| Laboratory bands of Section 5.1 (HbA1c, eGFR, potassium, lipids), the pregnancy intakes (27 mg iron, 71 g protein) | `data/reference/biomarker_ranges.yaml`, `data/reference/rdi_values.yaml` | (reference files) |
| HIES 2022 meat and egg grams (40.05 g, 12.73 g a day; Section 5.4) | `data/reference/household_intake.yaml` (BBS HIES 2022 Final Report, Table 5.2) | (reference file) |
| IDF-DAR 2021 score bands, ACSM 2015 branches (Section 5.5) | `data/reference/ramadan_risk.yaml`, `data/reference/exercise_screening.yaml` | (reference files) |
| Assessment time, 0.15 s and 0.08 s | README, "Food and recipe recommendation models" | (measured when the models were trained) |
| Threshold validation, 68 cases (Section 6.2) | `thesis/results/risk_scoring_validation.csv` | `notebooks/03_results_figures.ipynb`, validation cell |
| Test counts (Table 3) | a pytest run (date in the table note) | `.venv\Scripts\python.exe -m pytest` |
| Gate ablation (Section 6.3, Table 4, Figure 2) | `thesis/results/gate_ablation_summary.csv`, `gate_ablation_patients.csv`; `thesis/figures/gate_ablation.png` | `scripts\evaluate_plans.py` (about 13 minutes) |
| Plan audit (Section 6.4, Table 5, Figure 3) | `thesis/results/plan_audit_summary.csv`, `plan_audit_patients.csv`, `plan_audit_days.csv`; `thesis/figures/plan_audit.png` | `scripts\evaluate_plans.py` |
| Model fidelity (Table 6) and fold spread (population SD over the five outer folds) | `thesis/results/*_recommender_comparison.csv`, `*_recommender_nested_cv.csv` | `scripts\train_recommenders.py` (about 110 minutes) |
| Nested against non-nested figures | README, "Food and recipe recommendation models"; `data/models/*_metrics.json` | `scripts\train_recommenders.py` |
| Lab-slip reader, 351 fields, 73.8% and 99.7%, 1.5 s per photo | README, "Lab-slip reading (OCR)" | (benchmark of 2026-11-09) |

The two figures are drawn by `scripts/plot_evaluation.py` (also called from notebook 03) from the
CSV files; matplotlib is the `analysis` extra: `pip install -e ".[analysis]"`.
