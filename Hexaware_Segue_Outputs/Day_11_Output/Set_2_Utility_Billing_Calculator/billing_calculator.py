"""Set 2 - Utility Billing Calculator (Day 11: Intro + Control Statements).

Covers: if-elif slab logic, match/case categories, operator precedence,
for + while loops, f-string format specifiers, invalid-input handling.
"""

SLAB_RATES: list[tuple[int, float]] = [
    (100, 1.50),   # first 100 units
    (200, 2.50),   # next 100 units (101-200)
    (400, 4.00),   # next 200 units (201-400)
]
ABOVE_400_RATE: float = 6.00
LATE_SURCHARGE_PCT: float = 0.05
ONLINE_REBATE_PCT: float = 0.02


def slab_energy_charge(units: float) -> float:
    """Energy charge from four slabs using if-elif logic."""
    charge: float = 0.0
    remaining: float = units
    prev_limit: int = 0
    for limit, rate in SLAB_RATES:
        slab_units: float = min(remaining, limit - prev_limit)
        if slab_units <= 0:
            break
        charge += slab_units * rate
        remaining -= slab_units
        prev_limit = limit
    else:
        pass  # all slab limits consumed exactly; nothing extra to do
    if remaining > 0:  # consumption above 400 units
        charge += remaining * ABOVE_400_RATE
    return charge


def fixed_charge(category: str) -> float:
    """Fixed charge per consumer category via match/case."""
    cat: str = category.strip().lower()
    fee: float = 0.0
    match cat:
        case "domestic":
            fee = 50.0
        case "commercial":
            fee = 150.0
        case "industrial":
            fee = 300.0
        case _:
            raise ValueError(f"unknown consumer category: {category!r}")
    return fee


def compute_bill(units: float, category: str, late: bool = False,
                 online: bool = False) -> dict:
    """Full bill: energy + fixed, then surcharge / rebate.

    Precedence note: in
        total = energy + fixed + energy * LATE if late ...
    '+' binds tighter than the conditional expression but looser than
    '*', so the surcharge term (energy * 0.05) is evaluated first and
    only added when 'late' is True. Parentheses below make it explicit.
    """
    if units < 0:
        raise ValueError(f"invalid reading: {units} units cannot be negative")
    energy: float = slab_energy_charge(units)
    fixed: float = fixed_charge(category)
    subtotal: float = energy + fixed
    surcharge: float = (subtotal * LATE_SURCHARGE_PCT) if late else 0.0
    rebate: float = (subtotal * ONLINE_REBATE_PCT) if online else 0.0
    total: float = subtotal + surcharge - rebate
    return {
        "units": units, "category": category.strip().lower(),
        "energy": energy, "fixed": fixed, "subtotal": subtotal,
        "surcharge": surcharge, "rebate": rebate, "total": total,
    }


def print_bill(b: dict) -> None:
    """Pretty bill using f-string alignment + two-decimal formatting."""
    print(f"{'Item':<12} {'Amount (Rs)':>12}")
    print(f"{'-' * 12:<12} {'-' * 12:>12}")
    print(f"{'Units':<12} {b['units']:>12.2f}")
    print(f"{'Energy':<12} {b['energy']:>12.2f}")
    print(f"{'Fixed':<12} {b['fixed']:>12.2f}")
    print(f"{'Subtotal':<12} {b['subtotal']:>12.2f}")
    print(f"{'Surcharge':<12} {b['surcharge']:>12.2f}")
    print(f"{'Rebate':<12} {-b['rebate']:>12.2f}")
    print(f"{'TOTAL':<12} {b['total']:>12.2f}")


def monthly_statement(monthly_units: list[float], category: str) -> None:
    """12-month statement with a for loop."""
    print(f"\n12-month statement ({category}):")
    print(f"{'Month':<8} {'Units':>8} {'Total (Rs)':>12}")
    grand: float = 0.0
    for i, u in enumerate(monthly_units, start=1):
        month: str = f"M{i:02d}"
        try:
            b: dict = compute_bill(u, category)
        except ValueError as e:
            print(f"{month:<8} {u:>8.1f} {'INVALID':>12} ({e})")
            continue
        grand += b["total"]
        print(f"{month:<8} {u:>8.1f} {b['total']:>12.2f}")
    print(f"{'TOTAL':<8} {'':>8} {grand:>12.2f}")


def reading_session(simulated: list[str], category: str) -> None:
    """While-loop readings until 'q'; handles invalid entries."""
    print(f"\nReading session (type 'q' to quit):")
    idx: int = 0
    while True:
        raw: str = simulated[idx] if idx < len(simulated) else "q"
        idx += 1
        print(f"  enter reading (or 'q'): {raw}")
        if raw.strip().lower() == "q":
            print(f"  session closed after {idx - 1} input(s).")
            break
        try:
            units: float = float(raw)
        except ValueError:
            print(f"  rejected {raw!r}: not a number, try again.")
            continue
        try:
            b: dict = compute_bill(units, category)
        except ValueError as e:
            print(f"  rejected: {e}.")
            continue
        print(f"  {units:.1f} units -> Rs {b['total']:.2f}")


def main() -> None:
    """Driver: sample bills, boundary values, statement, session."""
    print("Sample bill: 250 units, domestic, online payment")
    b: dict = compute_bill(250, "domestic", online=True)
    print_bill(b)

    print("\nBoundary test values (domestic, no surcharge/rebate):")
    print(f"{'Units':>8} {'Total (Rs)':>12}")
    boundaries: list[float] = [100, 101, 200, 201, 400, 401]
    for u in boundaries:
        r: dict = compute_bill(u, "domestic")
        print(f"{u:>8.0f} {r['total']:>12.2f}")

    print("\nCategory check (250 units each):")
    for cat in ["domestic", "commercial", "industrial"]:
        r2: dict = compute_bill(250, cat)
        print(f"  {cat:<10} -> Rs {r2['total']:.2f} "
              f"(energy {r2['energy']:.2f} + fixed {r2['fixed']:.2f})")
    try:
        compute_bill(100, "agricultural")
    except ValueError as e:
        print(f"  invalid category demo -> {e}")

    print("\nLate + online combined (250 units, commercial):")
    r3: dict = compute_bill(250, "commercial", late=True, online=True)
    print_bill(r3)

    monthly_statement(
        [120, 98, 150, 210, 320, 410, 180, 95, 260, 305, 140, 175],
        "domestic",
    )
    reading_session(["120", "-5", "abc", "250", "q"], "domestic")


if __name__ == "__main__":
    main()
