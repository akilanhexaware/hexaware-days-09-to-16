"""Set 3 - Insurance Premium Bands (Day 11: Intro + Control Statements).

Covers: BMI + nested if, match/case with guards, operator precedence,
for loop with break/else, type-conversion error handling.
"""

SMOKER_LOADING: float = 0.20


def bmi_and_loading(weight_kg: float, height_m: float) -> tuple[float, str, float]:
    """BMI value, class, and loading % via nested if statements."""
    if height_m <= 0:
        raise ValueError(f"invalid height {height_m}: must be positive")
    if weight_kg <= 0:
        raise ValueError(f"invalid weight {weight_kg}: must be positive")
    bmi: float = weight_kg / (height_m ** 2)
    if bmi < 18.5:
        cls: str = "underweight"
        loading: float = 0.05
    else:
        if bmi < 25.0:
            cls = "normal"
            loading = 0.0
        else:
            if bmi < 30.0:
                cls = "overweight"
                loading = 0.10
            else:
                cls = "obese"
                loading = 0.25
    return bmi, cls, loading


def base_premium(age: int, term_years: int) -> tuple[float, float]:
    """(base, term multiplier) via match/case with guards.

    Returns (0.0, 0.0) when the age/term combo is not insurable.
    """
    base: float = 0.0
    mult: float = 0.0
    match (age, term_years):
        case (a, t) if 18 <= a <= 30 and t == 5:
            base, mult = 5000.0, 1.0
        case (a, t) if 18 <= a <= 30 and t == 10:
            base, mult = 5000.0, 1.8
        case (a, t) if 18 <= a <= 30 and t == 20:
            base, mult = 5000.0, 3.2
        case (a, t) if 31 <= a <= 45 and t == 5:
            base, mult = 7000.0, 1.0
        case (a, t) if 31 <= a <= 45 and t == 10:
            base, mult = 7000.0, 1.8
        case (a, t) if 31 <= a <= 45 and t == 20:
            base, mult = 7000.0, 3.2
        case (a, t) if 46 <= a <= 60 and t == 5:
            base, mult = 10000.0, 1.0
        case (a, t) if 46 <= a <= 60 and t == 10:
            base, mult = 10000.0, 1.8
        case (a, t) if 46 <= a <= 60 and t == 20:
            base, mult = 10000.0, 3.2
        case _:
            base, mult = 0.0, 0.0
    return base, mult


def final_premium(base: float, mult: float, bmi_loading: float,
                 smoker: bool) -> float:
    """Final premium.

    Precedence: comparisons (==) bind tightest in the smoker flag, then
    '*' and '+' (left to right), so
        base * mult * (1 + bmi_loading + (SMOKER_LOADING if smoker else 0))
    first resolves the conditional factor, then the parenthesised sum,
    then the multiplications left to right.
    """
    smoker_part: float = SMOKER_LOADING if smoker else 0.0
    factor: float = 1 + bmi_loading + smoker_part
    total: float = base * mult * factor
    eligible: bool = (base > 0) and (mult > 0) and (total > 0)
    if not eligible:
        raise ValueError("applicant not insurable for this age/term")
    return total


def parse_applicant(raw: dict) -> dict:
    """Convert raw (possibly string) fields; raise friendly errors."""
    try:
        name: str = str(raw["name"]).strip()
        if not name:
            raise ValueError("name is empty")
        age: int = int(str(raw["age"]).strip())
        weight: float = float(str(raw["weight_kg"]).strip())
        height: float = float(str(raw["height_m"]).strip())
        term: int = int(str(raw["term_years"]).strip())
    except KeyError as e:
        raise ValueError(f"missing field {e}") from e
    except ValueError as e:
        # What the interpreter does: int('abc') -> ValueError, int('')
        # -> ValueError, float('') -> ValueError. We add context.
        raise ValueError(f"type conversion failed: {e}") from e
    smoker_raw: str = str(raw.get("smoker", "no")).strip().lower()
    smoker: bool = smoker_raw in ("yes", "y", "true", "1", "smoker")
    return {"name": name, "age": age, "weight_kg": weight,
            "height_m": height, "term_years": term, "smoker": smoker}


def quote(raw: dict) -> dict:
    """Full quote pipeline for one raw applicant record."""
    p: dict = parse_applicant(raw)
    bmi: float
    cls: str
    loading: float
    bmi, cls, loading = bmi_and_loading(p["weight_kg"], p["height_m"])
    base: float
    mult: float
    base, mult = base_premium(p["age"], p["term_years"])
    if base == 0.0:
        return {"name": p["name"], "eligible": False,
                "reason": f"age {p['age']} / term {p['term_years']} not insurable",
                "bmi": bmi, "class": cls}
    total: float = final_premium(base, mult, loading, p["smoker"])
    return {"name": p["name"], "eligible": True, "bmi": bmi, "class": cls,
            "loading": loading, "base": base, "mult": mult,
            "smoker": p["smoker"], "total": total}


