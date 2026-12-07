"""Set 1 - Loan Eligibility Engine (Day 11: Intro + Control Statements).

Covers: type hints for locals, f-strings, if-elif ladders + nested
conditions, match/case, loops with continue/break/else, edge cases.
"""

DAILY_APPROVAL_LIMIT: int = 5
MIN_AGE: int = 21
MAX_AGE: int = 60
MAX_EMI_RATIO: float = 0.40
MAX_EXISTING_LOANS: int = 3


def credit_band(score: int) -> str:
    """Map a credit score to a band using an if-elif ladder."""
    band: str = "invalid"
    if score < 300 or score > 900:
        band = "invalid"
    elif score >= 750:
        band = "excellent"
    elif score >= 650:
        band = "good"
    elif score >= 550:
        band = "fair"
    else:
        band = "poor"
    return band


def product_for_band(band: str) -> tuple[str, float | None]:
    """Map credit band to (product, interest rate) with match/case."""
    product: str = "None"
    rate: float | None = None
    match band:
        case "excellent":
            product = "Home Loan Premium"
            rate = 8.5
        case "good":
            product = "Personal Loan Plus"
            rate = 10.5
        case "fair":
            product = "Secured Loan Standard"
            rate = 13.5
        case "poor":
            product = "No product - score too low"
            rate = None
        case _:
            product = "No product - invalid score"
            rate = None
    return product, rate


def decide(applicant: dict) -> dict:
    """Apply the six eligibility rules; return decision + reasons."""
    name: str = str(applicant.get("name", "UNKNOWN"))
    age: int = int(applicant.get("age", 0))
    income: float = float(applicant.get("monthly_income", 0.0))
    emi: float = float(applicant.get("proposed_emi", 0.0))
    score: int = int(applicant.get("credit_score", 0))
    employment: str = str(applicant.get("employment", "")).lower()
    existing: int = int(applicant.get("existing_loans", 0))

    reasons: list[str] = []
    eligible: bool = True

    # Rule 1: age band 21-60 (nested check for negative/garbage ages).
    if age < 0:
        eligible = False
        reasons.append(f"invalid age {age}: age cannot be negative")
    elif age < MIN_AGE or age > MAX_AGE:
        eligible = False
        reasons.append(f"age {age} outside eligible band {MIN_AGE}-{MAX_AGE}")
    else:
        reasons.append(f"age {age} within band {MIN_AGE}-{MAX_AGE}")

    # Rule 2: income-to-EMI ratio (EMI must be <= 40% of income).
    if income <= 0:
        eligible = False
        reasons.append(f"monthly income {income:.2f} is zero/negative: cannot assess EMI")
    else:
        ratio: float = emi / income
        if ratio > MAX_EMI_RATIO:
            eligible = False
            reasons.append(f"EMI ratio {ratio:.2%} exceeds limit {MAX_EMI_RATIO:.0%}")
        else:
            reasons.append(f"EMI ratio {ratio:.2%} within limit {MAX_EMI_RATIO:.0%}")

    # Rule 3: credit-score band via if-elif ladder.
    band: str = credit_band(score)
    if band in ("invalid", "poor"):
        eligible = False
        reasons.append(f"credit score {score} -> band '{band}': rejected")
    else:
        reasons.append(f"credit score {score} -> band '{band}': acceptable")

    # Rule 4: employment type (nested: unemployed rejected outright,
    # others pass; self-employed needs fair band or better).
    if employment == "unemployed":
        eligible = False
        reasons.append("employment 'unemployed': rejected")
    elif employment in ("salaried", "government", "self-employed"):
        if employment == "self-employed" and band == "fair":
            reasons.append("self-employed with 'fair' band: needs collateral flag")
        reasons.append(f"employment '{employment}': acceptable")
    else:
        eligible = False
        reasons.append(f"employment '{employment}': unknown type")

    # Rule 5: existing-loan limit.
    if existing < 0:
        eligible = False
        reasons.append(f"existing loans {existing}: invalid count")
    elif existing > MAX_EXISTING_LOANS:
        eligible = False
        reasons.append(f"existing loans {existing} exceed limit {MAX_EXISTING_LOANS}")
    else:
        reasons.append(f"existing loans {existing} within limit {MAX_EXISTING_LOANS}")

    # Rule 6: final decision + match/case product mapping.
    product: str = "None"
    rate: float | None = None
    if eligible:
        product, rate = product_for_band(band)
        if rate is None:  # safety net: band check should have caught this
            eligible = False
            reasons.append("no loan product available for band")
        else:
            reasons.append(f"APPROVED: {product} @ {rate:.2f}%")
    else:
        product, rate = product_for_band(band if band != "invalid" else "unknown")
        reasons.append("REJECTED: one or more rules failed")

    return {
        "name": name,
        "eligible": eligible,
        "band": band,
        "product": product,
        "rate": rate,
        "reasons": reasons,
    }


