"""Loan-eligibility rules (Day 11 business logic) protected by the Day 18 test suite.

Six rules:
  R1 - Applicant age must be at least 21 years.
  R2 - Credit-score band: <600 reject, 600-699 manual review, >=700 strong.
  R3 - Monthly income must be at least Rs.25,000.
  R4 - Debt-to-income ratio must not exceed 0.45.
  R5 - Employment tenure must be at least 6 months.
  R6 - Requested loan must not exceed 10x monthly income (and never above
       the absolute cap of Rs.5,000,000).

An applicant is ELIGIBLE only when every rule passes. Invalid inputs raise
ValueError so bad data can never silently pass a rule.
"""

from dataclasses import dataclass

MIN_AGE = 21
MIN_CREDIT_SCORE = 300
MAX_CREDIT_SCORE = 900
REVIEW_SCORE = 600
STRONG_SCORE = 700
MIN_MONTHLY_INCOME = 25000.0
MAX_DEBT_TO_INCOME = 0.45
MIN_EMPLOYMENT_MONTHS = 6
MAX_INCOME_MULTIPLE = 10.0
ABSOLUTE_LOAN_CAP = 5000000.0


@dataclass
class Applicant:
    """A loan applicant. All amounts are in rupees."""

    name: str
    age: int
    credit_score: int
    monthly_income: float
    monthly_debt: float
    employment_months: int
    requested_amount: float


def _validate(applicant):
    """Raise ValueError for physically impossible / bad input data."""
    if applicant.age < 0:
        raise ValueError("age cannot be negative")
    if not (MIN_CREDIT_SCORE <= applicant.credit_score <= MAX_CREDIT_SCORE):
        raise ValueError(
            "credit_score must be between %d and %d"
            % (MIN_CREDIT_SCORE, MAX_CREDIT_SCORE)
        )
    if applicant.monthly_income < 0:
        raise ValueError("monthly_income cannot be negative")
    if applicant.monthly_debt < 0:
        raise ValueError("monthly_debt cannot be negative")
    if applicant.employment_months < 0:
        raise ValueError("employment_months cannot be negative")
    if applicant.requested_amount <= 0:
        raise ValueError("requested_amount must be positive")


def check_age(applicant):
    """R1: applicant must be at least MIN_AGE years old."""
    _validate(applicant)
    if applicant.age >= MIN_AGE:
        return True, "age OK"
    return False, "applicant must be at least %d years old" % MIN_AGE


def credit_band(score):
    """R2: map a credit score to its band.

    Returns 'reject' (<600), 'review' (600-699) or 'strong' (>=700).
    """
    if not (MIN_CREDIT_SCORE <= score <= MAX_CREDIT_SCORE):
        raise ValueError(
            "credit_score must be between %d and %d"
            % (MIN_CREDIT_SCORE, MAX_CREDIT_SCORE)
        )
    if score < REVIEW_SCORE:
        return "reject"
    if score < STRONG_SCORE:
        return "review"
    return "strong"


def check_credit(applicant):
    """R2: only 'review' and 'strong' bands may proceed."""
    _validate(applicant)
    band = credit_band(applicant.credit_score)
    if band == "reject":
        return False, "credit score below %d" % REVIEW_SCORE
    return True, "credit band: %s" % band


def check_income(applicant):
    """R3: monthly income must meet the minimum threshold."""
    _validate(applicant)
    if applicant.monthly_income >= MIN_MONTHLY_INCOME:
        return True, "income OK"
    return False, "monthly income below Rs.%.0f" % MIN_MONTHLY_INCOME


def debt_to_income(applicant):
    """Return monthly_debt / monthly_income. Zero income raises ValueError."""
    _validate(applicant)
    if applicant.monthly_income == 0:
        raise ValueError("cannot compute debt-to-income with zero income")
    return applicant.monthly_debt / applicant.monthly_income


def check_dti(applicant):
    """R4: debt-to-income ratio must not exceed MAX_DEBT_TO_INCOME."""
    ratio = debt_to_income(applicant)
    if ratio <= MAX_DEBT_TO_INCOME:
        return True, "debt-to-income OK (%.2f)" % ratio
    return False, "debt-to-income %.2f exceeds %.2f" % (
        ratio,
        MAX_DEBT_TO_INCOME,
    )


def check_employment(applicant):
    """R5: minimum employment tenure."""
    _validate(applicant)
    if applicant.employment_months >= MIN_EMPLOYMENT_MONTHS:
        return True, "employment tenure OK"
    return False, "employment tenure below %d months" % MIN_EMPLOYMENT_MONTHS


def check_loan_amount(applicant):
    """R6: requested amount within 10x income and under the absolute cap."""
    _validate(applicant)
    if applicant.requested_amount > ABSOLUTE_LOAN_CAP:
        return False, "requested amount exceeds cap of Rs.%.0f" % ABSOLUTE_LOAN_CAP
    if applicant.requested_amount > MAX_INCOME_MULTIPLE * applicant.monthly_income:
        return False, "requested amount exceeds %.0fx monthly income" % (
            MAX_INCOME_MULTIPLE
        )
    return True, "loan amount OK"


def evaluate_eligibility(applicant):
    """Run all six rules. Returns {'eligible': bool, 'reasons': [str]}."""
    checks = (
        check_age(applicant),
        check_credit(applicant),
        check_income(applicant),
        check_dti(applicant),
        check_employment(applicant),
        check_loan_amount(applicant),
    )
    reasons = [reason for passed, reason in checks if not passed]
    return {"eligible": not reasons, "reasons": reasons}
