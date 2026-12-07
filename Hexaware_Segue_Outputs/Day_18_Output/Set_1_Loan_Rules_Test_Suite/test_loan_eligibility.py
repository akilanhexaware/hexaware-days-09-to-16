"""Pytest suite for the six loan-eligibility rules.

Covers: positive / negative / boundary / edge cases, parametrised
credit-score bands, pytest.raises for invalid input, function- and
module-scoped fixtures, smoke/regression markers and one conditional skip.
"""
import sys

import pytest

from loan_eligibility import (
    ABSOLUTE_LOAN_CAP,
    Applicant,
    check_age,
    check_credit,
    check_dti,
    check_employment,
    check_income,
    check_loan_amount,
    credit_band,
    debt_to_income,
    evaluate_eligibility,
)


# ---------------------------------------------------------------- fixtures
@pytest.fixture(scope="module")
def base_income():
    """Module-scoped fixture: shared baseline income for the whole module."""
    return 60000.0


@pytest.fixture()
def applicant(base_income):
    """Function-scoped fixture: a fresh, fully-eligible applicant per test."""
    return Applicant(
        name="Test Applicant",
        age=30,
        credit_score=750,
        monthly_income=base_income,
        monthly_debt=10000.0,
        employment_months=24,
        requested_amount=300000.0,
    )


# ------------------------------------------------------------- R2 bands
@pytest.mark.smoke
@pytest.mark.parametrize(
    "score,expected",
    [
        (300, "reject"),   # edge: lowest valid score
        (599, "reject"),   # boundary: just below review band
        (600, "review"),   # boundary: review band starts
        (650, "review"),   # inside review band
        (699, "review"),   # boundary: just below strong band
        (700, "strong"),   # boundary: strong band starts
        (750, "strong"),   # typical strong score
        (900, "strong"),   # edge: highest valid score
    ],
)
def test_credit_band_parametrised(score, expected):
    assert credit_band(score) == expected


@pytest.mark.regression
def test_credit_reject_band_blocks_eligibility(applicant):
    applicant.credit_score = 550
    passed, _ = check_credit(applicant)
    assert passed is False
    assert evaluate_eligibility(applicant)["eligible"] is False


# ------------------------------------------------------------- R1 age
@pytest.mark.smoke
def test_eligible_applicant_passes_all_rules(applicant):
    result = evaluate_eligibility(applicant)
    assert result == {"eligible": True, "reasons": []}


@pytest.mark.regression
@pytest.mark.parametrize("age", [21, 22, 65])
def test_age_boundary_accepts(applicant, age):
    applicant.age = age
    passed, _ = check_age(applicant)
    assert passed is True


@pytest.mark.regression
def test_age_below_minimum_rejected(applicant):
    applicant.age = 20  # boundary: one year below minimum
    passed, reason = check_age(applicant)
    assert passed is False
    assert "21" in reason


# ------------------------------------------------------------- R3 income
@pytest.mark.smoke
def test_income_at_minimum_accepted(applicant):
    applicant.monthly_income = 25000.0  # boundary value
    passed, _ = check_income(applicant)
    assert passed is True


@pytest.mark.regression
def test_income_below_minimum_rejected(applicant):
    applicant.monthly_income = 24999.0
    passed, _ = check_income(applicant)
    assert passed is False


# ------------------------------------------------------------- R4 DTI
@pytest.mark.regression
def test_dti_at_boundary_accepted(applicant):
    applicant.monthly_income = 100000.0
    applicant.monthly_debt = 45000.0  # exactly 0.45
    passed, _ = check_dti(applicant)
    assert passed is True


@pytest.mark.regression
def test_dti_above_limit_rejected(applicant):
    applicant.monthly_income = 100000.0
    applicant.monthly_debt = 45001.0
    passed, _ = check_dti(applicant)
    assert passed is False


@pytest.mark.regression
def test_dti_zero_income_raises(applicant):
    applicant.monthly_income = 0
    with pytest.raises(ValueError, match="zero income"):
        debt_to_income(applicant)


# ------------------------------------------------------------- R5 employment
@pytest.mark.regression
@pytest.mark.parametrize("months,expected", [(6, True), (5, False), (0, False)])
def test_employment_tenure_boundary(applicant, months, expected):
    applicant.employment_months = months
    passed, _ = check_employment(applicant)
    assert passed is expected


# ------------------------------------------------------------- R6 amount
@pytest.mark.regression
def test_loan_amount_exactly_10x_income_accepted(applicant):
    applicant.monthly_income = 50000.0
    applicant.requested_amount = 500000.0  # exactly 10x
    passed, _ = check_loan_amount(applicant)
    assert passed is True


@pytest.mark.regression
def test_loan_amount_above_10x_income_rejected(applicant):
    applicant.monthly_income = 50000.0
    applicant.requested_amount = 500001.0
    passed, _ = check_loan_amount(applicant)
    assert passed is False


@pytest.mark.regression
def test_loan_amount_absolute_cap_rejected(applicant):
    applicant.monthly_income = 1000000.0  # 10x rule would allow it
    applicant.requested_amount = ABSOLUTE_LOAN_CAP + 1
    passed, _ = check_loan_amount(applicant)
    assert passed is False


# ------------------------------------------------------------- invalid input
@pytest.mark.regression
@pytest.mark.parametrize(
    "field,value",
    [
        ("age", -1),
        ("credit_score", 299),
        ("credit_score", 901),
        ("monthly_income", -500.0),
        ("monthly_debt", -1.0),
        ("employment_months", -2),
        ("requested_amount", 0),
    ],
)
def test_invalid_inputs_raise_value_error(applicant, field, value):
    setattr(applicant, field, value)
    with pytest.raises(ValueError):
        evaluate_eligibility(applicant)


@pytest.mark.regression
def test_credit_band_out_of_range_raises():
    with pytest.raises(ValueError, match="between 300 and 900"):
        credit_band(950)


# ------------------------------------------------------------- aggregation
@pytest.mark.smoke
def test_multiple_failures_all_reported(applicant):
    applicant.age = 18
    applicant.credit_score = 500
    applicant.monthly_income = 10000.0
    result = evaluate_eligibility(applicant)
    assert result["eligible"] is False
    assert len(result["reasons"]) >= 3


@pytest.mark.skipif(
    sys.platform == "nonexistent-os",
    reason="demonstrates conditional skip; runs on real platforms",
)
@pytest.mark.regression
def test_conditional_skip_demo_passes(applicant):
    assert evaluate_eligibility(applicant)["eligible"] is True


@pytest.mark.skip(reason="New co-applicant rule not yet implemented (backlog).")
def test_co_applicant_rule_placeholder():
    assert False  # placeholder for a future requirement
