# Precedents and editorial policies: where papers like this one were published, and which rules could block or shape its submission (December 2026)

How to read these notes. Pages were read in December 2026. "Days" is the time from the received date to the accepted date in the PubMed record, counted by script. Papers were read as PubMed abstracts unless marked **FT** (full text or its back matter read). "Highlight" means that only a search-result extract of the page was read, because the page itself refused automated access or was not opened. "To check" marks a fact not yet confirmed. The manuscript is judged against this profile: a system-design and simulation paper on a physician-approved diet and exercise planner, about 7,200 words, 6 tables, 3 figures, 82 references, tested on synthetic patients, a synthetic labelling function and synthetic lab slips only, with no patient, clinician or user data, and drafted and coded with AI assistants.

## 1. Precedents: where were comparable papers published, how were they evaluated, how long did they take, and which venues recur?

### Takeaway

Papers of this kind (diet, exercise or decision-support systems tested only on synthetic, simulated or constructed cases) have been accepted repeatedly between 2019 and 2026, most often in *Nutrients*, *Frontiers in Artificial Intelligence*, *Frontiers in Nutrition*, *JMIR Formative Research*, *JMIR Medical Informatics* and *PLOS Digital Health*. The closest match in evaluation design, an ablation of a rule-based safety architecture on author-generated synthetic records with no raters, was accepted by *JMIR Formative Research* in 103 days in October 2026.

### Cited Findings

**A. No patients and no clinician or user rating (synthetic, simulated, constructed or technical evaluation only)**