def main() -> None:
    """Driver: eight applicants, batch-validation loop, conversion demos."""
    applicants: list[dict] = [
        {"name": "Aarav", "age": "28", "weight_kg": "70", "height_m": "1.75", "term_years": "10", "smoker": "no"},
        {"name": "Diya", "age": "35", "weight_kg": "85", "height_m": "1.65", "term_years": "20", "smoker": "no"},
        {"name": "Kabir", "age": "50", "weight_kg": "95", "height_m": "1.70", "term_years": "10", "smoker": "yes"},
        {"name": "Meera", "age": "24", "weight_kg": "50", "height_m": "1.68", "term_years": "5", "smoker": "no"},
        {"name": "Arjun", "age": "42", "weight_kg": "110", "height_m": "1.75", "term_years": "20", "smoker": "yes"},
        {"name": "Anaya", "age": "65", "weight_kg": "68", "height_m": "1.60", "term_years": "10", "smoker": "no"},
        {"name": "Vikram", "age": "31", "weight_kg": "60", "height_m": "1.80", "term_years": "5", "smoker": "no"},
        {"name": "Ishita", "age": "29", "weight_kg": "55", "height_m": "1.62", "term_years": "20", "smoker": "no"},
    ]

    print(f"{'Name':<8} {'BMI':>6} {'Class':<12} {'Base':>8} {'xTerm':>6} {'Smoker':>7} {'Premium (Rs)':>13}")
    batch_ok: bool = True
    for raw in applicants:
        try:
            q: dict = quote(raw)
        except ValueError as e:
            print(f"{raw.get('name', '?'):<8} {'--':>6} {f'ERROR: {e}' :<12}")
            batch_ok = False
            break  # batch-validation mode: stop at first bad record
        if not q["eligible"]:
            print(f"{q['name']:<8} {q['bmi']:>6.2f} {q['class']:<12} {'--':>8} {'--':>6} {'--':>7} {'INELIGIBLE':>13} ({q['reason']})")
            batch_ok = False
            break  # batch-validation mode: stop at first ineligible record
        smk: str = "yes" if q["smoker"] else "no"
        print(f"{q['name']:<8} {q['bmi']:>6.2f} {q['class']:<12} {q['base']:>8.2f} {q['mult']:>6.1f} {smk:>7} {q['total']:>13.2f}")
    else:
        print("All eight applicants valid: batch complete.")

    if not batch_ok:
        print("Batch validation stopped early: fix the flagged record and re-run.")

    # Lenient per-applicant run (no break) so every quote is still shown.
    print("\nPer-applicant results (lenient mode):")
    for raw in applicants:
        try:
            q2: dict = quote(raw)
        except ValueError as e:
            print(f"  {raw.get('name', '?')}: ERROR -> {e}")
            continue
        if not q2["eligible"]:
            print(f"  {q2['name']}: INELIGIBLE -> {q2['reason']}")
        else:
            print(f"  {q2['name']}: BMI {q2['bmi']:.2f} ({q2['class']}), "
                  f"loading {q2['loading']:.0%}, smoker {q2['smoker']}, "
                  f"premium Rs {q2['total']:.2f}")

    # Type-conversion edge cases and interpreter behaviour.
    print("\nType-conversion edge cases:")
    demos: list[dict] = [
        {"name": "BadAge", "age": "twenty", "weight_kg": "70", "height_m": "1.75", "term_years": "10"},
        {"name": "EmptyWt", "age": "30", "weight_kg": "", "height_m": "1.75", "term_years": "10"},
        {"name": "", "age": "30", "weight_kg": "70", "height_m": "1.75", "term_years": "10"},
    ]
    for d in demos:
        try:
            quote(d)
            print(f"  {d}: unexpected success (BUG)")
        except ValueError as e:
            print(f"  name={d.get('name', '')!r} age={d.get('age')!r} "
                  f"weight={d.get('weight_kg')!r} -> ValueError: {e}")
    print("  interpreter notes: int('twenty') raises ValueError (invalid literal); "
          "int('')/float('') raise ValueError (empty string); "
          "missing keys raise KeyError, wrapped here as ValueError.")


if __name__ == "__main__":
    main()
