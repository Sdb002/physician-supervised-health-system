# Missing nutrient values in food composition data: how to record, fill and report them

*Compiled 2026-11-23 for the Bangladesh diet-planning app, whose food table (from FCTB 2013, IFCT 2017 and USDA SR28) stores every unreported nutrient as 0. "Opened" means the full text was read: PDFs were downloaded and their text extracted. Anything taken only from a search-result snippet is marked **unverified**. Page numbers are the document's printed numbers unless marked "PDF p.".*

## 1. What Greenfield & Southgate (2003), the FAO/INFOODS Food Matching (2012) and Converting Units (2012) guidelines, and EuroFIR say about missing, zero and trace values, and about borrowing

### Takeaway
All four separate three states that the app's table currently merges: not reported (missing), trace, and zero. Greenfield & Southgate say "Missing values must never be assigned a zero value", and EuroFIR says zero is used "only when absence of the nutrient is confirmed". All of them expect gaps to be filled for intake work, but only with documented values. The first choice is the same food in another form or from the same origin, converted by water (dry-matter) content; a similar food comes next. Each borrowed value records its source table, food code and method, and gets a match-quality code.

### Cited Findings

**Greenfield & Southgate, *Food Composition Data*, 2nd ed. (FAO, 2003), Chapter 9 "Conventions and modes of expression" (opened)**
- "It is virtually impossible to have complete data sets for all nutrients. It is essential that the database identifies missing values and alerts the user whenever food items with missing values are selected for entry or retrieval. This is particularly important in software programs in which calculated nutrient intakes (or calculated nutrient composition of recipes) with missing values need to be flagged for the attention of the user. Missing values must never be assigned a zero value." — [Greenfield & Southgate 2003, ch. 9](https://www.fao.org/4/y4705e/y4705E14.htm)
- On zero: "Zero may be used when it has been shown analytically that a constituent is not present in the food sample." Strictly, zero means the amount is below the method's detection or quantification limit. For amounts below the nutritionally significant level, "it is however preferable to use the designation 'trace'". The exception is where "there is good reason to believe that none of the constituent is present, for example vitamin B12 in plant foods"; such values may be called "assumed" or "presumed" zero. — [Greenfield & Southgate 2003, ch. 9](https://www.fao.org/4/y4705e/y4705E14.htm)
- On trace: "'Trace' signifies that the constituent is present, but at a level that cannot be measured adequately. It may also be used when the level is judged to be nutritionally insignificant. It is desirable to define these limits in the database documentation." Table 9.1 proposes limits per constituent; for example, where values are given to 0.1 g/100 g, "trace" is "less than 0.06 g/100 g". — [Greenfield & Southgate 2003, ch. 9](https://www.fao.org/4/y4705e/y4705E14.htm)
- On imputed values: "an estimated or imputed value, based on a similar food, may be substituted for a missing analytical value ... Each imputed value should be fully documented for data type and source/origin." Calculated (recipe) foods should say so in the description, with a field listing the ingredient records used. — [Greenfield & Southgate 2003, ch. 9](https://www.fao.org/4/y4705e/y4705E14.htm)

**Greenfield & Southgate 2003, Chapter 11 "Guidelines for the use of food composition data" (opened)**
- "Clearly, then, zero must not be used for missing values in computations. If the database compilers have not supplied guesstimates, then a practical alternative would be for the user to assign estimated values to fill these gaps, or alternatively to substitute averages derived from known values for foods of the same type. Estimates prepared by careful interpretation of data on related foods are acceptable in nutritional studies, provided that their use is clearly noted. If computations of intake have to be made using zeros for missing values, the summation should be marked with a 'not less than' sign and the programme must be written accordingly." — [Greenfield & Southgate 2003, ch. 11](https://www.fao.org/4/y4705e/y4705E16.htm)
- Where filling matters most: "low levels of a nutrient in a food that is regularly consumed are more important than high levels in a rarely consumed food such as a luxury item. Both frequency of consumption and nutrient concentration must be judged against the normal range of total intake of the nutrient in question." — [Greenfield & Southgate 2003, ch. 11](https://www.fao.org/4/y4705e/y4705E16.htm)
- Listed among common user errors: "errors in matching nutritionally different foods when substituting for missing foods in the tables/database" and "failure to include provitamin A compounds when calculating vitamin A intakes". — [Greenfield & Southgate 2003, ch. 11](https://www.fao.org/4/y4705e/y4705E16.htm)

**FAO/INFOODS Guidelines for Food Matching, version 1.2 (FAO, 2012) (opened)**
- "To properly assess nutrient intake, there can be no missing food composition values, and therefore, a food match must be made." (p. 4) — [FAO/INFOODS Food Matching v1.2](https://www.fao.org/fileadmin/templates/food_composition/documents/upload/INFOODSGuidelinesforFoodMatching_version_1_2.pdf)
- "If some food components of interest are not available in the chosen FCT/FCDB, the missing values will need to be imputed from another FCT/FCDB, or other sources of food composition data (e.g. scientific articles, theses, university reports, websites of manufacturers, and information on labels). However, it is necessary to document this match." (p. 4) — [FAO/INFOODS Food Matching v1.2](https://www.fao.org/fileadmin/templates/food_composition/documents/upload/INFOODSGuidelinesforFoodMatching_version_1_2.pdf)
- The search is stepwise: look for the highest-quality match, then the next level down. Every match is documented, and "the overall quality of food matching should be discussed in the presentation of the final estimations of nutrient intakes or dietary assessment" (p. 4). — [FAO/INFOODS Food Matching v1.2](https://www.fao.org/fileadmin/templates/food_composition/documents/upload/INFOODSGuidelinesforFoodMatching_version_1_2.pdf)
- Where to spend the effort: the overall quality "is mainly determined by the quality of the food matches of foods consumed in significant quantities and those with high concentrations of the food components of interest (even if they are consumed in small amounts)". The key-food approach takes "those foods in the food supply which contribute to 75% of a nutrient intake" (p. 5). — [FAO/INFOODS Food Matching v1.2](https://www.fao.org/fileadmin/templates/food_composition/documents/upload/INFOODSGuidelinesforFoodMatching_version_1_2.pdf)
- Quality codes (Table 1, pp. 6–7):
  - A: exact match of the food and all its descriptors, with component definitions to international standards.
  - B: the mean of several items; a recipe calculated with yield and retention factors; or a similar food "(of a similar botanical origin)", for example the mean of at least three dark green leaves for cassava leaves.
  - C: "The food is very different but it is the closest match possible" (camel meat matched with beef); recipes without yield or retention factors; raw values applied to cooked dishes; non-standard component definitions.
  - Sub-classes A2, B2 and C2 cover weighted multiple matches, and D covers values from a default table.

  — [FAO/INFOODS Food Matching v1.2](https://www.fao.org/fileadmin/templates/food_composition/documents/upload/INFOODSGuidelinesforFoodMatching_version_1_2.pdf)
- For B matches built from similar foods: "Foods which are well known as source of a particular food component should be avoided (in other words, exclude extreme values), because a bias could be introduced." (p. 7) — [FAO/INFOODS Food Matching v1.2](https://www.fao.org/fileadmin/templates/food_composition/documents/upload/INFOODSGuidelinesforFoodMatching_version_1_2.pdf)
- "If food component values are borrowed from a different FCT to the one being matched, a different quality code should be used to indicate this (e.g. D match above). It is generally better to take an A-match from another FCT than to put a C-match from the FCT of interest." (p. 7) — [FAO/INFOODS Food Matching v1.2](https://www.fao.org/fileadmin/templates/food_composition/documents/upload/INFOODSGuidelinesforFoodMatching_version_1_2.pdf)
- For the same food from a different species, "the quality code depends on food and nutrients of interest". Butter from cow and buffalo milk is a B match for proximates but a C match for fatty acids (p. 7, footnote 1). — [FAO/INFOODS Food Matching v1.2](https://www.fao.org/fileadmin/templates/food_composition/documents/upload/INFOODSGuidelinesforFoodMatching_version_1_2.pdf)
- "In general, water is the most important nutrient to check the food description and the concordance between two foods. Therefore, the water contents always have to be compared when matching foods." (p. 8) — [FAO/INFOODS Food Matching v1.2](https://www.fao.org/fileadmin/templates/food_composition/documents/upload/INFOODSGuidelinesforFoodMatching_version_1_2.pdf)
- "When estimating selected nutrients from another food and the difference in the water content is higher than 10 %, it is recommended to adjust all nutrients accordingly. If between the two foods the difference in fat content is higher than 10 %, the fat related components should be adjusted accordingly." (p. 9) — [FAO/INFOODS Food Matching v1.2](https://www.fao.org/fileadmin/templates/food_composition/documents/upload/INFOODSGuidelinesforFoodMatching_version_1_2.pdf)
- Documentation at value level: "If any food components have been estimated, details should be provided at component value level", and "If any component values have been borrowed from a different FCT to the one under consideration, details (source, food code) should be provided." Assuming a zero is itself listed as an estimate: "assuming a zero value, e.g. no fibre in meat" (pp. 8–9). — [FAO/INFOODS Food Matching v1.2](https://www.fao.org/fileadmin/templates/food_composition/documents/upload/INFOODSGuidelinesforFoodMatching_version_1_2.pdf)
- On biodiversity: "In different varieties of the same species, the composition of macronutrients can vary 10-fold and micronutrients by up to 1000-fold, representing the same variation as found between species." The edible portion must be checked "carefully when borrowing data from other countries" (Table 2, p. 10). — [FAO/INFOODS Food Matching v1.2](https://www.fao.org/fileadmin/templates/food_composition/documents/upload/INFOODSGuidelinesforFoodMatching_version_1_2.pdf)
- Fish edible portion (Annex 1, p. 15): if it is not known whether a sardine is eaten whole or as a fillet, "Values of calcium, vitamin A and fat may vary substantially". — [FAO/INFOODS Food Matching v1.2](https://www.fao.org/fileadmin/templates/food_composition/documents/upload/INFOODSGuidelinesforFoodMatching_version_1_2.pdf)
- Dried foods (Annex 1, p. 14): raw green leaves "cannot be matched to green leaves, sun-dried. This would lead to a major underestimation of food component values." "Values for dried food may be calculated using values from raw food, if the water content of the dried food is known, or it can be borrowed from another FCT. Factors for water loss and nutrient retention will need to be applied." However, "no official data on nutrient retention factors for drying/sun-drying exist". — [FAO/INFOODS Food Matching v1.2](https://www.fao.org/fileadmin/templates/food_composition/documents/upload/INFOODSGuidelinesforFoodMatching_version_1_2.pdf)

**FAO/INFOODS Guidelines for Converting Units, Denominators and Expressions, version 1.0 (FAO, 2012; Charrondière, Rittenschober, Nowak, Wijesinha-Bettoni, Stadlmayr, Haytowitz, Persijn) (opened)**
- Table 3.5-2 converts per 100 g dry matter (DM) to per 100 g edible portion (EP): "NV (g/100 g EP) = NV (g/100 g DM) x (100 – water content in g/100 g EP) ÷ 100". Worked example: 10 g protein/100 g DM at 80 g water gives 2 g/100 g EP. — [FAO/INFOODS Converting Units v1.0](https://www.fao.org/fileadmin/templates/food_composition/documents/1nutrition/Conversion_Guidelines-V1.0.pdf)
- If only dry-matter data exist, the water content may be estimated "by averaging different water contents for the same food from other sources", but "This approximation will lower the quality of the data when expressed per 100 g EP." — [FAO/INFOODS Converting Units v1.0](https://www.fao.org/fileadmin/templates/food_composition/documents/1nutrition/Conversion_Guidelines-V1.0.pdf)
- The preferred expression is per 100 g edible portion on a fresh-weight basis. Water (or dry matter) per 100 g EP must be reported whenever data are expressed per dry matter. — [FAO/INFOODS Converting Units v1.0](https://www.fao.org/fileadmin/templates/food_composition/documents/1nutrition/Conversion_Guidelines-V1.0.pdf)

**EuroFIR, *Procedures for imputing component values in FCDBs* (Deliverable D2.2.13, version of 5 June 2007; public version 2019; Ovaskainen, Reinivuo, Westenbrink, Ireland, Møller, Unwin, Pakkala, Korhonen) (opened)**
- "In principle, the compiled databank should be as complete as possible so that nutrient content of a diet is not underestimated." "Imputation is a process for producing 'best estimate' values where no analytical value is available." (p. 4) — [EuroFIR D2.2.13](https://www.eurofir.org/wp-admin/wp-content/uploads/2019/03/D2.2.13-Procedures-for-imputing-component-values-in-FCDBs_PUBLIC.pdf)
- Recommendations (section 6, p. 16):
  - "Zero values are used in a FCDB only when absence of the nutrient is confirmed."
  - (2) "Imputation of a component value is primarily based on the component value of a similar food in another form or a food with same origin."
  - (4) Losses in preparation and the need for retention factors have to be assessed with each imputed value.
  - (5) "Each imputed value must be categorized according to EuroFIR guidelines."
  - (6) Each imputed value "should have documentation of the background such as item-link, recipe, description, formula, or decision rule."
  - (8) "Decisions for use of logical or assumed zeros and trace values should be made before starting imputation in order to decrease the workload."
  - (13) Check a random selection of imputed values "with double decisions"; when analyses become possible, compare analysed with imputed values.
  - (14) Look for unintended changes between database versions "by food group statistics".

  — [EuroFIR D2.2.13](https://www.eurofir.org/wp-admin/wp-content/uploads/2019/03/D2.2.13-Procedures-for-imputing-component-values-in-FCDBs_PUBLIC.pdf)
- Order used in EPIC: "firstly by searching best available alternatives from the same food in each national FCDB and secondly by deriving nutrient profiles from foods with similar nutrient composition"; "Foods with high consumption were prioritised" (p. 7). — [EuroFIR D2.2.13](https://www.eurofir.org/wp-admin/wp-content/uploads/2019/03/D2.2.13-Procedures-for-imputing-component-values-in-FCDBs_PUBLIC.pdf)
- Methods with worked examples (pp. 8–10):
  - copy from a similar food (rowanberry from lingonberry);
  - the mean or median of a food group, optionally weighted by consumption (mandarin from the other citrus fruits);
  - scaling by a related component (β-carotene of 1.5%-fat milk = 1.5/3.5 × that of 3.5%-fat milk);
  - regression on a related component (fatty acids on fat);
  - dry to fresh weight through water (200 mg Na/100 g dry weight at 80% water gives 40 mg/100 g fresh weight).

  The donor–target link "should be documented in the FCDB". — [EuroFIR D2.2.13](https://www.eurofir.org/wp-admin/wp-content/uploads/2019/03/D2.2.13-Procedures-for-imputing-component-values-in-FCDBs_PUBLIC.pdf)
- For qualitative results, intake datasets need numbers: "the compiler should transform these qualitative results to quantitative values, i.e. choose either 0, half of the detection limit or some other value". The available recommendation (Greenfield & Southgate 2003) "is in favour of using half of the detection limit" (p. 8). — [EuroFIR D2.2.13](https://www.eurofir.org/wp-admin/wp-content/uploads/2019/03/D2.2.13-Procedures-for-imputing-component-values-in-FCDBs_PUBLIC.pdf)
- A logical zero rests on the food's own components or origin (protein in white sugar, fibre in oils, B12 in plant foods). An assumed zero rests on "a more general view of food characteristics" (p. 12). — [EuroFIR D2.2.13](https://www.eurofir.org/wp-admin/wp-content/uploads/2019/03/D2.2.13-Procedures-for-imputing-component-values-in-FCDBs_PUBLIC.pdf)
- Questions to ask before using a foreign value: "Is the food for which we have a foreign analytical value comparable to the domestic food item or food samples? Is the method used in the published analyses the one that is preferred? Is the nutrient defined similarly and is the mode of expression (unit of measurement) the same...?" (p. 13) — [EuroFIR D2.2.13](https://www.eurofir.org/wp-admin/wp-content/uploads/2019/03/D2.2.13-Procedures-for-imputing-component-values-in-FCDBs_PUBLIC.pdf)

**Schakel, Buzzard & Gebhardt (1997), "Procedures for estimating nutrient values for food composition databases", J Food Compos Anal 10:102–114; the method paper USDA SR and the University of Minnesota NCC cite (opened)**
- Uses of nutrient databases "require that the nutrient profile for each food in the database be complete (i.e., have no missing values) so that the nutrient content in a diet, a recipe, or on a food label is not underestimated" (p. 102). The paper lists seven methods: a similar food; another form of the same food; other components of the same food; recipes or formulations; the nutrient label; a product standard; an assumed zero. — [Schakel et al. 1997](https://ars.usda.gov/ARSUserFiles/80400525/Articles/jfca10_102-114.pdf)
- Similar food: "Nutrient values from another food within the same genus or within the same family of foods may be used." USDA examples include black walnut vitamin B-6 and folate "calculated from English walnuts (Juglans regia) on a solids basis". The plant part must match, and colour must match for carotenoids and vitamin A (broccoli is not a donor for cauliflower). Growing conditions, location, maturity, processing, fortification and cut also cause variation (p. 103). — [Schakel et al. 1997](https://ars.usda.gov/ARSUserFiles/80400525/Articles/jfca10_102-114.pdf)
- Another form of the same food: raw to cooked through yield and retention factors, or through percentage solids. The kidney-bean example rescales folate from 88.25 g solids (raw) to 33.06 g solids (cooked), then applies 45% retention (p. 104). — [Schakel et al. 1997](https://ars.usda.gov/ARSUserFiles/80400525/Articles/jfca10_102-114.pdf)
- "Assumed zero values that are based on knowledge that a food would not contain the nutrient are not considered to be 'estimated' values" (cholesterol and B12 in plant foods, fibre in animal foods). Some assumed zeros, such as vitamin C in cheese, are approximations (p. 111). — [Schakel et al. 1997](https://ars.usda.gov/ARSUserFiles/80400525/Articles/jfca10_102-114.pdf)
- "All estimated nutrient values should be referenced as such in the database", and "Detailed documentation of all assumptions and calculations used in the derivation of the values should be maintained by the database compiler" (pp. 112–113). For quality control, edit limits at the 1st and 99th percentile of each food group flag outliers (p. 111). — [Schakel et al. 1997](https://ars.usda.gov/ARSUserFiles/80400525/Articles/jfca10_102-114.pdf)

### Inferences
- The app's current rule ("Blank (not reported) and trace values are stored as 0", in `data/food/schema.md`) contradicts Greenfield & Southgate ("must never be assigned a zero value") and EuroFIR ("only when absence of the nutrient is confirmed"). It also discards FCTB's own distinction between blank and "Tr" (see Q2).
- The 0.16.0 dried-fish correction is the method these sources describe. The formula value × (100 − water of target) / (100 − water of donor) is Table 3.5-2 of the Converting Units guideline applied twice (donor to dry matter, dry matter to target). It is algebraically the same as USDA's derivation code BFSN, Nt = Ns × Ss / St (Q2), and as Schakel's "solids basis". Taking the same species in another form is EuroFIR recommendation 2's first choice. Following INFOODS, each such value should still carry, at value level, the donor code, the formula and a note that no drying retention factors exist.
- A borrowing order can be built from these sources. It is a synthesis; no single document lists it in this form:
  1. the same food (same species, same edible portion) in another form, converted by water or solids, with retention factors where cooking or drying affects the nutrient;
  2. the same food from another source, either an analytical paper or another table, with a water adjustment if water differs by more than 10%;
  3. a similar food (same genus or family, same plant part or colour, for fish the same edible portion such as whole with bones), or the mean of at least three similar foods with known rich sources excluded;
  4. a logical zero only where absence is known;
  5. otherwise leave the value missing and flag it.

  The guidance ranks by match quality rather than by source type, so an A match from another table beats a C match from the home table.
- For the ten small-fish rows with no minerals or vitamin A, INFOODS' warnings apply directly. Micronutrients can vary up to 1000-fold between species, and whole versus fillet changes calcium and vitamin A. Borrowing either from another species or from a fish-group mean would therefore be at best a B/C match for these nutrients. Mola, a known rich vitamin A source (Q3, **unverified** figure), should not be filled from a group mean, and should be left out of any group mean used for other fish ("exclude extreme values").
- The ">10 %" water threshold in Food Matching is ambiguous: it could mean percentage points or a relative difference. The dried-versus-fresh fish rows (about 10% versus 75% water) exceed it either way.
- USDA's derivation codes allow the adjustment basis to be solids, non-fat solids, fat, protein, ash, yield, or none (Q2). Solids suits minerals. For a fat-soluble component such as vitamin A, INFOODS' fat rule (fat differing by more than 10%) also applies.

### Gaps
- I did not read Greenfield & Southgate chapter 1 (cited by ch. 9 for imputation) or all of chapter 10; a keyword search of the chapter 10 page found no passage on missing or borrowed values.
- Not opened: Charrondière et al. (2011) FAO/INFOODS Food Composition Study Guide, module 8, which the Food Matching guideline cites for estimating missing values; Rand et al. (1991), *Compiling Data for Food Composition Data Bases* (UNU).
- The INFOODS "Guidelines on the Selection of Appropriate Food Composition Data" were "in preparation" in 2012. I did not find whether they were published.
- No source gives a strict order between "same species in a peer-reviewed paper" and "same species in another country's table"; they rank by match quality instead.

## 2. How established databases flag the origin of each value

### Takeaway
Every established system keeps "no value", "trace", "zero" and "borrowed or calculated" apart, and attaches the method and the source to each value:
- USDA SR: a source code, a derivation code, the donor's NDB number, and the number of data points (0 means calculated or imputed).
- EuroFIR: value type, method type and acquisition type.
- UK CoFID: "Tr" and "N".
- FCTB 2013 itself: "Tr", "[ ]", blank and "*".

### Cited Findings

**USDA National Nutrient Database for Standard Reference, Release 28 (Legacy): documentation and code files (opened)**
- "Every food item does not contain all of the nutrients/components released in SR. If a value is not present for any particular nutrient, that does not indicate that the value should be zero or any other value—only that no value is available in SR." — [USDA SR28 documentation](https://www.ars.usda.gov/ARSUserFiles/80400525/Data/SR/SR28/sr28_doc.pdf)
- Each nutrient value carries:
  - `Src_Cd`, the type of data, never blank;
  - `Deriv_Cd`, "specific information on how the value is determined", populated from SR14 (2001);
  - `Ref_NDB_No`, the "NDB number of the item used to calculate a missing value";
  - `Num_Data_Pts`: "If the number of data points is 0, the value was calculated or imputed";
  - standard error, minimum, maximum, a statistical comment, and a planned confidence code (pp. 32–33).

  — [USDA SR28 documentation](https://www.ars.usda.gov/ARSUserFiles/80400525/Data/SR/SR28/sr28_doc.pdf)
- Source codes (`SRC_CD.txt`, verbatim): 1 "Analytical or derived from analytical"; 4 "Calculated or imputed"; 5 "Value manufacturer based label claim for added nutrients"; 6 "Aggregated data involving combinations of source codes 1 &12"; 7 "Assumed zero"; 8 "Calculated from nutrient label by NDL"; 9 "Calculated by manufacturer, not adjusted or rounded for NLEA"; 11 "Aggregated data involving comb. of codes other then 1,12 or6"; 12 "Manufacturer's analytical; partial documentation"; 13 "Analytical data from the literature, partial documentation". — [USDA SR28 ASCII release](https://www.ars.usda.gov/ARSUserFiles/80400525/Data/SR/SR28/dnload/sr28asc.zip)
- Derivation codes (`DERIV_CD.txt`, 55 codes; verbatim selection):
  - A "Analytical data"
  - AI "Analytical data; from the literature or government; incomplete documentation"
  - AS "Analytical data; derived by summation of components with source code 1 or 7"
  - BFSN "Based on another form of the food or similar food; Concentration adjustment; Solids; Retention factors not used", with variants for Fat (BFFN), Non-fat solids (BFNN), Protein (BFPN), Ash (BFAN), Carbohydrate (BFCN), Yield (BFYN) and "No adjustment" (BFZN), each also in a "Retention factors used" form (…Y)
  - CASN "Calculated from different food; From average values for food category; Solids; Retention factors not used", and CAZN (no adjustment)
  - NC "Nutrient that is based on other nutrient/s; calculated rather than analyzed"
  - RC "Recipe; Cookbook"
  - T "Taken from another source--other tables of food composition"
  - O "Other procedure used from imputing"
  - Z "Assumed zero (Insignificant amount or not naturally occurring in a food, such as fiber in meat)"

  — [USDA SR28 ASCII release](https://www.ars.usda.gov/ARSUserFiles/80400525/Data/SR/SR28/dnload/sr28asc.zip)
- How the codes are built, from the worked example: BFSN = "B = based on another form of the food or a similar food; F = concentration adjustment used; S = solids ...; N = retention factors not used". α-tocopherol in emu fan fillet comes from emu ground (`Ref_NDB_No` 05621) by "Nt = (Ns*Ss)/St", that is (0.24 × 27.13)/25.38 = 0.26 mg/100 g, where S is total solids (pp. 35–36). — [USDA SR28 documentation](https://www.ars.usda.gov/ARSUserFiles/80400525/Data/SR/SR28/sr28_doc.pdf)
- "To improve the usability of the database and to provide values for the FNDDS, NDL staff imputed nutrient values for a number of proximate components, total dietary fiber, total sugar, and vitamin and mineral values" (pp. 34–35). — [USDA SR28 documentation](https://www.ars.usda.gov/ARSUserFiles/80400525/Data/SR/SR28/sr28_doc.pdf)
- Verbal results ("less than, trace or not-detected") are given numbers by interpolation before statistics are computed, and the value carries a statistical comment saying so (p. 33). — [USDA SR28 documentation](https://www.ars.usda.gov/ARSUserFiles/80400525/Data/SR/SR28/sr28_doc.pdf)

**EuroFIR Thesauri 2008 (EuroFIR Technical Report D1.8.22; eds. Møller, Unwin, Ireland, Roe, Becker, Colombani), version 1.0 code lists (opened)**
- Value Type (pp. 41–45):
  - **N "unknown"**: "Use this value type together with a blank Selected Value and with Method Type X, if compilation work has shown the value to be unknown, i.e. there is no literature available and no estimation or calculation possible"; it "signals missing data for future analyses and enables tables to be printed correctly".
  - **TR "trace"**: "Use Trace only when there is evidence that some amount of the component is present but no precise figure can be given and no information on e.g. LOQ/LOD."
  - **LZ "logical zero"**: "assigned as '0' as the component is not assumed to occur in the food, e.g. alcohol in meat", used with Method Type U.
  - **BL "below detection limit"**: a selected value of 0.5 × LOD is suggested; "It is important when data are use for exposure assessment."
  - **LT "less than"**: an upper limit.
  - **MT "more than"**: "MT is also useful in case of calculated or imputed values, e.g. in recipe calculation. The figure given in Selected Value should be interpreted as an lower limit."
  - **BE "best estimate"**: a value from a single calculation is normally BE.
  - **UD "undecidable"**: values exist but differ too much to choose.
  - Also MN mean, MD median, AV average, W weighted, MI/MX minimum/maximum, AR as reported, X not known.

  — [EuroFIR Thesauri 2008](https://www.fao.org/uploads/media/EuroFIR_Thesauri_2008_02.pdf)
- Method Type (pp. 46–48):
  - A analytical; AG analytical, generic; CG calculated, generic; D aggregation of analytical results; G aggregated from contributing foods;
  - **I "Imputed/estimated from related food"**: "a value imputed, estimated or copied from the value for a related food, including similar foods reported in other FCT sources", with the related food named in the remarks;
  - IG imputed, generic; K calculated from related food;
  - O "Imputed/estimated from other food and other related component": "Use with extreme care";
  - P calculated on component profile; R calculated as recipe (including raw-to-cooked); S summation; T calculation with conversion factors;
  - U "Estimated according to logical deduction" (with LZ); L regulatory; X not known.

  — [EuroFIR Thesauri 2008](https://www.fao.org/uploads/media/EuroFIR_Thesauri_2008_02.pdf)
- Acquisition Type, "the origin of a value, i.e. from where the compiler obtained the data" (pp. 11–12):
  - A authoritative document; C scientific communication not known to be peer reviewed; D independent laboratory;
  - **F "Food composition table"**: compiled tables, databases or datasets;
  - I industry laboratory; L food label; O in-house laboratory; **P peer-reviewed paper**;
  - **S "Value created within host-system"**: "values created by a compiler within his or her FCDBMS using calculation or estimation". Simple unit conversion does not count.
  - X not known; E other.

  — [EuroFIR Thesauri 2008](https://www.fao.org/uploads/media/EuroFIR_Thesauri_2008_02.pdf)
- The thesauri have since been revised: Value Type 1.4 (2022), Method Type 1.2 (2017), Acquisition Type 1.2 (2017), Method Indicator 1.6 (2022). These version numbers come from a search snippet (**unverified**), and I did not compare the code lists. — [EuroFIR Thesauri page](https://www.eurofir.org/our-resources/eurofir-thesauri/)

**UK, McCance and Widdowson's Composition of Foods Integrated Dataset (CoFID) 2021 user guide (opened)**
- "A trace value for a nutrient is represented by Tr. Where a nutrient is present in significant quantities, but there is no reliable information on the amount, the value is represented by N." (p. 7) — [CoFID 2021 user guide](https://assets.publishing.service.gov.uk/government/uploads/system/uploads/attachment_data/file/971021/McCance_and_Widdowsons_Composition_of_Foods_integrated_dataset_2021.pdf)
- "Values for individual nutrients within each code may be taken from different sources, calculated or estimated from other codes." Where no analytical report exists, "the food description should indicate how the data have been estimated (for example, from manufacturer's data, calculated from related codes or calculated as a recipe)" (p. 8). — [CoFID 2021 user guide](https://assets.publishing.service.gov.uk/government/uploads/system/uploads/attachment_data/file/971021/McCance_and_Widdowsons_Composition_of_Foods_integrated_dataset_2021.pdf)

**Food Composition Table for Bangladesh 2013 (Shaheen et al., INFS, University of Dhaka) (opened)**
- Symbol key: "Tr Trace"; "[ ] for alternative analytical method or low quality"; "blank Missing values"; "* Recipe calculation" (PDF p. 24). — [FCTB 2013](https://www.fao.org/fileadmin/templates/food_composition/documents/FCT_10_2_14_final_version.pdf)
- "For each food, the sources of the data are indicated by bibliographic codes (BiblioID)", and "For each value, the number of data points is indicated (n)" (PDF p. 23). — [FCTB 2013](https://www.fao.org/fileadmin/templates/food_composition/documents/FCT_10_2_14_final_version.pdf)
- The table was compiled in the FAO/INFOODS Compilation Tool 1.2.1. "Food composition data from other sources (e.g. Indian FCT, Vietnam FCT, USDA, scientific literature) were used to supplement missing values"; "values were estimated, borrowed and calculated"; the FAO/INFOODS Converting Units guideline was used for recalculations (PDF pp. 10–11). — [FCTB 2013](https://www.fao.org/fileadmin/templates/food_composition/documents/FCT_10_2_14_final_version.pdf)
- "[ ]" also marks crude fibre where dietary fibre was unavailable, and β-carotene where only β-carotene (not β-carotene equivalents) was available. Values in "[ ]" "would need to be reconfirmed by re-analysis of the foods" (methods and recommendations sections). — [FCTB 2013](https://www.fao.org/fileadmin/templates/food_composition/documents/FCT_10_2_14_final_version.pdf)

**University of Minnesota Nutrition Coordinating Center (NCC) database, used by NDSR dietary software (opened)**
- NCC imputes missing values by standard procedures to "minimize the number of missing values": a similar food; another form with retention factors; other components; recipes or formulations. "Missing values are allowed in the database for foods that are consumed in very small quantities" (for example spices), or where it is unknown whether the nutrient is present. Total vitamin A has "a high percentage of imputed values", and "missing and estimated values will be replaced by analytic values as they become available". — [NCC imputation procedures](https://www.ncc.umn.edu/products/imputation-procedures)

**FAO/INFOODS food-match quality codes** (see Q1): A/A2, B/B2, C/C2, and D for a default table, with a different code when a value is borrowed from another table. — [FAO/INFOODS Food Matching v1.2](https://www.fao.org/fileadmin/templates/food_composition/documents/upload/INFOODSGuidelinesforFoodMatching_version_1_2.pdf)

**This repository (computed 2026-11-23)**
- The compiled source file (700 rows) still separates the states. Calcium is blank in 45 rows and 0 in 14. "Vit A (ug RAE)" is blank in 145 rows and 0 in 99. 58 nutrient cells hold the string "Tr" (vitamin C 25, β-carotene equivalents 8, iron 3, magnesium 3, phosphorus 3, vitamin A 1, and others). The file also has `Source`, `Source Ref` and `Gap Filled` columns. — [raw/Bangladeshi_Indian_Foods_Nutrition_700_antioxidants.csv](file:///d:/physician/data/food/raw/Bangladeshi_Indian_Foods_Nutrition_700_antioxidants.csv)
- The generated table stores blanks and trace as 0 ("Blank (not reported) and trace values are stored as 0: a food earns no credit for an unmeasured nutrient"), and keeps one `source` text field per row rather than per value. — [data/food/schema.md](file:///d:/physician/data/food/schema.md)

### Inferences
- The common pattern has three parts:
  - a per-value status: reported, trace, logical zero, or not reported;
  - a per-value method: analytical as published, borrowed, calculated from another form, similar food, recipe, or assumed zero;
  - a per-value origin: source table and food code, the donor food, and the formula.

  USDA puts the status partly in the source code (7 = assumed zero) and the method in the derivation code. EuroFIR splits them into value type, method type and acquisition type.
- The app can recover FCTB's three states without new data, because the raw file keeps blanks and "Tr" apart from zeros. The loss happens in `scripts/convert_datasets.py`, which is where the fix belongs under the repo's data rules.
- A minimal schema that maps onto both systems: for each nutrient, keep the value (NULL when not reported) and a status code. The status codes could be EuroFIR value types (MN/BE for reported values, TR for trace, LZ for logical zero, N for not reported, MT for lower-bound recipe totals). Add a method code (EuroFIR method type, or USDA-style T/BFSN/CASN/Z), a donor reference (table + code, like `Ref_NDB_No`), and a match-quality code (INFOODS A–D). A long-format provenance table (food_id, nutrient, value, status, method, source, donor, formula, quality) would hold this without widening `bd_food.csv`.

### Gaps
- I used the SR28 (Legacy) code tables. The current FoodData Central derivation and source code tables were not compared.
- FCTB's electronic (Excel) version, available on request from the authors, was not seen; only the PDF symbol key was checked.
- I did not check whether the raw file's `Gap Filled` column records fills per row or per nutrient.

## 3. Size and direction of the error when missing values are treated as zero; South Asian evidence

### Takeaway
The error always runs in one direction. Intake of a nutrient counted towards a target comes out too low, and exposure to a nutrient with an upper limit also comes out too low, so the food looks safer. Published sizes come from UK and European tables:
- small for mean intakes of B vitamins and major minerals;
- 1.5–14.3% for B vitamins (a 1988 review);
- 13.8% for vitamin E and 14.7% for vitamin D (UK children);
- up to 25% for fibre (EPIC).

The error is proportionately larger at the low end of the intake distribution and misranks individuals. I found no study measuring it for FCTB, IFCT or any other South Asian table. South Asian sources document where the gaps are, not how large the resulting error is.

### Cited Findings
- Stockley (1988), cited by Greenfield & Southgate, "reviewed studies of errors associated with missing values in databases, citing underestimates of B vitamin intake ranging from 1.5 percent to 14.3 percent. Further, only 69 percent of total polyunsaturated acids analysed in duplicate diets were obtained, improving to 89 percent when missing values in the tables used were filled in." — [Greenfield & Southgate 2003, ch. 11](https://www.fao.org/4/y4705e/y4705E16.htm)
- Cowin & Emmett (1999), *Eur J Clin Nutr* 53:891–894 (abstract read via Europe PMC):
  - Design: 1,026 children aged 18 months, 3-day diaries, UK McCance and Widdowson tables and supplements.
  - "Of the 1027 foods used in the analysis, 540 had missing data for one or more nutrient content. For several of the nutrients examined adding guesstimated values altered the calculated nutrient intake of more than 90% of the subjects. However, for nutrients such as the B vitamins and the major minerals the mean percentage underestimate was very small. We calculated the underestimation of nutrient intake to be largest for vitamins E and D (13.8% and 14.7%, respectively). The effect of missing data on calculated nutrient intakes was proportionately greater at the bottom end of the nutrient intake distribution."
  - Conclusion: missing data "can result in some individuals being misranked within a nutrient intake distribution".

  — [Cowin & Emmett 1999](https://doi.org/10.1038/sj.ejcn.1600873)
- Greenfield & Southgate report the Cowin & Emmett range as "0.04 percent to 14.7 percent". In EPIC, "differences of up to 25 percent were found for dietary fibre intakes when missing values were treated as zero (Charrondiere, Vignat and Riboli, 2002). This kind of discrepancy will cause misranking of subjects within a nutrient intake distribution." — [Greenfield & Southgate 2003, ch. 11](https://www.fao.org/4/y4705e/y4705E16.htm)
- In the national datasets of EPIC, "the number of missing values varied from 17% to 57%". After imputation, completeness rose to between 81% and 100%, and "a minimal proportion of missing values remained (under 1%)". — [EuroFIR D2.2.13](https://www.eurofir.org/wp-admin/wp-content/uploads/2019/03/D2.2.13-Procedures-for-imputing-component-values-in-FCDBs_PUBLIC.pdf)
- Slimani et al. (2007), the EPIC Nutrient Database: values for unavailable foods were "approximated by recipe calculation, weighted averaging or adjustment for weight changes and vitamin/mineral losses, using common algorithms", and "the overall completeness of NDSs was improved (>or=99%), particularly for beta-carotene and vitamin E". — [Slimani et al. 2007](https://doi.org/10.1038/sj.ejcn.1602679)
- Error of the fills themselves:
  - USDA compared calculated with analysed mixed dishes. Differences were "generally less than 10%" for proximates and minerals, and vitamins showed "differences of less than 20% in most cases".
  - Estimated dietary fibre came out about 10% low where lower-fibre ingredients stood in for missing ones.

  — [Schakel et al. 1997](https://ars.usda.gov/ARSUserFiles/80400525/Articles/jfca10_102-114.pdf)
- Ispirova, Eftimov & Koroušić Seljak (2020), *Food Chem Toxicol* 141:111368: the usual fixes, "calculating means/medians from excising data in the same database or borrowing data from other FCDBs", "introduce significant error". On EuroFIR national data, NMF, MICE, MissForest and KNN "yield better results than the traditional approaches". — [Ispirova et al. 2020](https://doi.org/10.1016/j.fct.2020.111368)
- Gjorshoska, Eftimov & Trajanov (2022), *J Food Compos Anal* 112: on USDA FoodData Central, denoising autoencoders beat mean and median fill. The paper states that mean, median or borrowing "produces notable errors" (abstract via Europe PMC). — [Gjorshoska et al. 2022 (Europe PMC search)](https://europepmc.org/search?query=%22Missing%20value%20imputation%20in%20food%20composition%20data%20with%20denoising%20autoencoders%22)

**South Asian sources**
- FCTB 2013, Limitations: "There is a serious lack of data on total dietary fibre, niacin equivalent, phosphorous and folate. Therefore, most of these data were imputed from other sources (e.g. Indian FCT (IND), Thai FCT (TH), Vietnam FCT (VIN), Pakistan (PAK), USDA (US25), UK (UK6), Danish (DK7), FAO/INFOODS analytical Food Composition Database (ADB), FAO/INFOODS and Food Composition Database for Biodiversity (BID)." Of 2,575 archival entries (about 626 foods), only 381 foods reached the user table, partly "owing to lack of reference values at the regional level to fill up the missing nutrients". Recommendation: "As the reference values become available at the regional level, especially in the case of fish, those foods should be incorporated into the user database" (PDF p. 24). — [FCTB 2013](https://www.fao.org/fileadmin/templates/food_composition/documents/FCT_10_2_14_final_version.pdf)
- Cost of the Diet, Bangladesh foods: "The Bangladesh food tables do not include values for vitamin B 12 so average values from the other food tables for the same or similar foods were applied." — [Deptford et al. 2017, BMC Nutr 3:26](https://doi.org/10.1186/s40795-017-0136-4)
- A text search of the FCTB 2013 PDF found "vitamin B12" only once, in running text, and no B12 column. This is consistent with the Cost of the Diet statement. — [FCTB 2013](https://www.fao.org/fileadmin/templates/food_composition/documents/FCT_10_2_14_final_version.pdf)
- Indian Nutrient Databank (Vijayakumar, Dubasi, Awasthi & Jaacks 2024, *Curr Dev Nutr* 8(7):103790):
  - Order: IFCT 2017 first, IFCT 2004 for 369 more items. Carbohydrates, fibre and biotin, "often missing" especially for protein foods, were "taken from the United Kingdom FCTs". Recipe ingredients not in either IFCT were matched to UK CoFID (144), then USDA FoodData Central (54). Sources are labelled primary or secondary.
  - What the article page does not report: the share of values filled, any moisture adjustment, or how unfilled values were treated. A 2025 correction exists that I did not read.

  — [Vijayakumar et al. 2024](https://pmc.ncbi.nlm.nih.gov/articles/PMC11277795/)
- Roos, Islam & Thilsted (2003) on small indigenous fish in Bangladesh (**unverified**, from an AGRIS search snippet; full text not opened): vitamin A ranges from under 100 to over 2,500 µg RE/100 g, the top value being mola. In the peak season, small fish supplied a median 23% of households' recommended vitamin A intake. — [AGRIS record](https://agris.fao.org/search/en/records/65dfdc810f3e94b9e5dcf5a0)

**This repository (computed 2026-11-23 from `data/food/bd_food.csv`, 672 rows)**
- Ten fish rows read 0 for calcium, iron, vitamin A, sodium and potassium alike, and all ten are tagged `bangladeshi`, so the app recommends them: F419 pool barb (eyes included), F433 chanda (Indian glassy fish), F454 Gangetic ailia, F457 giant sea perch (whole, dried), F466 Indian river shad, F493 and F494 finescale razorbelly minnow (dried and raw), F496 mola carplet (whole, eyes included), F517 mud perch, F563 stinging catfish. The rows with zero sodium and with zero potassium among the 170 fish are exactly these ten. — [bd_food.csv](file:///d:/physician/data/food/bd_food.csv)
- Zero counts across the table:
  - vitamin A: 247 of 672 rows (210 of 400 `bangladeshi` rows; 54 of 170 fish);
  - calcium: 58 (44; 10);
  - folate: 256 (111; 152).

  The 256 folate zeros match the 416 rows with folate cited in the README. — [bd_food.csv](file:///d:/physician/data/food/bd_food.csv)
- The limit-side effect has already happened once. Before 0.16.0, dried silver pomfret "had no minerals at all, so the salt ration counted no sodium in Dried Pomfret Bhuna". — [data/food/schema.md](file:///d:/physician/data/food/schema.md)

### Inferences
- For nutrients the planner tries to reach (calcium, vitamin A, iron, zinc, folate), every unreported value pulls the planned week's total down. The audit medians given in the brief (about 70% of target for calcium and 45% for vitamin A) are therefore lower bounds, not estimates. These data cannot say how much of the shortfall is coverage and how much is real; a sensitivity run with filled values would.
- The bias is not only in the totals but in the choices. A planner or ranker that gives "no credit for an unmeasured nutrient" sees the ten small fish as having no calcium or vitamin A, so it is pushed away from foods the Bangladesh literature treats as key sources of those nutrients (mola in particular, **unverified** magnitude). This is the "misranking" Cowin & Emmett and Greenfield & Southgate describe, carried over to food selection.
- The European sizes (up to about 15% for single vitamins, 25% for fibre) should not be transferred to this table. There, gaps were scattered across many foods. Here, whole mineral and vitamin A profiles are missing for specific small fish that are themselves high-concentration sources, which is exactly the case the INFOODS key-food rule says matters most. The size has to be measured on this table, for example by comparing the audit with NULL-as-0 against a run with documented fills.
- Safety: the same ten rows read 0 mg potassium and 0 mg sodium. Any rule that compares stored potassium or sodium against a threshold (the CKD high-potassium rule, the salt ration, the `high_sodium` tag) will treat them as free of both. For limit nutrients, zero is the anti-conservative choice. I did not check the gate code, so whether these rows can reach a hyperkalaemic patient's plan is untested. It would make a good test case.

### Gaps
- No quantitative study of missing-as-zero error for FCTB, IFCT or any other South Asian table was found.
- Roos, Islam & Thilsted (2003) was not opened; its numbers come from a search snippet.
- Stockley (1988) and Charrondière, Vignat & Riboli (2002) were not opened; they are cited through Greenfield & Southgate.
- The EFSA report "Updated food composition database for nutrient intake" (Roe et al. 2013, EN-355) is said to conclude that borrowed values "should not have a significant impact on nutrient intake assessments". That wording comes from a search snippet only (**unverified**; the conditions attached are unknown). — [EFSA EN-355](https://efsa.europa.eu/en/supporting/pub/en-355)

## 4. How published diet-planning and recommender systems handle missing nutrient values, and how they report adequacy when coverage is incomplete

### Takeaway
The food-composition side treats missing values in three ways:
- Diet-optimization software in nutrition (Cost of the Diet) and the databases behind dietary software (USDA FNDDS, NCC) require or build complete profiles.
- When a national table lacks a whole nutrient, they borrow it from other tables.
- Nutrients that no table covers are dropped from the calculation and the omission is stated, rather than counted as zero.

I found no peer-reviewed food recommender or meal-planning paper that reports nutrient adequacy as a lower bound or gives the share of foods with values. A Bangladesh linear-programming diet study using FCTB does not say how it handled blanks. The reporting conventions that do exist come from the food-composition literature:
- Greenfield & Southgate's "not less than" sign;
- EuroFIR's value type MT ("lower limit") for calculated values;
- the dietetics-journal citation standard, which asks authors to evaluate "the effect of any missing values on dietary totals".

### Cited Findings
- Cost of the Diet (Save the Children; linear programming over local foods):
  - Its food table merges FAO's WorldFood system, USDA, the West African table, a University of Dhaka table for Bangladesh, and a table of averages. "The Bangladesh food tables do not include values for vitamin B 12 so average values from the other food tables for the same or similar foods were applied."
  - Users may add foods only if "values for the concentration of energy and all nutrients per 100 g of the food are entered".
  - "The software does not include in its calculations the needs of individuals for iodine and vitamin D because no values for their concentrations in food are published in food tables."
  - It explains unmet specifications by food availability, food habits, or an upper limit being reached, and flags limits reached in its reports.

  — [Deptford et al. 2017, BMC Nutr 3:26 (full text via Europe PMC PMC7050783)](https://europepmc.org/article/PMC/PMC7050783)
- "Nutrient density of Bangladeshi foods and its application in planning diet for pregnant women" (*PLoS ONE* 2024) scored foods and built linear-programming diets for seven micronutrients, vitamin B12 among them. Its stated source is: "The food composition data for each food was taken from the Food Composition Table of Bangladesh (FCTB)". A keyword search of the full text (missing, not available, unavailable, excluded, borrow, imput) found no statement on how missing values were handled; the only stated limitation concerns foods absent from FCTB. — [PLoS ONE 2024, doi:10.1371/journal.pone.0296831](https://doi.org/10.1371/journal.pone.0296831)
- USDA built complete values for its survey database: NDL imputed nutrients "to provide values for the FNDDS". — [USDA SR28 documentation](https://www.ars.usda.gov/ARSUserFiles/80400525/Data/SR/SR28/sr28_doc.pdf)
- The NCC database (NDSR software) imputes to minimize missing values but allows them for foods eaten in very small amounts. — [NCC imputation procedures](https://www.ncc.umn.edu/products/imputation-procedures)
- Reporting standard quoted by Greenfield & Southgate (US National Nutrient Databank Conference Citation Task Force, adopted by the *Journal of the American Dietetic Association* and *Nutrition and Dietetics*): papers should give the database release, substantial modifications, "and an explanation of how missing nutrient data for foods were handled (i.e., indicate whether values were extrapolated and evaluate the effect of any missing values on dietary totals for the nutrients of interest)". Without this, "a study as published can never be independently replicated". — [Greenfield & Southgate 2003, ch. 11](https://www.fao.org/4/y4705e/y4705E16.htm)
- Software must flag calculated intakes and recipes that include missing values. If zeros are used, the sum is marked "not less than". — [Greenfield & Southgate 2003, ch. 9](https://www.fao.org/4/y4705e/y4705E14.htm); [ch. 11](https://www.fao.org/4/y4705e/y4705E16.htm)
- EuroFIR value type MT ("more than") is "useful in case of calculated or imputed values, e.g. in recipe calculation. The figure given in Selected Value should be interpreted as an lower limit." — [EuroFIR Thesauri 2008](https://www.fao.org/uploads/media/EuroFIR_Thesauri_2008_02.pdf)
- INFOODS: "the overall quality of food matching should be discussed in the presentation of the final estimations of nutrient intakes or dietary assessment". — [FAO/INFOODS Food Matching v1.2](https://www.fao.org/fileadmin/templates/food_composition/documents/upload/INFOODSGuidelinesforFoodMatching_version_1_2.pdf)
- Completeness is reported as a percentage per nutrient (EPIC: at least 99% after imputation). EuroFIR calls "the number of missing values ... the starting point for quality evaluation of the user FCDB (Buzzard et al., 1991)". — [Slimani et al. 2007](https://doi.org/10.1038/sj.ejcn.1602679); [EuroFIR D2.2.13](https://www.eurofir.org/wp-admin/wp-content/uploads/2019/03/D2.2.13-Procedures-for-imputing-component-values-in-FCDBs_PUBLIC.pdf)
- Buzzard, Price & Warren (1991) treat evaluation of the nutrient database as "the foremost consideration in selecting nutrient-calculation software" and give six questions for it (abstract only). — [Buzzard et al. 1991, Am J Clin Nutr 54:7–9](https://doi.org/10.1093/ajcn/54.1.7)
- A bounding analogue from exposure assessment: EuroFIR's value type BL notes that for results below the detection limit "a normal Selected Value can be 0.5 * LOD" and that this "is important when data are use for exposure assessment". — [EuroFIR Thesauri 2008](https://www.fao.org/uploads/media/EuroFIR_Thesauri_2008_02.pdf)
- EFSA's guidance on left-censored data reports lower-bound and upper-bound scenarios; its exact substitution rules were not verified (report not opened, HTTP 403). — [EFSA 2010, doi:10.2903/j.efsa.2010.1557](https://doi.org/10.2903/j.efsa.2010.1557)

### Inferences
- For the paper's plan audit, three numbers per nutrient would follow these conventions:
  1. the planned intake with unreported values as 0, labelled "not less than" (G&S) or MT;
  2. coverage: the share of the week's planned grams (and of distinct foods and ingredients) whose value for that nutrient was reported or documented-filled, rather than unknown;
  3. optionally, a filled estimate as a sensitivity bound, in the spirit of lower- and upper-bound reporting.

  Reporting only "% of target" with zeros hidden inside breaks the Citation Task Force standard.
- In ranking, "no credit for an unmeasured nutrient" can stay as a deliberately conservative choice for nutrients the planner tries to reach, provided it is stated as such. It should not be presented as the food's content. For nutrients with an upper limit, "unknown" should not pass a threshold as 0. The safe options are to flag the food to the physician, to exclude it under that rule, or to use a documented upper estimate. This mirrors Cost of the Diet, which states what it cannot calculate instead of counting it as zero.

### Gaps
- The Optifood manual's rule for missing values was not found or opened.
- No peer-reviewed food recommender paper describing missing-nutrient handling or coverage reporting was found in my searches. Two leads are **unverified** search snippets: a recipe-nutrition system that matched all ingredients for 91% of 23.5k recipes within a 10% error bound, possibly the Wageningen document at [edepot.wur.nl/540621](https://edepot.wur.nl/540621) (not opened); and a patent describing a display for foods lacking complete nutrient data.
- The EFSA (2010) lower-bound and upper-bound definitions were not checked against the report.

## 5. A defensible procedure for a small project

### Takeaway
The procedure has four parts:
- Store three states (reported, trace or logical zero, not reported) plus a provenance record for every value, recovering them from the raw file the app already has.
- Fill only by a documented order (same species in another form by water content; then the same species from a Bangladeshi analysis or another regional table; then a similar food only for nutrients that do not vary greatly between species), each fill with a quality code.
- Keep "not reported" as NULL in every computation, report adequacy as "not less than" together with coverage, and treat unknowns conservatively for nutrients with upper limits.
- State the remaining gap per nutrient in counts and in shares of the planned diet.

### Cited Findings
- Core rules the procedure rests on:
  - missing is never zero (Greenfield & Southgate);
  - zero only when absence is confirmed (EuroFIR);
  - decide trace and logical-zero rules before imputing (EuroFIR rec. 8);
  - document source and food code at value level (INFOODS);
  - prefer the same food in another form or of the same origin (EuroFIR rec. 2);
  - adjust when water differs by more than 10% (INFOODS);
  - exclude known rich sources from similar-food means (INFOODS);
  - an A match from another table beats a C match from the home table (INFOODS);
  - mark sums that contain zeros for missing values "not less than" (Greenfield & Southgate).

  — [Greenfield & Southgate ch. 9](https://www.fao.org/4/y4705e/y4705E14.htm); [ch. 11](https://www.fao.org/4/y4705e/y4705E16.htm); [EuroFIR D2.2.13](https://www.eurofir.org/wp-admin/wp-content/uploads/2019/03/D2.2.13-Procedures-for-imputing-component-values-in-FCDBs_PUBLIC.pdf); [FAO/INFOODS Food Matching v1.2](https://www.fao.org/fileadmin/templates/food_composition/documents/upload/INFOODSGuidelinesforFoodMatching_version_1_2.pdf)
- The dry-matter conversion for another form of the same food. — [FAO/INFOODS Converting Units v1.0, Table 3.5-2](https://www.fao.org/fileadmin/templates/food_composition/documents/1nutrition/Conversion_Guidelines-V1.0.pdf); [USDA SR28 BFSN example](https://www.ars.usda.gov/ARSUserFiles/80400525/Data/SR/SR28/sr28_doc.pdf)
- FCTB itself borrowed from IFCT, Thai, Vietnamese, Pakistani, USDA, UK and Danish tables and the FAO/INFOODS analytical and biodiversity databases. It kept "[ ]" for low-quality or alternative-method values and blank for missing. — [FCTB 2013](https://www.fao.org/fileadmin/templates/food_composition/documents/FCT_10_2_14_final_version.pdf)
- The Indian Nutrient Databank's documented order was IFCT 2017, then IFCT 2004, then UK CoFID, then USDA FoodData Central. — [Vijayakumar et al. 2024](https://pmc.ncbi.nlm.nih.gov/articles/PMC11277795/)
- Quality checks: a random double check of imputed values, a comparison with analyses when available, and food-group statistics between versions (EuroFIR recs. 13–14); edit limits at the 1st and 99th percentile per food group (Schakel). — [EuroFIR D2.2.13](https://www.eurofir.org/wp-admin/wp-content/uploads/2019/03/D2.2.13-Procedures-for-imputing-component-values-in-FCDBs_PUBLIC.pdf); [Schakel et al. 1997](https://ars.usda.gov/ARSUserFiles/80400525/Articles/jfca10_102-114.pdf)
- The raw file already holds blanks, "Tr" and a `Gap Filled` column; the converter maps blanks and "Tr" to 0. — [raw file](file:///d:/physician/data/food/raw/Bangladeshi_Indian_Foods_Nutrition_700_antioxidants.csv); [schema.md](file:///d:/physician/data/food/schema.md)

### Inferences
This is a proposed procedure, synthesized from the sources above. It is not taken whole from any one document.

1. **Store the state, not just the number** (in `scripts/convert_datasets.py`, then regenerate and validate, as the repo's data rules require).
   - Not reported: store NULL, never 0.
   - "Tr": a trace status. For computation, use 0 or a small documented value, decided once per nutrient (EuroFIR rec. 8). FCTB does not define its trace limits, so state the choice.
   - Logical or assumed zero only for documented cases, such as vitamin A in refined sugar or B12 in plant foods; status LZ, method U or USDA Z.
   - Reported numbers: status MN or BE.
   - Add a long-format provenance table (food_id, nutrient, value, status, method, source table, source code, donor food, formula, quality code A–D, note). It replaces the single per-row `source` text for nutrient-level provenance.
2. **Fill in this order, stopping at the first that applies**, and record the step as the method code:
   - a. *Same species, same edible portion, other form, in FCTB*, converted by water/solids (value × (100 − water of target) / (100 − water of donor)); add retention only if a documented factor exists. Method: USDA BFSN, EuroFIR K/R. This is what 0.16.0 did for dried fesha and pomfret.
   - b. *Same species and edible portion, analysed in Bangladesh*, from a peer-reviewed paper (EuroFIR acquisition type P) or FCTB's own archival sources. Adjust for water if it differs by more than 10% and for fat-related components if fat differs by more than 10%. This is an A or B match.
   - c. *Same species in IFCT 2017*, then other South Asian tables, then USDA or other tables (acquisition type F, method I, USDA T). Check species, edible portion (whole with bones and eyes, or fillet), raw/cooked state and the nutrient definition (vitamin A as RAE; this repo has already found IFCT plant rows storing β-carotene as "RAE"). Adjust for water.
   - d. *Similar food*, meaning the same genus or family and the same edible portion, or a mean of at least three such foods with known rich sources excluded. Use this only for nutrients that vary little within the group (water-adjusted minerals in fish eaten whole might qualify, with care). Do not use it for vitamin A in fish, which varies by orders of magnitude between species. Quality B or C, method I or IG.
   - e. Otherwise *leave NULL* (EuroFIR N) and list the gap. Do not use a group mean for mola's vitamin A, and keep mola out of other fish's means.
3. **Rank quality, not source.** An exact-species value from IFCT or a paper (A) beats a different-species value from FCTB (C), as INFOODS says. Give every filled value its A–D code, and keep the donor's own table code so the fill can be reproduced.
4. **Compute with NULL explicit.**
   - Totals over a recipe or a planned week sum only reported or filled values. They return the sum, a "not less than" flag when any contributing food is NULL for that nutrient, and the coverage: the share of the week's planned grams of foods with a value.
   - Ranking may keep "no credit" for NULL on nutrients the planner tries to reach, but should say so.
   - For limit nutrients (sodium, potassium), a NULL must not pass a threshold as 0. Flag the food for the physician, exclude it under that rule, or use a documented upper estimate. The ten no-mineral fish make an immediate test case for the potassium rule and the salt ration.
5. **Check fills** with EuroFIR's double check of a random sample of fills, Schakel's food-group edit limits (1st–99th percentile), and a diff of food-group statistics between versions.
6. **State the remaining gap in the paper**, following the Citation Task Force standard:
   - how missing values were handled;
   - per nutrient, the number of foods with a reported value, filled by method (and from which table), logical zero, trace, and still missing (overall, for `bangladeshi` foods, and for fish);
   - for the plan audit, each adequacy figure as "not less than" with its coverage;
   - optionally, a sensitivity run in which documented fills (or, separately, plausible group values) replace NULLs, to show how far the lower bound could move;
   - the direction of the remaining bias in plain words: intake and adequacy are underestimated, foods without values are under-selected, and for limit nutrients unknowns are handled conservatively.

   Every number should come from a script output, per the repo's rule that each figure traces to a file.
7. **Bump `ENGINE_VERSION` and update the README** if the change alters plans (it will, if NULL handling changes rankings or the potassium and sodium rules), per the repo's data rules.

### Gaps
- No official nutrient retention factors for drying exist (INFOODS 2012), so the dried-fish conversions assume full retention. That is reasonable for minerals but should be stated, and vitamins should not be converted this way without a factor.
- Which Bangladeshi analytical papers cover the ten fish rows (mola, chanda, pool barb, Gangetic ailia, river shad, razorbelly minnow, mud perch, stinging catfish, giant sea perch) was outside this note's scope; another researcher is covering small-fish values.
- Whether FCTB's Excel version, or its archival database, holds values the PDF user table leaves blank is unknown.
- Whether the raw file's `Gap Filled` flag can serve as per-value provenance for existing borrowed values was not checked.
- Choosing a fill value for "Tr" (0, half a detection limit, or the table's rounding limit) has no FCTB-specific guidance, because FCTB does not publish its trace limits. The choice should be stated and its effect checked.
