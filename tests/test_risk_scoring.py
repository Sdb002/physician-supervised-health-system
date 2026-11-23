"""Threshold validation table — doubles as the thesis validation table.

Every case cites the band it exercises in data/reference/biomarker_ranges.yaml
(ADA 2024 glucose and HbA1c, ACC/AHA 2017 blood pressure, WHO 2011 hemoglobin,
KDIGO 2024 eGFR and potassium, ATP III lipids).
"""

import pytest

from src.clinical.risk_scoring import (
    bp_category,
    derive_conditions,
    overall_risk,
    score_biomarker,
    score_biomarkers,
)

GLUCOSE_CASES = [
    (65, "hypoglycemia", "high"),
    (70, "normal", "none"),
    (99.9, "normal", "none"),
    (100, "prediabetes", "moderate"),
    (125.9, "prediabetes", "moderate"),
    (126, "diabetes_range", "high"),
    (300, "diabetes_range", "high"),
]

SYSTOLIC_CASES = [
    (110, "normal", "none"),
    (119.9, "normal", "none"),
    (120, "elevated", "low"),
    (129.9, "elevated", "low"),
    (130, "hypertension_stage1", "moderate"),
    (140, "hypertension_stage2", "high"),
    (179.9, "hypertension_stage2", "high"),
    (180, "hypertensive_crisis", "critical"),
]

DIASTOLIC_CASES = [
    (70, "normal", "none"),
    (80, "hypertension_stage1", "moderate"),
    (90, "hypertension_stage2", "high"),
    (120, "hypertensive_crisis", "critical"),
]

HEMOGLOBIN_CASES = [
    # (value, sex, pregnant, label, risk)
    (14.0, "male", False, "normal", "none"),
    (12.5, "male", False, "mild_anemia", "moderate"),
    (10.0, "male", False, "moderate_anemia", "high"),
    (7.9, "male", False, "severe_anemia", "critical"),
    (12.0, "female", False, "normal", "none"),
    (11.5, "female", False, "mild_anemia", "moderate"),
    (11.0, "female", True, "normal", "none"),
    (10.5, "female", True, "mild_anemia", "moderate"),
    (9.0, "female", True, "moderate_anemia", "high"),
    (6.9, "female", True, "severe_anemia", "critical"),
]


# engine 0.15.0: the visit's other laboratory values
HBA1C_CASES = [
    (5.6, "normal", "none"),
    (5.7, "prediabetes", "moderate"),
    (6.4, "prediabetes", "moderate"),
    (6.5, "diabetes_range", "high"),
]

EGFR_CASES = [
    (95, "normal", "none"),
    (90, "normal", "none"),
    (89.9, "mildly_decreased", "none"),
    (60, "mildly_decreased", "none"),
    (59.9, "ckd_g3a", "moderate"),
    (45, "ckd_g3a", "moderate"),
    (44.9, "ckd_g3b", "high"),
    (30, "ckd_g3b", "high"),
    (29.9, "ckd_g4", "critical"),
    (15, "ckd_g4", "critical"),
    (14.9, "kidney_failure", "critical"),
]

POTASSIUM_CASES = [
    (3.2, "normal", "none"),  # no cited lower band: left to the physician
    (5.0, "normal", "none"),  # hyperkalaemia is > 5.0
    (5.1, "hyperkalemia", "moderate"),
    (5.5, "hyperkalemia", "moderate"),
    (5.6, "hyperkalemia_over_5_5", "high"),
]

TOTAL_CHOLESTEROL_CASES = [
    (199, "desirable", "none"),
    (200, "borderline_high", "low"),
    (239, "borderline_high", "low"),
    (240, "high_total_cholesterol", "moderate"),
]

LDL_CASES = [
    (99, "optimal", "none"),
    (100, "near_optimal", "none"),
    (130, "borderline_high", "low"),
    (159, "borderline_high", "low"),
    (160, "high_ldl", "moderate"),
    (189, "high_ldl", "moderate"),
    (190, "very_high_ldl", "high"),
]

HDL_CASES = [
    (39, "low_hdl", "low"),
    (40, "normal", "none"),
    (60, "high_hdl", "none"),
]

TRIGLYCERIDE_CASES = [
    (149, "normal", "none"),
    (150, "borderline_high", "low"),
    (200, "high_triglycerides", "moderate"),
    (499, "high_triglycerides", "moderate"),
    (500, "very_high_triglycerides", "high"),
]

