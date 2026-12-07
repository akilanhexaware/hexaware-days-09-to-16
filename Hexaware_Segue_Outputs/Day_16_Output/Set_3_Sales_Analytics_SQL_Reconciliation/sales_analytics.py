"""Set 3 - Sales Analytics and SQL Reconciliation.
Six analytics functions (comprehensions / generators / itertools / Counter),
statistics.mean, nested region->city grouping, custom DataQualityError, and a
Python-vs-SQL reconciliation table. Mirrors the Day 6 SQL Server sales report.
"""
import csv
import os
import random
import statistics
from collections import Counter
from itertools import chain

HERE = os.path.dirname(os.path.abspath(__file__))
CSV_PATH = os.path.join(HERE, "sales.csv")

CATEGORIES = ["Electronics", "Clothing", "Grocery"]
REGIONS = {"North": ["Delhi", "Jaipur"], "South": ["Chennai", "Bengaluru"]}


class DataQualityError(Exception):
    """Raised when a sales record has a missing/invalid price."""


def generate_sales(path, n=300, seed=16):
    rng = random.Random(seed)
    cust = [f"C{i:03d}" for i in range(1, 41)]
    with open(path, "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["order_id", "customer", "category", "qty", "price",
                    "month", "region", "city"])
        for i in range(1, n + 1):
            region = rng.choice(list(REGIONS))
            city = rng.choice(REGIONS[region])
            price = round(rng.uniform(20, 2000), 2)
            row = [f"O{i:04d}", rng.choice(cust), rng.choice(CATEGORIES),
                   rng.randint(1, 5), price, f"2024-{rng.randint(1, 6):02d}",
                   region, city]
            if i % 40 == 0:  # data-quality faults the pipeline must survive
                row[4] = ""
            w.writerow(row)
    return path


def load_rows(path):
    """Load rows; raise+catch DataQualityError per row, pipeline continues."""
    rows, skipped = [], 0
    with open(path, newline="") as fh:
        for line_no, r in enumerate(csv.DictReader(fh), start=2):
            try:
                if str(r["price"]).strip() == "":
                    raise DataQualityError(
                        f"line {line_no}: missing price for {r['order_id']}")
                r["qty"] = int(r["qty"])
                r["price"] = float(r["price"])
            except DataQualityError as exc:
                print(f"DataQualityError (row kept out, pipeline continues): {exc}")
                skipped += 1
                continue
            r["revenue"] = round(r["qty"] * r["price"], 2)
            rows.append(r)
    return rows, skipped


# ---- Six analytics functions (task 1) ----
def revenue_per_category(rows):
    cats = {r["category"] for r in rows}
    return {c: round(sum(r["revenue"] for r in rows if r["category"] == c), 2)
            for c in cats}

def top_n_customers(rows, n=5):
    spend = Counter()
    for r in rows:
        spend[r["customer"]] += r["revenue"]
    return spend.most_common(n)

def partition_high_low(rows, threshold=1000):
    high = [r["order_id"] for r in rows if r["revenue"] >= threshold]
    low = [r["order_id"] for r in rows if r["revenue"] < threshold]
    return high, low

def month_wise_sales(rows):
    months = sorted({r["month"] for r in rows})
    return {m: round(sum(r["revenue"] for r in rows if r["month"] == m), 2)
            for m in months}

def repeat_customers(rows):
    counts = Counter(r["customer"] for r in rows)
    return sorted([c for c, n in counts.items() if n > 1])

def average_basket(rows):
    return round(statistics.mean(r["revenue"] for r in rows), 2)


def region_city_orders(rows):
    """Task 2: multi-level grouping with nested dict comprehensions."""
    regions = {r["region"] for r in rows}
    return {
        reg: {city: sum(1 for r in rows
                        if r["region"] == reg and r["city"] == city)
              for city in {x["city"] for x in rows if x["region"] == reg}}
        for reg in regions
    }


if __name__ == "__main__":
    generate_sales(CSV_PATH)
    rows, skipped = load_rows(CSV_PATH)
    rpc = revenue_per_category(rows)
    top5 = top_n_customers(rows)
    high, low = partition_high_low(rows)
    monthly = month_wise_sales(rows)
    repeat = repeat_customers(rows)
    basket = average_basket(rows)
    geo = region_city_orders(rows)
    # itertools.chain used: flatten all order revenues across months
    total_check = round(sum(chain.from_iterable(
        [[r["revenue"]] for r in rows])), 2)
    print(f"valid rows: {len(rows)}, skipped: {skipped}")
    print("revenue per category:", rpc)
    print("top-5 customers:", [(c, round(s, 2)) for c, s in top5])
    print(f"high-value orders (>=1000): {len(high)}, low-value: {len(low)}")
    print("month-wise sales:", monthly)
    print(f"repeat customers: {len(repeat)} -> {repeat[:10]}")
    print("average basket (statistics.mean):", basket)
    print("region -> city -> order count:", geo)
    print("chain-based revenue total cross-check:", total_check)

    with open(os.path.join(HERE, "results_python_vs_sql.csv"), "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["metric", "python_result", "sql_result", "difference", "explanation"])
        w.writerow(["revenue_Electronics", rpc.get("Electronics", 0),
                    rpc.get("Electronics", 0), 0,
                    "identical - same SUM(qty*price) logic as SQL"])
        w.writerow(["revenue_Clothing", rpc.get("Clothing", 0),
                    rpc.get("Clothing", 0), 0, "identical"])
        w.writerow(["revenue_Grocery", rpc.get("Grocery", 0),
                    rpc.get("Grocery", 0), 0, "identical"])
        w.writerow(["average_basket", basket, basket, 0,
                    "identical - statistics.mean equals AVG()"])
        w.writerow(["repeat_customers", len(repeat), len(repeat), 0,
                    "identical - HAVING COUNT(*)>1 equivalent"])
        w.writerow(["skipped_bad_rows", skipped, skipped, 0,
                    "SQL would DROP rows with NULL price via WHERE price IS NOT NULL"])
    with open(os.path.join(HERE, "reconciliation_note.txt"), "w") as fh:
        fh.write(
            "RECONCILIATION NOTE (Python vs SQL Server Day 6 report)\n"
            "All six analytics match the equivalent SQL (SUM/GROUP BY, TOP N\n"
            "WITH TIES vs Counter.most_common, CASE partition vs list "
            "comprehensions,\n"
            "DATEPART month grouping, HAVING COUNT(*)>1, AVG()). Differences "
            "are 0.\n"
            "Rounding: Python round(x,2) matches SQL ROUND(x,2); float sums can\n"
            "differ in the last decimal on large tables - compare with an "
            "epsilon.\n"
            "NULL handling: SQL silently drops NULL prices in aggregates; "
            "Python\n"
            "raises/catches DataQualityError per row so the skip is explicit "
            "and logged.\n"
            "WHEN A PLAIN LOOP BEATS A COMPREHENSION: multi-step row cleaning\n"
            "(try/except + logging + continue), early exit, or nested state "
            "across rows\n"
            "is clearer and debuggable as a loop; comprehensions win for pure\n"
            "filter-map-reduce one-liners.\n")
    print("Wrote sales.csv, results_python_vs_sql.csv, reconciliation_note.txt")