| Paper | Venue and type | What it is | How it was evaluated | Days |
|---|---|---|---|---|
| [Fortaleza 2026, SPECTRA Evidence Stack](https://pubmed.ncbi.nlm.nih.gov/42925227/) (**FT**, [doi](https://doi.org/10.2196/106266)); first affiliation is an undergraduate medical programme in Brazil | *JMIR Form Res* 10:e106266, Original Paper | Rule-based safety and evidence architecture; "This is a design specification, not a validation study: no clinical participants were involved" | 250 author-generated synthetic records, comparison of four rule configurations (ablation-like), threshold perturbation; no raters | 103 (12 Jul to 23 Oct 2026) |
| [Tsolakidis 2026, PLAN'EAT](https://pubmed.ncbi.nlm.nih.gov/42563987/) (**FT** back matter) | *Front Nutr* 13:1894893 | Expert-rule weekly meal planner (Greece) | 1,000 synthetic profiles, 16,000 weekly plans; authors call it in-silico technical validation | 32 |
| [Salkhanova 2026, NutriSteppe-AI](https://pubmed.ncbi.nlm.nih.gov/42514297/) (**FT** back matter) | *Nutrients* 18(14) | Linear programming, traffic-light gating and a constrained LLM (Kazakhstan) | 10,000 simulated profiles, 96.8% satisfied | 27 |
| [Marić 2026](https://pubmed.ncbi.nlm.nih.gov/42884591/) (**FT** back matter) | *Nutrients* 18(19) | Transparent rule-based prototype for diabetic menus with integer programming (Croatia) | 42 meals, all 117,649 combinations; no users or raters; claims only "technical feasibility within the evaluated datasets rather than clinical effectiveness" | 21 |
| [Dindukurthi 2026](https://pubmed.ncbi.nlm.nih.gov/42147035/) (**FT** back matter) | *Front Artif Intell* 9:1808444 | Graph-based nutrition advice for anaemia, hypertension and diabetes built on IFCT 2017 (India); "A language model is restricted to formatting graph-validated outputs" | Constructed profiles and an ablation; no raters | 59 |
| [Stefanidis 2022, PROTEIN](https://pubmed.ncbi.nlm.nih.gov/36297118/) | *Nutrients* 14(20):4435 | Rule-based diet recommender | 3,000 virtual users | 33 |
| [Papastratis 2024](https://pubmed.ncbi.nlm.nih.gov/38918477/) | *Sci Rep* 14:14620 | Generative model plus LLM meal planner | 3,000 virtual and 1,000 real profiles | 234 |
| [Gavai 2025](https://pubmed.ncbi.nlm.nih.gov/40327647/) (**FT** back matter) | *PLOS Digit Health* 4(5):e0000758 | Retrieval-augmented diet system for obesity and type 2 diabetes (Netherlands) | 1,000 generated recipes, 80.1% guideline adherence; no users | 77 |
| [Fu 2026, CARE](https://pubmed.ncbi.nlm.nih.gov/42195851/) | *Foods* 15(10) | Rule checks around generated diet output (China) | Rule compliance raised from 85.0% to 98.5% | 68 |
| [Sarani Rad 2024](https://pubmed.ncbi.nlm.nih.gov/39339715/) | *Nutrients* 16(18) | Personalised diabetes nutrition system | Use cases only | 24 |
| [Paidipati 2021](https://pubmed.ncbi.nlm.nih.gov/34360135/) | *IJERPH* 18(15) | Goal-programming diet from 62 Indian recipes (India) | Computed plans only | 39 |
| [Alaofè 2024](https://pubmed.ncbi.nlm.nih.gov/39176027/) | *Front Nutr* 11:1400594 | Goal-programming menus for type 2 diabetes from West African food tables (Benin, USA) | Computed menus only | 127 |
| [Germino 2023](https://pubmed.ncbi.nlm.nih.gov/38025946/) | *Front Big Data* 6:1086212 | Community food recommender | Technical evaluation | 266 |
| [Yera Toledo 2019](https://doi.org/10.1109/ACCESS.2019.2929413) (**FT**, local PDF, page 1) | *IEEE Access* 7:96695 | Food recommender using nutrition and preference | 50 synthetic users | 29 |
| [Cavallo 2023](https://pubmed.ncbi.nlm.nih.gov/37647301/) | *PLOS Digit Health* 2(8):e0000333 | Knowledge-based activity recommender for type 2 diabetes (UK) | "trained and simulated" on UK Biobank data; no users | 215 |
| [Templin 2026, PiPrO](https://pubmed.ncbi.nlm.nih.gov/41855168/) | *PLOS Digit Health* 5(3):e0001294 | Reinforcement learning (USA) | Simulation study | 225 |
| [Chatterjee 2026](https://pubmed.ncbi.nlm.nih.gov/42428009/) | *Front Artif Intell* 9:1834771 | Reinforcement-learning activity coach (Norway) | "exclusive use of synthetic behavioral data" | 69 |
| [Singh 2026](https://pubmed.ncbi.nlm.nih.gov/43100858/) | *Front Artif Intell* 9:1815026 | Machine learning plus rule-based exercise advice (India) | Technical evaluation | 219 |
| [Yang 2026](https://pubmed.ncbi.nlm.nih.gov/42628031/) | *JMIR Form Res* 10:e103345 | Human-governed AI framework (Korea) | Requirement mapping; no participants | 70 |
| [Ochoa 2021](https://pubmed.ncbi.nlm.nih.gov/34112161/) | *BMC Med Inform Decis Mak* 21:186 | Therapy recommender (Germany, Hungary) | Synthetic values drawn from a public database | 114 |
| [Deng 2026, CPGPrompt](https://pubmed.ncbi.nlm.nih.gov/41746783/) | *JAMIA* 33(4):855-862 | Guidelines turned into decision trees | Synthetic vignettes | 93 |
| [May 2025](https://pubmed.ncbi.nlm.nih.gov/41328496/) | *JMIR Med Inform* 13:e78332 | LLM on clinical letters (Germany) | 240 synthetic letters | 133 |
| [Rim 2026, SAFE_DTx](https://pubmed.ncbi.nlm.nih.gov/42789929/) | *JMIR Med Inform* 14:e78202, **Viewpoint** | Safety-first constrained planning (Korea) | In silico only; "No real-world patient data were used" | 418 |
| [Tajima 2026](https://pubmed.ncbi.nlm.nih.gov/42563628/) | *JMIR Nurs* 9:e99590 | Single author (Japan) | Pure simulation | 81 |
| [Bizer 2026](https://pubmed.ncbi.nlm.nih.gov/42253298/) | *Front Artif Intell* 9:1825365 | Clinical AI system (USA) | 300 simulated scenarios | 65 |
| [Shawon 2026](https://pubmed.ncbi.nlm.nih.gov/42832766/) | *JMIR AI* 5:e100772 | Patient-simulation framework (USA) | 500 simulated conversations with human annotation | 123 |
| [Tokatlı 2026, HepDecide](https://pubmed.ncbi.nlm.nih.gov/42940443/) | *Healthcare (Basel)* 14(20) | Decision-support prototype, single author (Turkey) | Public cohorts | 53 |
| [Duangnga 2026](https://pubmed.ncbi.nlm.nih.gov/43200412/) | *J Bodyw Mov Ther* 48:232-236 | Rule-based exercise decision support (Thailand) | Simulated vignettes | 50 |
| [Zhang K 2024, PAHFKB](https://pubmed.ncbi.nlm.nih.gov/39569397/) | *Digit Health* 10:20552076241299083 | Exercise-prescription knowledge base (China) | No users | 120 |
| [Parmar 2026, FUNNEL](https://pubmed.ncbi.nlm.nih.gov/43057723/) | *Appl Clin Inform* 17(5):1010-1014, Brief Scientific Communication | Retrieval pipeline | 50 queries over a 128-document synthetic corpus | not printed |

**B. Synthetic or simulated cases, plus a small clinician or user element**

| Paper | Venue and type | How it was evaluated | Rating element | Days |
|---|---|---|---|---|
| [Kern 2026, TrialTriage](https://pubmed.ncbi.nlm.nih.gov/42555231/) (**FT**, [PDF](https://formative.jmir.org/2026/1/e100779/PDF)); single author | *JMIR Form Res* 10:e100779 | LLM extraction plus deterministic rule engine on 90 synthetic cases | Five blinded clinicians classified 30 cases | 59 |
| [Rivera-García 2026](https://pubmed.ncbi.nlm.nih.gov/41712775/) (**FT** back matter) | *JMIR Form Res* 10:e76936 | Diabetes meal-plan kiosk (Mexico); neural network trained on synthetic data derived from national guidelines; load test | Heuristic evaluation and SUS 89 | 254 |
| [Rigamonti 2026, Tucuxi-CDSS](https://pubmed.ncbi.nlm.nih.gov/43019536/) (**FT** back matter) | *JMIR Med Inform* 14:e95203 | System architecture (Switzerland, Tanzania); unit tests, system tests, input fuzzing; 60 virtual patients | One human expert as comparator | 209 (13 Mar to 8 Oct 2026) |
| [Pétermann 2026](https://pubmed.ncbi.nlm.nih.gov/42906079/) | *JMIR Med Inform* 14:e93304 | 60 virtual patients (Switzerland) | One expert | 193 |
| [Arriola-Montenegro 2025, AnemiaCare HD](https://pubmed.ncbi.nlm.nih.gov/41459576/) | *Front Artif Intell* 8:1728320, Brief Research Report | 600 simulated scenarios (USA) | Two independent nephrologists | 44 |
| [Wang X 2026](https://pubmed.ncbi.nlm.nih.gov/42696728/) | *J Med Internet Res* 28:e95162 | Diet advice on 30 synthetic vignettes (China) | Three blinded reviewers | 160 |
| [Divanis 2026, MAI-DIET](https://pubmed.ncbi.nlm.nih.gov/42654242/) | *Nutrients* 18(16) | Rule-based plans for hypothetical adults | 103 professionals, mean 3.84 of 5 | 39 |
| [Spoladore 2024](https://pubmed.ncbi.nlm.nih.gov/38922666/) | *JMIR Med Inform* 12:e50980 | Ontology-based nutrition support | Seven dietitians, five cases, mean 4.23 of 5 | 280 |
| [Spoladore 2024](https://pubmed.ncbi.nlm.nih.gov/39126791/) | *Comput Biol Med* 180:109001 | Ontology-based decision support | Expert element (abstract) | 90 |
| [Perrero 2026](https://pubmed.ncbi.nlm.nih.gov/42682750/) | *Front Rehabil Sci* 7:1844420 | LLM exercise prescriptions for five simulated profiles, FITT-VP (Italy) | Two cardiac-rehabilitation specialists | 98 |
| [Yan X 2026, ShenNongDiet](https://pubmed.ncbi.nlm.nih.gov/42649519/) | *Chin Med* 21 | Knowledge graph plus retrieval diet recommender with contraindications, ablation | Expert evaluation | 62 |
| [Sha 2025](https://pubmed.ncbi.nlm.nih.gov/40840437/) | *JMIR Med Inform* 13:e75279 | Retrieval-augmented diet advice | Human evaluation | 92 |
| [Dolin 2024](https://pubmed.ncbi.nlm.nih.gov/38388174/) | *Appl Clin Inform* 15(2):378-387 | Decision support on synthetic scenarios | 13 clinicians and pharmacists | not noted |
| [Chou 2021](https://pubmed.ncbi.nlm.nih.gov/33763631/) | *JAMIA Open* 4(1):ooab023 | Synthetic data, then real data | Not noted | 405 |
| [Martinez-Gutierrez 2026](https://pubmed.ncbi.nlm.nih.gov/41649872/) | *JMIR Form Res* 10:e79209 | Simulation laboratory | 11 general practitioners | 156 |

**C. Labels built from the authors' own or guideline rules** (the weak point of the synthetic labelling function)

- [Fllatah 2026, *JMIR Form Res* 10:e81039](https://pubmed.ncbi.nlm.nih.gov/42139456/) (Saudi Arabia) used real data of 306 patients, but built the risk labels from guideline-derived rules and reported a decision-tree F1 of 0.9876; accepted after 260 days.
- [Kern 2026](https://formative.jmir.org/2026/1/e100779/PDF) concluded: "Because the evaluation used synthetic cases and label definitions aligned with the same protocol rules used to design the rule engine, these findings should be interpreted as proof of concept and implementation fidelity rather than evidence of real-world clinical performance."
- [Fortaleza 2026](https://doi.org/10.2196/106266) wrote: "The evaluation used synthetic data constructed to contain the patterns the architecture detects, so the rule-configuration comparison is an internal consistency check rather than an independent test."
- [Dindukurthi 2026](https://doi.org/10.3389/frai.2026.1808444) wrote that its results "primarily reflect internal consistency, ranking stability, and adherence to encoded nutritional constraints rather than validated clinical effectiveness".

**D. Papers with a first author affiliated in Bangladesh (affiliation read in the PubMed record)**

- Closest in kind: [Hasan 2026, CLIN-LLM, *PLoS One* 21(8):e0348611](https://pubmed.ncbi.nlm.nih.gov/42658861/), a safety-constrained hybrid on public data with clinician rating of 4.2 of 5, 251 days; [Raihan 2022, *Bioengineering* 9(7):281](https://pubmed.ncbi.nlm.nih.gov/35877332/), a smartphone expert system with 10 users, 54 days; [Himel 2024, MedLingua, *MethodsX* 12:102614](https://pubmed.ncbi.nlm.nih.gov/38439929/), a conceptual system, 44 days; [Sarker 2026, *Int J Food Sci* 2026:4314869](https://pubmed.ncbi.nlm.nih.gov/43156860/), nutrient imputation on USDA SR28, 123 days.
- *Digital Health* (SAGE): [Talukder 2024](https://pubmed.ncbi.nlm.nih.gov/39175924/), 135 days; [Roy 2025](https://pubmed.ncbi.nlm.nih.gov/40144051/), 114 days; [Mohi Uddin 2026](https://pubmed.ncbi.nlm.nih.gov/43217162/), 193 days.
- *BMC Medical Informatics and Decision Making*: [Rahman 2024](https://pubmed.ncbi.nlm.nih.gov/39251962/), 83 days; [Hossain MM 2026](https://pubmed.ncbi.nlm.nih.gov/41680779/), 143 days; [Hossain M 2026](https://pubmed.ncbi.nlm.nih.gov/43058706/), 132 days.
- JMIR journals: [Aktar 2021, *JMIR Med Inform* 9(4):e25884](https://pubmed.ncbi.nlm.nih.gov/33779565/), 121 days; [Kabir 2022, *JMIR Form Res* 6(9):e36118](https://pubmed.ncbi.nlm.nih.gov/36169989/), 199 days.
- *Frontiers in Digital Health*: [Sarker 2023](https://pubmed.ncbi.nlm.nih.gov/37250527/), 156 days; [Mahmud 2026, mini-review](https://pubmed.ncbi.nlm.nih.gov/42953604/), 165 days. *Health Informatics Journal*: [Ahammad 2025](https://pubmed.ncbi.nlm.nih.gov/40966185/), dates not printed.
- Most of these are machine-learning papers on patient or public datasets, not systems tested only on synthetic patients.

**E. Venues that recur, with days to acceptance of the papers above**

| Venue | Days to acceptance seen |
|---|---|
| *Nutrients* (MDPI) | 21, 24, 27, 33, 39 |
| *Frontiers in Artificial Intelligence* | 44, 59, 65, 69, 219 |
| *Frontiers in Nutrition* | 25, 32, 74, 127 |
| *JMIR Formative Research* | 59, 70, 103, 156, 199, 202, 254, 260 |
| *JMIR Medical Informatics* | 92, 121, 133, 193, 209, 280, 418 |
| *PLOS Digital Health* | 77, 215, 225 |
| *Digital Health* (SAGE) | 114, 120, 125, 135, 193, 202, 221 |
| *BMC Med Inform Decis Mak* | 83, 114, 132, 143, 360 |
| *JAMIA* / *JAMIA Open* | 93 / 405 |
| *PLoS One* | 251 |
| *IEEE Access* | 29 |

- A 2026 scoping review found at least 886 decision-support studies, of which "fewer than 3% applied ISE" (in silico evaluation) ([Dorosan 2026, *JMIR AI* 5:e72472](https://pubmed.ncbi.nlm.nih.gov/41875209/)).

### Inferences

- *JMIR Formative Research* offers the best precedent match overall: synthetic-only, single-author, student-affiliated and own-rule-labelled papers all passed there in 2026. SPECTRA matches the gate ablation, TrialTriage matches the "labels follow our own rules" problem, and the Rivera-García kiosk matches the "model trained on synthetic data from guidelines" design.
- *Frontiers in Artificial Intelligence* (Dindukurthi) is the best single match in subject matter: South Asian foods, the same diseases, IFCT 2017, an LLM limited to phrasing, constructed profiles and an ablation.
- *Nutrients* and *Frontiers in Nutrition* have the most meal-planning precedents and the shortest times.
- *PLOS Digital Health* has accepted diet and activity recommenders with no users.
- These are accepted papers only. They show that acceptance is possible, not how likely it is.

### Gaps

- Rejected manuscripts are not visible, so no acceptance probability can be given for this kind of paper.
- No paper was found that combines a contraindication-gate ablation, a physician-approval gate and Bangladeshi foods. Searched: PubMed, Exa web search and the local related-work notes.
- No Bangladeshi first-author paper was found that evaluated a diet or exercise system on synthetic patients only.

## 2. Counter-evidence: do editors refuse papers with no real users, synthetic data only, or labels from the authors' own rules? How strong is the desk-rejection risk, and what would fix it?

### Takeaway

Yes, at the clinical-informatics journals with a clinical-impact scope: *JMIR Medical Informatics* (since 4 September 2026) and the *International Journal of Medical Informatics* now say so in writing. Soundness-based journals (*PLOS One*, *BMC Med Inform Decis Mak*) and proof-of-concept journals (*JMIR Formative Research*, *PLOS Digital Health*) do not, and the fix most often implied is a small blinded rating by clinicians or dietitians.

### Cited Findings

**Journals whose written scope would turn this paper away**

- *JMIR Medical Informatics*, editorial of 4 September 2026: AI submissions "must demonstrate utility beyond algorithmic performance on static datasets. Studies should exhibit clinical applicability and maturity, such as integration into care workflows, deployment in routine practice, or robust external validation, with meaningful documented outcomes for patients or clinicians"; and "If you are refining a promising model that has not yet left the training environment, we would prefer to see it again once it has matured" ([Benis et al. 2026, 14:e109008](https://pmc.ncbi.nlm.nih.gov/articles/PMC13544690/)). The same text is on its [scope page](https://medinform.jmir.org/about-journal/focus-and-scope). Tucuxi-CDSS, submitted before the change, was still accepted on 8 October 2026 ([record](https://pubmed.ncbi.nlm.nih.gov/43019536/)).
- *International Journal of Medical Informatics* lists as out of scope "Studies whose primary outcome is technical model performance ... without prospective clinical deployment, validated patient or provider outcomes, or a documented Clinical Translation Roadmap" and "Conceptual models, frameworks, or architecture designs without implementation results or empirical evaluation". Limits are 3,000 words, 4 figures and 5 tables; "Failing to comply with these will result in rejection" ([guide for authors](https://www.sciencedirect.com/journal/international-journal-of-medical-informatics/publish/guide-for-authors)).
- *Journal of Medical Systems* names as desk-rejection reasons "narrow 'algorithm X vs Y on dataset Z' papers that do not address real deployment constraints" and "poor English or AI-generated text"; research papers are limited to 4,000 words ([submission guidelines](https://link.springer.com/journal/10916/submission-guidelines)).
- *Journal of Medical Internet Research* (flagship) takes no machine-learning papers unless there is a direct clinical effect or an independent dataset, and points them to JMIR Medical Informatics, JMIR Formative Research or JMIR AI ([editorial policies](https://www.jmir.org/ojs/index.php/jmir/about/editorialpolicies)).
- *Artificial Intelligence in Medicine* wants methodological novelty in AI: "mere application of well-known ... algorithms ... is not regarded as original research work" (highlight, [journal page](https://www.us.elsevierhealth.com/artificial-intelligence-in-medicine-0933-3657.html)).

**Editorials and comments that criticise simulated or synthetic-only evaluation**

- *NEJM AI*, 25 March 2025: synthetic multi-agent evaluation "if not tethered to extensive human validation, can veer from clinical reality to a machine simulacrum" (highlight, [Rodman et al.](https://doi.org/10.1056/aie2500143)).
- *npj Digital Medicine*, 7 October 2025: only 5% of recent LLM evaluations used real health-record data; "even preliminary evaluations warrant small-scale human-evaluations" ([comment](https://www.nature.com/articles/s41746-025-01963-x)).
- *The Lancet Digital Health*, 23 December 2025, complained of simulation studies wrongly labelled as randomised trials ([editorial](https://www.thelancet.com/journals/landig/article/PIIS2589-7500%2825%2900152-9/fulltext)); a comment there of 1 August 2025 says "Simulation studies serve as valuable tools … but their results need to be clearly differentiated from clinical validation" ([Kouzy et al.](https://www.thelancet.com/journals/landig/article/PIIS2589-7500(25)00065-2/fulltext)).
- *Drug Design, Development and Therapy*, 18 August 2026: "Virtual cohort size controls computational precision; it is not a clinical sample size."; "Treating virtual patients as independently observed participants in hypothesis tests is pseudoreplication and is not acceptable"; titles, abstracts and conclusions should identify the work as in silico ([Panos & Boeckler](https://www.tandfonline.com/doi/full/10.2147/DDDT.S646667)).
- A reviewer checklist from the *IJMI* editors asks who made the labels, how many annotators there were, their profession, and their agreement ([Cabitza & Campagner 2021](https://boa.unimib.it/bitstream/10281/324843/1/Editorial_IJMEDI%281%29.pdf)).
- *J Int Med Res* (SAGE): "In silico studies … should include some clinical interpretation (ideally, with external validation…)" (highlight, [author instructions](https://journals.sagepub.com/author-instructions/imr)).

**Statements that support a staged, technical-first paper**

- VALID-Diet, a 2026 framework for AI diet advice, puts arithmetic and target validity first, then safety and personalisation "using pre-specified case blueprints", and human oversight, workflow and outcomes "only after earlier gates are passed"; it is "not a regulatory standard or consensus guideline" ([Xu et al. 2026, *Front Nutr* 13:1957211](https://pubmed.ncbi.nlm.nih.gov/42947890/)).
- *JMIR Formative Research* covers "process evaluations, feasibility/pilot studies and other kinds of formative research and preliminary results" ([scope](https://formative.jmir.org/about-journal/focus-and-scope)); its 2026 flyer adds "a proof-of-concept" and says that studies using "surrogate metrics or proxy measures, rather than primary endpoints such as health outcomes, are also suitable" ([flyer](https://landingpage.jmirpublications.com/hubfs/00%20Marketing/2026%20Journal%20Flyers/JMIR_Flyer_JMIR-FormativeResearch_v2.pdf?hsLang=en)).
- *PLOS Digital Health* accepts methods, software and tools whose validation "may be met by including a proof-of-principle experiment or analysis"; it also asks for utility over existing alternatives and requires open-source release if the software is the main purpose ([submission guidelines](https://journals.plos.org/digitalhealth/s/submission-guidelines)). It also says "preliminary placeholder studies will not be considered" ([journal information](https://journals.plos.org/digitalhealth/s/journal-information)).
- *BMC Med Inform Decis Mak* "does not make editorial decisions based on the perceived interest or potential impact of a study" and has a Software article type ([submission guidelines](https://link.springer.com/journal/12911/submission-guidelines)); the median time to first decision is 7 days ([journal page](https://link.springer.com/journal/12911)).
- *PLOS One*: "editorial decisions do not rely on perceived significance or impact" ([guidelines](https://journals.plos.org/plosone/s/submission-guidelines)).
- JMIR journals: "Submissions containing evaluations are more likely to be accepted than those containing basic descriptions of services alone, unless the service includes significant innovation" ([selection criteria](https://formative.jmir.org/publishing-policies/criteria-for-selection-of-manuscripts)).

**Published selectivity figures**

- *IEEE Access*: average acceptance 20%, binary accept or reject ([about](https://ieeeaccess.ieee.org/about/), [guidelines](https://ieeeaccess.ieee.org/authors/submission-guidelines/)).
- *BMJ Health & Care Informatics*: acceptance 24%, median 90 days to first decision with review, impact factor 6.2 ([author page](https://informatics.bmj.com/pages/authors)).
- PLOS 2025 figures: one row reads 52 days to first decision, 236 days to publication, 33% accepted, 315 papers; by its alphabetical position it is *PLOS Digital Health* (the journal names were lost in extraction, so this is **to check**); the *PLOS One* row reads 32 days, 209 days and 26% ([PLOS metrics](https://plos.org/metrics/)).

**Models for a small rating study**

- Three blinded reviewers on 30 synthetic diet vignettes ([Wang X 2026](https://pubmed.ncbi.nlm.nih.gov/42696728/)); seven dietitians on five cases ([Spoladore 2024](https://pubmed.ncbi.nlm.nih.gov/38922666/)); five blinded clinicians on 30 synthetic cases ([Kern 2026](https://pubmed.ncbi.nlm.nih.gov/42555231/)); two independent nephrologists on simulated scenarios ([Arriola-Montenegro 2025](https://pubmed.ncbi.nlm.nih.gov/41459576/)); 103 professionals rating rule-based plans ([Divanis 2026](https://pubmed.ncbi.nlm.nih.gov/42654242/)).
- A preprint shows why rule compliance alone is weak evidence: a system with 98.5% rule compliance was rated safe by clinicians in 80.6% of cases ([FITTER, arXiv 2611.03983](https://arxiv.org/html/2611.03983), from the local notes).

### Inferences

- Desk-rejection risk by venue: **high** at *JMIR Medical Informatics*, *IJMI*, *Journal of Medical Systems*, *Artificial Intelligence in Medicine*, *JMIR* flagship, *NEJM AI* and *The Lancet Digital Health*; **moderate** at *PLOS Digital Health* (utility test, section-editor screen), *JAMIA Open* (also over its length limits), *BMJ Health & Care Informatics* and *Digital Health*; **lower** at *JMIR Formative Research*, *BMC Med Inform Decis Mak*, *PLOS One*, *Frontiers* and *Nutrients*.
- The most useful repair is a blinded rating of 30 to 60 synthetic plans by three or more dietitians or physicians, with agreement reported. It would answer the "own labels" criticism and the "no human" criticism together.
- Repairs that need no new people: say "synthetic" or "in silico" in the title and abstract; call the ranker result recovery of the authors' labelling function; use no significance tests that treat synthetic patients as a sample; publish code and synthetic data; attach a reporting checklist.

### Gaps

- No journal was found that states a formal ban on synthetic-only evaluation for *JMIR Formative Research*, *PLOS Digital Health*, *Frontiers*, *Nutrients*, *BMC Med Inform Decis Mak* or *Digital Health*.
- Desk-rejection rates are not published by any of these journals on the pages read.

## 3. AI-use policies: what must be disclosed, where, and is AI-drafted text or AI-written code allowed?

### Takeaway

No publisher read bans AI-assisted drafting or AI-assisted code outright, and all bar AI as an author; the condition is human responsibility plus disclosure. The strictest is JMIR, which asks for all generative-AI conversations as an appendix, and Springer Nature, whose 2026 page puts AI-generated core reasoning passed off as human in a "Not permitted" group.

### Cited Findings

| Body | Is AI drafting allowed? | Where to disclose | Prompts or transcripts | Date on page |
|---|---|---|---|---|
| ICMJE ([page](https://www.icmje.org/recommendations/browse/artificial-intelligence/ai-use-by-authors.html), [PDF](https://www.icmje.org/icmje-recommendations.pdf)) | "using AI for content generation must be considered in the context of the work" | Cover letter and the work itself: writing in acknowledgments, data collection, analysis and figures in methods | "tool used, version, and prompts where applicable" if AI was used to conduct the study | [January 2026](https://icmje.org/news-and-editorials/updated_recommendations_jan2026.html), new Section V |
| JMIR (highlight, [support page](https://support.jmir.org/hc/en-us/articles/13387268671771); [Leung 2023](https://www.jmir.org/2023/1/e51584)) | Yes with disclosure; AI-generated text "should be presented as blockquote, textbox or figure" | Question at submission and at each resubmission; published as its own section at the end of the article | "submit all generative AI conversations used in the preparation of the manuscript as a Multimedia Appendix" | 23 October 2026 |
| PLOS ([page](https://journals.plos.org/digitalhealth/s/ethical-publishing-practice)) | "AI tools may be used to support development or revision of a PLOS submission. However, articles should report the listed authors' own work and ideas" | Methods section, Acknowledgements or figure legends: tool names, how used, what was affected, how validity was evaluated | Not asked | none |
| Springer Nature ([page](https://www.nature.com/nature-portfolio/editorial-policies/ai)) | Polishing permitted; drafting and "extensive copy editing or writing support" "Permitted with human oversight, verification, and transparency through disclosure"; presenting AI-generated hypotheses, analyses or conclusions as human "Not permitted" | Disclosure in the manuscript | Not on this page; *J Med Syst* asks for "prompts and inputs (or representative prompts)" ([guidelines](https://link.springer.com/journal/10916/submission-guidelines)) | © 2026 |
| Elsevier ([page](https://www.elsevier.com/about/policies-and-standards/generative-ai-policies-for-journals)) | "AI tools may support drafting or improving clarity, but they must not replace your intellectual contribution." | Separate AI declaration, published; research use in Methods | Keep records | December 2026 |
| SAGE ([page](https://www.sagepub.com/journals/publication-ethics-policies/artificial-intelligence-policy)) | Yes; authors must be able to "understand, explain, verify, and defend" the work | Title page and main manuscript; must disclose "generating or materially modifying computer code used in the research", synthetic data and agentic workflows | Not asked | none |
| OUP / AMIA ([JAMIA](https://academic.oup.com/jamia/pages/General_Instructions)) | Yes with disclosure | "should be disclosed both in cover letters to editors and in the Methods or Acknowledgements section" (names writing code) | Not asked | none |
| BMJ ([page](https://authors.bmj.com/policies/ai-use/)) | "BMJ will consider content where AI technologies are used. Our approach is one of transparency" | Contributor section; Methods if used in the research | "Consider including a summary of the input, output, and the way in which the AI output was reviewed" | 7 September 2023 |
| IEEE ([page](https://open.ieee.org/author-guidelines-for-artificial-intelligence-ai-generated-text/)) | Yes with disclosure | Acknowledgments: text, figures, images and code; name the system, the sections and the level of use | Not asked | 16 April 2024 |
| ACM ([page](https://www.acm.org/publications/policies/new-acm-policy-on-authorship)) | Yes; "ACM no longer requires the disclosure" of writing assistance | Methods, for research use including code, simulations and datasets | Not asked | 14 May 2026 |
| Frontiers ([page](https://www.frontiersin.org/guidelines/policies-and-publication-ethics)) | Yes with disclosure | Asked at submission; "Any disclosed use is published with the final article"; tool, version, purpose, verification | "retain relevant prompts, outputs, original files and verification records. These records may be requested" | none |
| MDPI ([page](https://www.mdpi.com/ethics)) | Yes with disclosure | Cover letter; Methods; Acknowledgments | "The prompts used should be described" | none |

- IEEE Access adds: "The sections of the paper that use AI-generated text shall have a citation to the AI system used to generate the text." ([guidelines](https://ieeeaccess.ieee.org/authors/submission-guidelines/)).
- ICMJE: "Nondisclosure of AI use may require corrective action and may be construed as misconduct in some circumstances" ([page](https://www.icmje.org/recommendations/browse/artificial-intelligence/ai-use-by-authors.html)).
- JMIR: "The submission of manuscripts that are solely or to a large extent written by generative AI without proper disclosure constitutes academic misconduct." (highlight, [support page](https://support.jmir.org/hc/en-us/articles/13387268671771)).
- AI figures: Elsevier permits them "only in specific circumstances" and bars general image generators for graphical abstracts ([page](https://www.elsevier.com/about/policies-and-standards/generative-ai-policies-for-journals)); PLOS allows them if disclosed in the legend ([page](https://journals.plos.org/digitalhealth/s/ethical-publishing-practice)).
- Practice in a JMIR journal, November 2026: SPECTRA stated "From July through November 2026, the authors used GitHub Copilot, Anthropic Claude … and ChatGPT (OpenAI) during manuscript preparation and revision" and supplied "A categorized log and representative paraphrased examples", not full transcripts ([Fortaleza 2026](https://doi.org/10.2196/106266)).
- Practice elsewhere: Marić named "GPT-5.6 Sol" for language checking ([*Nutrients*](https://pubmed.ncbi.nlm.nih.gov/42884591/)); Salkhanova named Claude Sonnet 4.6 for prose refinement ([*Nutrients*](https://pubmed.ncbi.nlm.nih.gov/42514297/)); Kern named Claude for text editing and three tables ([*JMIR Form Res*](https://formative.jmir.org/2026/1/e100779/PDF)).

### Inferences

- AI drafting does not close any venue read, provided it is disclosed. It costs most at JMIR, where a conversation log must be prepared; start keeping it now.
- One disclosure text can serve every venue if it names the tools and versions, separates drafting from coding, says which sections were affected, and says how the authors checked the output, with a methods paragraph for the code.
- The tightest reading is Springer Nature's: the design ideas, analysis choices and conclusions must be the authors' own and be described as such.

### Gaps

- BMC's own AI page could not be read (HTTP 503); the Springer Nature page is used in its place.
- support.jmir.org refused automated access (HTTP 403), so its wording comes from search extracts and from the 2023 editorial.

## 4. Preprint policies: do these publishers accept preprints, and would medRxiv or arXiv take this paper?

### Takeaway

Preprints are accepted by every publisher checked. medRxiv is the better fit, because it takes full computational health papers but not tool announcements or student theses; arXiv now needs a personal endorsement for new authors and bans authors for a year over unchecked AI output.

### Cited Findings

- medRxiv: "Complete health-related research articles summarizing new experimental or computational methods and tools are appropriate", but not "Announcements of tools or services" or "Theses/undergraduate dissertations, term papers"; screening takes 2 to 4 days; AI use "should be detailed in manuscripts"; a preprint cannot be removed; an ethics statement is required where "human subjects, samples or data were used" ([FAQ](https://www.medrxiv.org/about/FAQ)).
- medRxiv transfers directly to JMIR, *PLOS Digital Health*, *PLOS One*, *BMJ Health & Care Informatics*, *BMJ Nutrition Prevention & Health* and *Oxford Open Digital Health*, among others ([submission page](https://www.medrxiv.org/submit-a-manuscript)).
- arXiv, since 21 January 2026: a new author needs an institutional email and earlier authorship in the domain, or a personal endorsement ([blog](https://blog.arxiv.org/2026/01/21/attention-authors-updated-endorsement-policy/), [help](https://info.arxiv.org/help/endorsement.html)).
- arXiv's rule that computer-science review and position papers need prior peer review (31 October 2025) does not cover research papers ([blog](https://blog.arxiv.org/2025/10/31/)); it may decline "course projects, research proposals" and wants significant generative-AI use reported ([moderation](https://info.arxiv.org/help/moderation/index.html)); new submissions are limited to two a month since October 2026 ([blog](https://blog.arxiv.org/category/arxiv-updates/)).
- arXiv one-year ban: announced by its computer-science chair on 14 May 2026 for papers with, for example, hallucinated references or leftover LLM comments ([TechCrunch](https://techcrunch.com/2026/05/16/research-repository-arxiv-will-ban-authors-for-a-year-if-they-let-ai-do-all-the-work), [CERN Courier](https://cerncourier.com/a/arxivs-one-strike-rule-on-ai/)); a third party found no arXiv page stating it on 17 November 2026 ([Papex](https://papex.org/blog/arxiv-two-submissions-per-month-limit)).
- PLOS: "Posting a manuscript on a preprint server does not impact consideration of the manuscript at any PLOS journal" ([guidelines](https://journals.plos.org/digitalhealth/s/submission-guidelines)).
- BMJ: "fully supports and encourages the archiving of preprints in any recognised, not-for-profit, preprint server"; the DOI must be given at submission ([policy](https://authors.bmj.com/policies/preprints/)).
- Springer Nature: preprints are "not considered prior publication and will not jeopardize consideration" ([support page](https://support.nature.com/en/support/solutions/articles/6000258807-preprints)).
- SAGE: varies by journal ([policy](https://journalssolutions.sagepub.com/support/solutions/articles/7000044945-what-is-sage-s-policy-on-prior-publication-)); *Digital Health* "Accepts preprints? Yes" ([instructions](https://journals.sagepub.com/author-instructions/DHJ)).
- JAMIA: a preprint "does not prevent submission" ([instructions](https://academic.oup.com/jamia/pages/General_Instructions)).
- Frontiers supports preprints, wants them named in the acknowledgments and references, and allows thesis content ([policies](https://www.frontiersin.org/guidelines/policies-and-publication-ethics)).
- ACM: arXiv posting is not prior publication ([policy](https://www.acm.org/publications/policies/new-acm-policy-on-authorship), **to check** the page).
- Elsevier, IEEE and JMIR are listed as unrestricted by a third party ([Wikipedia, 21 March 2026](https://en.wikipedia.org/wiki/List_of_academic_publishers_by_preprint_policy), **to check** against official pages).

### Inferences

- medRxiv would probably accept the paper if it is written as a research article with methods and results, not as a product description and not as a thesis chapter.
- For a first-time arXiv author, the endorsement rule means finding a personal endorser.
- Every reference must be checked before posting: a hallucinated reference is named as grounds for the arXiv ban and for desk rejection at *Journal of Medical Systems*.

### Gaps

- Official current wording for MDPI, IEEE, Elsevier and JMIR preprint policies: to check.

## 5. Ethics and data: what statement is wanted when no humans took part, what must be shared, and what about data taken from published food tables?

### Takeaway

Every venue wants an explicit "no human participants, synthetic data only, approval not required" statement rather than silence. The real obstacle is data: IFCT 2017 forbids storing or reproducing it electronically "for creating a product" without written permission, which conflicts with open-data rules.

### Cited Findings

**Ethics statements**

- PLOS: "If approval was not obtained, the authors must provide a detailed statement explaining why it was not needed" ([guidelines](https://journals.plos.org/digitalhealth/s/submission-guidelines)). Accepted example: "This study does not involve human participants or live subjects. All data used … publicly available, open-source datasets, and therefore, ethical approval was not required." ([Gavai 2025](https://doi.org/10.1371/journal.pdig.0000758)).
- JMIR: "Alternatively, if an ethics review was not sought, briefly explain the authors' rationale, citing relevant institutional or local policies." (highlight, [support page, 24 July 2026](https://support.jmir.org/hc/en-us/articles/37982552280987)). Accepted examples: "This study did not involve human subjects and did not use actual patient data… it did not constitute human subjects research and did not require institutional review board review" ([Kern 2026](https://formative.jmir.org/2026/1/e100779/PDF)); Fortaleza cites the national resolution as well ([2026](https://doi.org/10.2196/106266)).
- MDPI: "Not applicable." for studies without humans or animals ([Nutrients instructions](https://www.mdpi.com/journal/nutrients/instructions)). Accepted example: "Not applicable. This study reports system development and algorithmic validation only. No human participants were enrolled and no patient data were used." ([Salkhanova 2026](https://doi.org/10.3390/nu18142228)).
- SAGE *Digital Health*: "If ethical approval was not required, you need to explicitly state this." ([instructions](https://journals.sagepub.com/author-instructions/DHJ)). *JAMIA Open*: "If no ethical approvals were required, please state this." ([instructions](https://academic.oup.com/jamiaopen/pages/general_instructions)).
- If a rating study by clinicians is added, the raters are participants: MDPI says that for surveys and questionnaires, where approval is not required, authors must "either provide an exemption from the ethics committee or cite the local or national legislation" ([Nutrients instructions](https://www.mdpi.com/journal/nutrients/instructions)).

**Code and data**

- PLOS: "require authors to make all data underlying the findings … fully available without restriction, with rare exception"; software that is the main purpose "must be open source, deposited in an appropriate archive, and conform to the Open Source Definition" ([guidelines](https://journals.plos.org/digitalhealth/s/submission-guidelines)).
- *JAMIA Open*: non-sensitive data must be public; an Application Note must link a public code repository ([instructions](https://academic.oup.com/jamiaopen/pages/general_instructions)).
- MDPI: "For work where novel computer code was developed, authors should release the code either by depositing in a recognized, public repository or uploading as supplementary information"; a template exists for third-party data ("Restrictions apply to the availability of these data…") and for data derived from public-domain sources ([Nutrients instructions](https://www.mdpi.com/journal/nutrients/instructions)).
- BMC: the availability section is mandatory; for software it must give project name, home page, archived version, operating system, language and licence ([guidelines](https://link.springer.com/journal/12911/submission-guidelines)).
- Frontiers: a Data Availability Statement is mandatory and has a third-party template ([policies](https://www.frontiersin.org/guidelines/policies-and-publication-ethics)).

**Food composition tables**

- USDA FoodData Central: "in the public domain and they are not copyrighted", CC0 1.0 ([USDA](https://fdc.nal.usda.gov/index.html)).
- IFCT 2017: "no part of this publication can be stored or reproduced in any electronic format for creating a product without the prior written permission of the National Institute of Nutrition, Hyderabad." ([IFCT 2017 PDF](https://nin.res.in/ebooks/IFCT2017_16122024.pdf)).
- FCTB 2013: FAO lists it as "Free access" ([FAO](https://www.fao.org/food-composition/tables-and-databases/detail/(country--date)-title-1/en)); no copyright or licence statement appears in the first pages read ([PDF](https://www.fao.org/fileadmin/templates/food_composition/documents/FCT_10_2_14_final_version.pdf)).
- FAO/INFOODS databases are CC BY 4.0 ([FAO terms](https://www.fao.org/contact-us/terms/db-terms-of-use)).

### Inferences

- Write to the National Institute of Nutrition for permission before submission, or release the merged food table without the IFCT-derived values and give a script that rebuilds it from the source.
- PLOS is the strictest on this point. A paper elsewhere can state a third-party restriction.
- Dindukurthi 2026 shows that a paper built on IFCT 2017 can be published; what it said about sharing the data is **to check**.

### Gaps

- FCTB 2013 licence: not found in the part of the PDF read; the rest was not read.
- Whether a Bangladeshi institution needs a formal exemption letter for synthetic-only work: not found.

## 6. Reporting guidelines: which applies, and does the publisher require a checklist?

### Takeaway

No reporting guideline was written for this design. STARE-HI fits the paper as a whole, CREMLS or TRIPOD+AI fits only the re-ranking models, and DECIDE-AI does not apply because nobody was treated.

### Cited Findings

| Guideline | Stated scope | Applies here? |
|---|---|---|
| [STARE-HI](https://pmc.ncbi.nlm.nih.gov/articles/PMC3799207/) | Health-informatics evaluation; "measuring or exploring properties of a health information system (in planning, development, implementation, or operation)"; 35 items | Yes, best overall fit; used by the [Rivera-García kiosk paper](https://pubmed.ncbi.nlm.nih.gov/41712775/) |
| [CREMLS](https://www.jmir.org/2024/1/e52508) | "limited to ML models using structured data that are trained and evaluated in silico and in shadow mode"; 37 items ([list](https://www.jmir.org/2023/1/e48763)) | Yes, for the re-rankers |
| [TRIPOD+AI](https://pmc.ncbi.nlm.nih.gov/articles/PMC11019967/) | "development of a prediction model, the evaluation (validation) of prediction model performance, or both" | In part: the re-rankers predict a score, not a health outcome |
| [TRIPOD-LLM](https://www.nature.com/articles/s41591-024-03425-5) | Studies "developing, tuning, prompt engineering or evaluating an LLM" | Only if the LLM is evaluated; used by [Kern 2026](https://pubmed.ncbi.nlm.nih.gov/42555231/) |
| [DECIDE-AI](https://www.bmj.com/content/377/bmj-2022-070904) | "early stage live clinical evaluation", where decisions affect care | No |
| [MI-CLAIM](https://pmc.ncbi.nlm.nih.gov/articles/PMC7538196/) | Clinical AI modelling | In part |
| [STRESS](https://equator-network.org/reporting-guidelines/strengthening-the-reporting-of-empirical-simulation-studies-introducing-the-stress-guidelines/) | Discrete-event, agent-based and system-dynamics simulation | No |
| [ADEMP](https://onlinelibrary.wiley.com/doi/10.1002/sim.8086) | Simulation studies of statistical methods | No; useful as a template for describing the synthetic patients |
| CHART | Chatbot health advice (named in TRIPOD-LLM); page not opened, **to check** | Probably not |

- A guideline for synthetic health data (DOSSIER) was only registered on 19 November 2026, and its protocol says "no reporting guideline exists for this type of study" ([OSF](https://doi.org/10.17605/osf.io/r4ph7)).
- Checklist rules: JMIR recommends TRIPOD and CREMLS, and requires iCHECK-DH for digital-health implementation reports (highlight, [table of 15 October 2026](https://support.jmir.org/hc/en-us/articles/115001575267)); *JMIR AI* asks for all relevant checklists ([instructions](https://ai.jmir.org/author-information/instructions-for-authors)); SAGE *Digital Health* says "You will need to upload the appropriate checklist with your submission." ([instructions](https://journals.sagepub.com/author-instructions/DHJ)); *IJMI* requires its machine-learning checklist ([guide](https://www.sciencedirect.com/journal/international-journal-of-medical-informatics/publish/guide-for-authors)); PLOS refers authors to EQUATOR ([guidelines](https://journals.plos.org/digitalhealth/s/submission-guidelines)).

### Inferences

- Attach STARE-HI for the system and CREMLS (JMIR) or TRIPOD+AI (others) for the re-rankers, with items that do not apply marked and explained.

### Gaps

- *Nutrients*: only PRISMA, CONSORT and ARRIVE requirements were seen; nothing for software or modelling papers.

## 7. Venue quality: what do Bangladeshi universities and the UGC usually count, and which journals carry warnings?

### Takeaway

Indexing in Scopus or Web of Science is what the rules read ask for; no official UGC quartile rule was found. Avoid *Cureus* (delisted) and *Scientific Reports* for now (new papers not indexed in PubMed); treat MDPI and Frontiers journals as indexed but sometimes discounted.

### Cited Findings

**Bangladesh**

- The UGC lists a policy on teacher recruitment and promotion at private universities ([UGC forms page](https://ugc.gov.bd/service-details/forms-private-uni)); its text was not read (**to check**).
- The planned public-university policy asked for publications "in recognised journals" ([The Business Standard, 28 June 2021](https://publisher.tbsnews.net/bangladesh/education/ugc-plans-unified-public-university-staff-hiring-policy-267157)).
- One private university's 2026 rules, "As per UGC Guidelines", ask for at least one, two or three Scopus- or Web of Science-indexed papers by rank ([BIU service rules](https://biu.ac.bd/wp-content/uploads/2026/08/BIU-Service-Rules-2026.pdf)).
- ULAB pays by Scopus quartile (Q1 35,000, Q2 30,000, Q3 and Q4 25,000 BDT) and 10,000 BDT for student papers in Scopus, IEEE or Web of Science ([ULAB](https://ulab.edu.bd/services/research-and-publication-rewards)).
- IUBAT prefers indexed journals such as Scopus ([IUBAT](https://iubat.edu/requirements/)). A University of Dhaka circular refuses predatory journals ([circular, undated](https://jobs.du.ac.bd/storage/circular/2hlXow6lEGza2GfnRvheZX1xvbNlJXndGj2bYPDl.pdf)).
- A UGC member said in December 2022 that journals must have an impact factor for the UGC publication fund ([The Daily Campus](https://thedailycampus.com/ugc/107889)).

**Warnings**

- *Cureus*: removed from Web of Science on 27 October 2025, no impact factor ([Retraction Watch](https://retractionwatch.com/2025/10/27/embattled-journal-cureus-delisted-from-web-of-science-loses-impact-factor/)); may reapply in October 2027 ([Cureus, 5 November 2026](https://blog.cureus.com/cureus-web-of-science-update)).
- *Scientific Reports*: the US National Library of Medicine paused indexing of new papers during a re-evaluation ([Retraction Watch, 30 October 2026](https://retractionwatch.com/2026/10/30/scientific-reports-pubmed-on-hold-national-library-medicine-evaluation/)); one university library advises caution ([Rockefeller, 2 November 2026](https://librarynews.rockefeller.edu/index.php/2026/11/02/scientific-reports-under-review-by-nlm/)).
- *Heliyon*: hold lifted on 14 May 2026 after an audit with 687 retractions ([Retraction Watch](https://retractionwatch.com/2026/08/07/clarivate-removes-hold-mega-journal-heliyon-after-internal-audit/)).
- *IJERPH*: delisted from Web of Science in 2023 ([Retraction Watch](https://retractionwatch.com/2024/09/30/web-of-science-puts-mega-journals-cureus-and-heliyon-on-hold/)).
- MDPI and Frontiers: Finland's publication forum moved 271 journals (193 MDPI, 78 Frontiers) to level 0 from 2025 ([Retraction Watch](https://retractionwatch.com/2024/12/24/finland-publication-forum-will-downgrade-hundreds-of-frontiers-and-mdpi-journals/)), including *Nutrients* and *Frontiers in Nutrition*, while calling them "not considered predatory" ([Helsinki document](https://helda.helsinki.fi/server/api/core/bitstreams/8477d710-e999-4128-80ba-216f1e7bf2f3/content)).
- Frontiers retracted 122 papers in five journals in July 2025, none of them a candidate here ([Retraction Watch](https://retractionwatch.com/2025/07/29/frontiers-retract-122-articles-links-thousands-other-publishers-journals-to-unethical-network/)).
- Clarivate: "around 85% of journals put on hold are ultimately delisted" ([2 April 2026](https://clarivate.com/academia-government/blog/why-journals-are-put-on-hold-in-web-of-science-core-collection-and-how-research-integrity-guides-the-process/)).

### Inferences

- A Scopus-indexed journal of any quartile satisfies the rules read; a Q1 or Q2 journal earns more where universities pay by quartile.
- For the candidates, no hold or delisting report was found in December 2026 for *Nutrients*, *Frontiers in Artificial Intelligence*, *Frontiers in Nutrition*, *JMIR Formative Research*, *JMIR Medical Informatics*, *PLOS Digital Health*, *PLOS One*, *BMC Med Inform Decis Mak*, *Digital Health* or *IEEE Access*.

### Gaps

- The Web of Science Master Journal List and the Scopus source list were not opened, so current indexing is not confirmed there.
- The author's own university rule was not looked up, for privacy; the author must ask.