# biomarker -> its cases, for the tests below and the thesis table
# (notebooks/03_results_figures.ipynb)
MORE_CASES = {
    "hba1c": HBA1C_CASES,
    "egfr": EGFR_CASES,
    "potassium": POTASSIUM_CASES,
    "total_cholesterol": TOTAL_CHOLESTEROL_CASES,
    "ldl_cholesterol": LDL_CASES,
    "hdl_cholesterol": HDL_CASES,
    "triglycerides": TRIGLYCERIDE_CASES,
}


@pytest.mark.parametrize("biomarker,value,label,risk",
                         [(b, *case) for b, cases in MORE_CASES.items() for case in cases])
def test_other_laboratory_bands(biomarker, value, label, risk):
    flag = score_biomarker(biomarker, value)
    assert (flag.label, flag.risk) == (label, risk)


def test_kidney_potassium_and_lipid_bands_make_their_conditions():
    flags = score_biomarkers({"egfr": 40, "potassium": 5.4, "ldl_cholesterol": 170}, "male")
    assert set(derive_conditions(flags)) == {"chronic_kidney_disease", "hyperkalemia",
                                             "high_cholesterol"}
    # G2, borderline lipids and a potassium of 5.0 make none
    flags = score_biomarkers({"egfr": 75, "potassium": 5.0, "ldl_cholesterol": 150,
                              "total_cholesterol": 230, "triglycerides": 600}, "male")
    assert derive_conditions(flags) == []
    assert score_biomarkers({"total_cholesterol": 250}, "male")[0].label == "high_total_cholesterol"
    assert derive_conditions(score_biomarkers({"total_cholesterol": 250}, "male")) == [
        "high_cholesterol"]


def test_an_hba1c_in_the_diabetes_range_makes_diabetes():
    assert derive_conditions(score_biomarkers({"hba1c": 7.2}, "female")) == ["diabetes"]
    assert derive_conditions(score_biomarkers({"hba1c": 6.0}, "female")) == ["diabetes"]


@pytest.mark.parametrize("value,label,risk", GLUCOSE_CASES)
def test_fasting_glucose_bands(value, label, risk):
    flag = score_biomarker("fasting_glucose", value)
    assert (flag.label, flag.risk) == (label, risk)


@pytest.mark.parametrize("value,label,risk", SYSTOLIC_CASES)
def test_systolic_bands(value, label, risk):
    flag = score_biomarker("systolic_bp", value)
    assert (flag.label, flag.risk) == (label, risk)


@pytest.mark.parametrize("value,label,risk", DIASTOLIC_CASES)
def test_diastolic_bands(value, label, risk):
    flag = score_biomarker("diastolic_bp", value)
    assert (flag.label, flag.risk) == (label, risk)


@pytest.mark.parametrize("value,sex,pregnant,label,risk", HEMOGLOBIN_CASES)
def test_hemoglobin_bands(value, sex, pregnant, label, risk):
    flag = score_biomarker("hemoglobin", value, sex, pregnant)
    assert (flag.label, flag.risk) == (label, risk)


def test_bp_category_takes_more_severe_component():
    flags = score_biomarkers({"systolic_bp": 135, "diastolic_bp": 70}, "male")
    assert bp_category(flags) == "hypertension_stage1"
    flags = score_biomarkers({"systolic_bp": 118, "diastolic_bp": 92}, "male")
    assert bp_category(flags) == "hypertension_stage2"


def test_derive_conditions():
    flags = score_biomarkers(
        {"fasting_glucose": 130, "systolic_bp": 145, "diastolic_bp": 92, "hemoglobin": 9.0},
        sex="female",
    )
    assert set(derive_conditions(flags)) == {"diabetes", "hypertension", "anemia"}


def test_prediabetes_maps_to_diabetes_rule():
    flags = score_biomarkers({"fasting_glucose": 110}, "male")
    assert derive_conditions(flags) == ["diabetes"]


def test_overall_risk_and_unknown_keys_ignored():
    flags = score_biomarkers(
        {"fasting_glucose": 95, "hemoglobin": 7.0, "unknown_marker": 42},
        sex="female",
    )
    assert len(flags) == 2
    assert overall_risk(flags) == "critical"
    assert overall_risk([]) == "none"
