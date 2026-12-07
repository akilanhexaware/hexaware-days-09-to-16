"""Set 2 - Server Log Analytics.
Lazy generator + itertools + defaultdict + functools.reduce over app logs.
Malformed lines are skipped inside the pipeline without stopping it.
Log format:  YYYY-MM-DD HH:00:00 LEVEL service response_ms message
"""
import os
import random
import timeit
from collections import defaultdict
from functools import reduce
from itertools import chain, groupby, islice

HERE = os.path.dirname(os.path.abspath(__file__))
LOG_PATH = os.path.join(HERE, "app.log")

SERVICES = ["auth", "orders", "payments", "search"]
LEVELS = ["INFO", "INFO", "INFO", "INFO", "WARN", "ERROR"]


def generate_log(path, n=5000, seed=16):
    rng = random.Random(seed)
    with open(path, "w") as fh:
        for i in range(n):
            hour = rng.randint(0, 23)
            svc = rng.choice(SERVICES)
            lvl = rng.choice(LEVELS)
            ms = rng.randint(5, 2500)
            fh.write(f"2024-05-01 {hour:02d}:{(i % 60):02d}:{(i % 60):02d} "
                     f"{lvl} {svc} {ms} request_id={i}\n")
            if i % 200 == 0:  # malformed lines the pipeline must survive
                fh.write("THIS LINE IS MALFORMED\n")
    return path


def parse_line(line):
    """Parse one log line; raise ValueError on malformed lines."""
    parts = line.split()
    if len(parts) < 6:
        raise ValueError(f"malformed line: {line.strip()!r}")
    hour = parts[1].split(":")[0]
    level, service, ms = parts[2], parts[3], int(parts[4])
    return {"hour": hour, "level": level, "service": service, "ms": ms}


def stream_records(path):
    """Task 1: lazy generator - reads the file line by line, skips bad lines."""
    with open(path) as fh:
        for line in fh:
            if not line.strip():
                continue
            try:
                yield parse_line(line)
            except ValueError:
                continue  # malformed line handled inside the pipeline


def errors_per_hour(path):
    """Task 2: groupby (on sorted data) -> error counts per hour."""
    errors = sorted(
        (r for r in stream_records(path) if r["level"] == "ERROR"),
        key=lambda r: r["hour"],
    )
    return {h: len(list(g)) for h, g in groupby(errors, key=lambda r: r["hour"])}


def first_n_errors(path, n=10):
    """Task 2: islice -> first N errors without consuming the whole stream."""
    return list(islice((r for r in stream_records(path)
                        if r["level"] == "ERROR"), n))


def group_by_service(path):
    """Task 3: defaultdict(list) grouping + dict comprehension averages."""
    by_svc = defaultdict(list)
    for r in stream_records(path):
        if r["level"] == "ERROR":
            by_svc[r["service"]].append(r)
    avg_ms = {svc: round(sum(r["ms"] for r in recs) / len(recs), 2)
              for svc, recs in by_svc.items()}
    return by_svc, avg_ms


def max_response_reduce(path):
    """Task 4: functools.reduce max vs built-in max."""
    gen1 = (r["ms"] for r in stream_records(path))
    via_reduce = reduce(lambda a, b: a if a > b else b, gen1)
    gen2 = (r["ms"] for r in stream_records(path))
    via_max = max(gen2)
    return via_reduce, via_max


def compare_styles(path, n=100_000):
    """Task 5: comprehension vs explicit loop on 100k lines (readability+memory)."""
    big = os.path.join(HERE, "app_big.log")
    generate_log(big, n=n)
    t_comp = timeit.timeit(
        lambda: sum(1 for _ in (r for r in stream_records(big)
                                if r["level"] == "ERROR")),
        number=1)
    def loop():
        count = 0
        for r in stream_records(big):
            if r["level"] == "ERROR":
                count += 1
        return count
    t_loop = timeit.timeit(loop, number=1)
    os.remove(big)
    return t_comp, t_loop


if __name__ == "__main__":
    generate_log(LOG_PATH)
    print("--- error counts per hour (itertools.groupby) ---")
    for h, c in sorted(errors_per_hour(LOG_PATH).items()):
        print(f"hour {h}: {c} errors")
    print("--- first 10 errors (itertools.islice) ---")
    for r in first_n_errors(LOG_PATH, 10):
        print(r)
    by_svc, avg = group_by_service(LOG_PATH)
    # itertools.chain: flatten error records across all services
    all_errors = list(chain.from_iterable(by_svc.values()))
    print(f"--- errors by service (defaultdict): "
          f"{ {k: len(v) for k, v in by_svc.items()} } (total {len(all_errors)})")
    print("--- avg response ms per service (dict comprehension) ---")
    print(avg)
    vr, vm = max_response_reduce(LOG_PATH)
    print(f"max response via functools.reduce: {vr}, via built-in max: {vm}, "
          f"match={vr == vm}")
    tc, tl = compare_styles(LOG_PATH)
    print(f"100k-line timing: comprehension {tc:.3f}s vs loop {tl:.3f}s")
    with open(os.path.join(HERE, "comparison_note.txt"), "w") as fh:
        fh.write(
            "COMPREHENSION vs EXPLICIT LOOP (100,000 lines)\n"
            f"comprehension/generator time: {tc:.3f}s\n"
            f"explicit loop time: {tl:.3f}s\n"
            "Readability: the comprehension/generator version states the intent "
            "(filter ERROR, count) in one expression; the loop needs manual "
            "counter handling.\n"
            "Memory: both are O(1) extra here because the generator yields "
            "lazily; a list comprehension would instead be O(n) - prefer a "
            "generator expression for large files.\n"
            "Verdict: use generator/comprehension for simple filter-map-reduce; "
            "use an explicit loop when per-row error handling, logging or "
            "early exit logic gets complex.\n")
    print("Wrote app.log and comparison_note.txt")
