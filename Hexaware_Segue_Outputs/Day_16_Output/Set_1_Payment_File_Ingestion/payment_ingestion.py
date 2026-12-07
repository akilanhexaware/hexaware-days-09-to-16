"""Set 1 - Payment File Ingestion.
Reads a 200-row daily settlement CSV; bad rows are reported, never crash the job.
Demonstrates: exception hierarchy, raise...from chaining, context managers,
except-block ordering, anti-pattern fixes, comprehensions + Counter.
"""
import csv
import random
from collections import Counter
from contextlib import contextmanager


# ---------- 1. Custom exception hierarchy ----------
class PaymentError(Exception):
    """Base of the payment exception hierarchy."""


class ValidationError(PaymentError):
    """Row-level validation failure (bad / missing field)."""


class ReconciliationError(PaymentError):
    """Batch-level failure (totals do not reconcile)."""


class InvalidAmountError(ValidationError):
    """Amount field is not a positive number."""


# ---------- 2. Context managers ----------
class AuditLog:
    """Custom class-based context manager guaranteeing the audit log closes."""

    def __init__(self, path):
        self.path = path

    def __enter__(self):
        self.fh = open(self.path, "w")
        self.fh.write("AUDIT LOG - settlement run\n")
        return self.fh

    def __exit__(self, exc_type, exc, tb):
        self.fh.write("AUDIT LOG - closed\n")
        self.fh.close()
        return False  # never suppress exceptions


@contextmanager
def audit_log_cm(path):
    """Equivalent contextlib-based manager (used for the error summary)."""
    fh = open(path, "w")
    try:
        yield fh
    finally:
        fh.close()


# ---------- Sample data generation (200 rows, deterministic) ----------
MODES = ["UPI", "NEFT", "CARD", "RTGS"]
STATUSES = ["SETTLED", "PENDING"]


def generate_settlement_csv(path, n=200, seed=16):
    rng = random.Random(seed)
    with open(path, "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["txn_id", "mode", "amount", "status"])
        for i in range(1, n + 1):
            mode = rng.choice(MODES)
            amount = round(rng.uniform(100, 50000), 2)
            status = rng.choice(STATUSES)
            row = [f"TXN{i:04d}", mode, amount, status]
            # Inject deterministic bad rows covering every error type:
            if i % 25 == 0:      # non-numeric amount -> ValueError -> InvalidAmountError
                row[2] = "NOT_A_NUMBER"
            elif i % 33 == 0:    # negative amount -> InvalidAmountError
                row[2] = -abs(float(amount))
            elif i % 40 == 0:    # missing column -> KeyError
                row = [f"TXN{i:04d}", mode]  # only 2 cols
            elif i % 50 == 0:    # missing amount key via empty string
                row[2] = ""
            w.writerow(row)
    return path


# ---------- Row parsing with exception chaining ----------
def parse_row(row, line_no):
    """Validate one CSV row. Chains original cause with `raise ... from ...`."""
    try:
        txn_id = row["txn_id"]
        mode = row["mode"]
        raw_amount = row["amount"]  # KeyError if column missing
        if raw_amount is None or str(raw_amount).strip() == "":
            raise KeyError("amount")
        amount = float(raw_amount)  # ValueError if not numeric
    except KeyError as exc:
        raise ValidationError(f"line {line_no}: missing field {exc}") from exc
    except ValueError as exc:
        raise InvalidAmountError(
            f"line {line_no}: bad amount {row.get('amount')!r}"
        ) from exc
    if amount <= 0:
        raise InvalidAmountError(f"line {line_no}: non-positive amount {amount}")
    if mode not in MODES:
        raise ValidationError(f"line {line_no}: unknown mode {mode!r}")
    return {"txn_id": txn_id, "mode": mode, "amount": amount,
            "status": row.get("status", "SETTLED")}


# ---------- Anti-patterns: BEFORE (broken) vs AFTER (fixed) ----------
def antipattern_demo():
    print("\n--- Anti-pattern fixes ---")
    print("BEFORE (bad):  try:\n                 risky()\n             except:  # bare except - catches "
          "KeyboardInterrupt/SystemExit too\n                 pass   # swallows the error silently")
    print("AFTER (fixed): specific except blocks + logging + re-raise when needed.")
    # AFTER: fixed version actually executed
    try:
        float("bad-amount")
    except ValueError as exc:  # specific, not bare
        print(f"FIXED: caught ValueError and logged it: {exc}")  # logged, not swallowed


# ---------- Main ingestion ----------
def ingest(csv_path, valid_out, summary_path, audit_path):
    valid, failures = [], []
    # Custom class manager guarantees the audit log is closed (task 2).
    with AuditLog(audit_path) as audit:
        with open(csv_path, newline="") as fh:
            for line_no, row in enumerate(csv.DictReader(fh), start=2):
                # Correct except order: most specific first (task 3).
                try:
                    rec = parse_row(row, line_no)
                except InvalidAmountError as exc:
                    failures.append(("InvalidAmountError", str(exc)))
                    audit.write(f"REJECT {exc}\n")
                except ValidationError as exc:
                    failures.append(("ValidationError", str(exc)))
                    audit.write(f"REJECT {exc}\n")
                except PaymentError as exc:  # broader base class LAST
                    failures.append(("PaymentError", str(exc)))
                    audit.write(f"REJECT {exc}\n")
                else:
                    valid.append(rec)
        # Batch reconciliation check -> ReconciliationError demo
        try:
            total = sum(r["amount"] for r in valid)
            if total <= 0:
                raise ReconciliationError("batch total is non-positive")
        except ReconciliationError as exc:
            print(f"Reconciliation failed: {exc}")
        finally:
            audit.write(f"ACCEPTED={len(valid)} REJECTED={len(failures)}\n")

    # Task 5: comprehensions + Counter reporting
    fail_counts = Counter(kind for kind, _ in failures)
    totals_by_mode = {m: round(sum(r["amount"] for r in valid if r["mode"] == m), 2)
                      for m in MODES}

    with audit_log_cm(summary_path) as fh:  # contextlib manager for summary
        fh.write("ERROR SUMMARY REPORT\n")
        fh.write(f"total rows: {len(valid) + len(failures)}\n")
        fh.write(f"accepted: {len(valid)}, rejected: {len(failures)}\n")
        fh.write("failures per error type:\n")
        for kind, count in fail_counts.most_common():
            fh.write(f"  {kind}: {count}\n")
        fh.write("total amount per payment mode:\n")
        for mode, total in totals_by_mode.items():
            fh.write(f"  {mode}: {total:.2f}\n")
        fh.write("sample rejected rows:\n")
        for kind, msg in failures[:10]:
            fh.write(f"  [{kind}] {msg}\n")

    with open(valid_out, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=["txn_id", "mode", "amount", "status"])
        w.writeheader()
        w.writerows(valid)
    return valid, failures, fail_counts, totals_by_mode


if __name__ == "__main__":
    import os
    here = os.path.dirname(os.path.abspath(__file__))
    csv_path = os.path.join(here, "settlements.csv")
    generate_settlement_csv(csv_path)
    valid, failures, fail_counts, totals = ingest(
        csv_path,
        os.path.join(here, "valid_payments.csv"),
        os.path.join(here, "error_summary.txt"),
        os.path.join(here, "audit.log"),
    )
    print(f"rows accepted: {len(valid)}, rejected: {len(failures)}")
    print("failures per error type:", dict(fail_counts))
    print("total amount per mode:", totals)
    antipattern_demo()
    print("Wrote settlements.csv, valid_payments.csv, error_summary.txt, audit.log")