def main() -> None:
    """Driver: process ten applicants, daily cap, decision table, edges."""
    applicants: list[dict] = [
        {"name": "Aarav", "age": 30, "monthly_income": 80000, "proposed_emi": 20000, "credit_score": 780, "employment": "salaried", "existing_loans": 1},
        {"name": "Diya", "age": 19, "monthly_income": 50000, "proposed_emi": 10000, "credit_score": 700, "employment": "salaried", "existing_loans": 0},
        {"name": "Kabir", "age": 45, "monthly_income": 0, "proposed_emi": 5000, "credit_score": 720, "employment": "government", "existing_loans": 0},
        {"name": "Meera", "age": -5, "monthly_income": 60000, "proposed_emi": 10000, "credit_score": 680, "employment": "salaried", "existing_loans": 0},
        {"name": "Arjun", "age": 35, "monthly_income": 40000, "proposed_emi": 30000, "credit_score": 660, "employment": "self-employed", "existing_loans": 1},
        {"name": "Anaya", "age": 50, "monthly_income": 120000, "proposed_emi": 30000, "credit_score": 950, "employment": "salaried", "existing_loans": 0},
        {"name": "Vikram", "age": 28, "monthly_income": 90000, "proposed_emi": 25000, "credit_score": 580, "employment": "self-employed", "existing_loans": 2},
        {"name": "Ishita", "age": 33, "monthly_income": 70000, "proposed_emi": 15000, "credit_score": 500, "employment": "salaried", "existing_loans": 0},
        {"name": "Rohan", "age": 40, "monthly_income": 100000, "proposed_emi": 20000, "credit_score": 760, "employment": "unemployed", "existing_loans": 0},
        {"name": "Sneha", "age": 29, "monthly_income": 85000, "proposed_emi": 20000, "credit_score": 790, "employment": "government", "existing_loans": 5},
    ]

    approvals: int = 0
    print(f"{'Name':<8} {'Age':>4} {'Income':>10} {'Score':>6} {'Band':<10} {'Decision':<9} Product")
    print(f"{'-' * 8:<8} {'-' * 4:>4} {'-' * 10:>10} {'-' * 6:>6} {'-' * 10:<10} {'-' * 9:<9} {'-' * 20}")
    for app in applicants:
        name: str = str(app["name"])
        # Skip structurally invalid records before running the rules.
        if not isinstance(app.get("age"), int) or not isinstance(app.get("credit_score"), int):
            print(f"{name:<8} {'--':>4} {'--':>10} {'--':>6} {'skipped':<10} {'SKIP':<9} invalid record type")
            continue
        result: dict = decide(app)
        status: str = "APPROVED" if result["eligible"] else "REJECTED"
        rate_txt: str = f"{result['rate']:.2f}%" if result["rate"] is not None else "--"
        print(f"{name:<8} {app['age']:>4} {app['monthly_income']:>10} {app['credit_score']:>6} {result['band']:<10} {status:<9} {result['product']} ({rate_txt})")
        for r in result["reasons"]:
            print(f"           - {r}")
        if result["eligible"]:
            approvals += 1
            if approvals >= DAILY_APPROVAL_LIMIT:
                print(f"\nDaily approval limit ({DAILY_APPROVAL_LIMIT}) reached: stopping intake.")
                break
    else:
        print(f"\nIntake finished without hitting the daily limit ({approvals} approvals).")

    # Edge-case spotlight required by the task.
    print(f"\nEdge cases handled:")
    print(f"  zero income   -> income check rejects before any division; no ZeroDivisionError")
    print(f"  negative age  -> explicit 'invalid age' branch (got: {decide(applicants[3])['reasons'][0]})")
    print(f"  score 950     -> band 'invalid', rejected (got: {decide(applicants[5])['band']})")


if __name__ == "__main__":
    main()
