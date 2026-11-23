"""Kidney function from a serum creatinine: the 2021 CKD-EPI equation.

KDIGO 2024 (Recommendation 1.1.2.1) stages CKD on the creatinine-based
estimated GFR, and its Practice Point 1.2.4.2 says race should not enter the
computation; the 2021 CKD-EPI creatinine equation was refitted without it:

    Inker LA et al. New Creatinine- and Cystatin C-Based Equations to
    Estimate GFR without Race. N Engl J Med 2021;385:1737-1749,
    doi:10.1056/NEJMoa2102953. As the National Kidney Foundation gives it
    (https://www.kidney.org/ckd-epi-creatinine-equation-2021):

    eGFR = 142 x min(Scr/K, 1)^a x max(Scr/K, 1)^-1.200 x 0.9938^age
           x 1.012 [if female]
    Scr in mg/dL (IDMS-standardized); K = 0.7 (female) or 0.9 (male);
    a = -0.241 (female) or -0.302 (male); eGFR in mL/min/1.73 m2.

A laboratory that prints its own eGFR may have used another equation;
KDIGO's Practice Point 1.2.4.1 asks for one equation within a region, so an
eGFR entered at intake is used as it is and only a missing one is estimated.
"""

CREATININE_UMOL_PER_MG_DL = 88.4  # µmol/L in 1 mg/dL of creatinine

_K = {"female": 0.7, "male": 0.9}
_ALPHA = {"female": -0.241, "male": -0.302}


def ckd_epi_2021(creatinine_mg_dl: float, age: int, sex: str) -> float:
    """Estimated GFR in mL/min/1.73 m², to one decimal. `sex` is "male" or
    "female" (anything else is taken as female, as the patient record
    allows only those two)."""
    if creatinine_mg_dl <= 0:
        raise ValueError("creatinine must be positive")
    sex = "male" if sex == "male" else "female"
    ratio = creatinine_mg_dl / _K[sex]
    egfr = (142.0 * min(ratio, 1.0) ** _ALPHA[sex] * max(ratio, 1.0) ** -1.200
            * 0.9938 ** age * (1.012 if sex == "female" else 1.0))
    return round(egfr, 1)


def with_estimated_egfr(biomarkers: dict, age: int, sex: str) -> tuple[dict, str | None]:
    """The visit's biomarkers with an eGFR to score, and where it came from:
    "reported" when the laboratory's eGFR was entered, "ckd_epi_2021" when it
    was estimated from the creatinine, None when there is neither. The
    stored visit is not changed."""
    values = dict(biomarkers or {})
    if values.get("egfr") is not None:
        return values, "reported"
    creatinine = values.get("creatinine")
    if creatinine is None:
        return values, None
    values["egfr"] = ckd_epi_2021(float(creatinine), age, sex)
    return values, "ckd_epi_2021"
