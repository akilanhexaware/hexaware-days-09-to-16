"""Set 2 - Bank Transfer Service with Concurrency.

Covers: (1) race condition on shared balance + Lock fix, (2) GIL timed
experiment ThreadPoolExecutor vs ProcessPoolExecutor (I/O-bound vs CPU-bound),
(3) TransferService with pyodbc transaction (debit/credit/commit/rollback),
(4) stored-procedure call with OUTPUT status, (5) queue.Queue producer/worker.

sqlite3 (stdlib) simulates the DB so the script runs anywhere; the pyodbc
call shapes match schema.sql's usp_TransferFunds exactly.
"""
import queue
import sqlite3
import sys
import threading
import time
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor

DB = "/tmp/day17_bank.db"
ERRORS = {0: "ok", 1: "bad amount", 2: "account missing",
          3: "insufficient funds"}


def connect():
    conn = sqlite3.connect(DB, check_same_thread=False, timeout=30.0)
    conn.execute("PRAGMA journal_mode=WAL")
    return conn


def init_db():
    conn = connect()
    conn.executescript("""DROP TABLE IF EXISTS Transfers;
    DROP TABLE IF EXISTS Accounts;
    CREATE TABLE Accounts(account_id INTEGER PRIMARY KEY, holder TEXT NOT NULL,
        balance REAL NOT NULL CHECK(balance>=0));
    CREATE TABLE Transfers(transfer_id INTEGER PRIMARY KEY,
        from_acct INTEGER NOT NULL, to_acct INTEGER NOT NULL,
        amount REAL NOT NULL CHECK(amount>0), status TEXT DEFAULT 'POSTED');""")
    conn.executemany("INSERT INTO Accounts(holder,balance) VALUES (?,?)",
                     [("Asha", 10000.0), ("Ravi", 5000.0)])
    conn.commit()
    conn.close()


# ------------------------------------------------ task 1: race + lock
def demo_race():
    print("--- Task 1: race condition, then Lock fix ---")
    balance = {"value": 1000}
    N_THREADS, N_OPS = 10, 200

    def unsafe():
        for _ in range(N_OPS):
            tmp = balance["value"]      # read ...
            time.sleep(0)               # ... force a context switch ...
            balance["value"] = tmp + 1  # ... lost update

    threads = [threading.Thread(target=unsafe) for _ in range(N_THREADS)]
    [t.start() for t in threads]
    [t.join() for t in threads]
    print(f"no lock: {balance['value']} (expected {1000 + N_THREADS * N_OPS};"
          " lost updates = race condition)")

    balance["value"] = 1000
    lock = threading.Lock()

    def safe():
        for _ in range(N_OPS):
            with lock:
                balance["value"] += 1

    threads = [threading.Thread(target=safe) for _ in range(N_THREADS)]
    [t.start() for t in threads]
    [t.join() for t in threads]
    expected = 1000 + N_THREADS * N_OPS
    print(f"with Lock: {balance['value']} (expected {expected})")
    assert balance["value"] == expected, "Lock fix failed"


# --------------------------------------- task 2: GIL timed experiment
def cpu_work(n):
    x = 0
    for i in range(n):
        x += i * i
    return x


def io_work(_):
    time.sleep(0.05)
    return 1


def demo_gil():
    print("--- Task 2: GIL - threads help I/O-bound, not CPU-bound ---")
    t0 = time.perf_counter()
    with ThreadPoolExecutor(max_workers=4) as p:
        list(p.map(io_work, range(16)))
    t_io_threads = time.perf_counter() - t0

    N = 2_000_000
    t0 = time.perf_counter()
    with ThreadPoolExecutor(max_workers=4) as p:
        list(p.map(cpu_work, [N] * 8))
    t_cpu_threads = time.perf_counter() - t0

    t0 = time.perf_counter()
    with ProcessPoolExecutor(max_workers=4) as p:
        list(p.map(cpu_work, [N] * 8))
    t_cpu_procs = time.perf_counter() - t0

    print(f"I/O-bound 16x50ms sleeps, threads: {t_io_threads:.2f}s "
          "(~0.2s: waits overlap)")
    print(f"CPU-bound threads:   {t_cpu_threads:.2f}s (GIL serialises them)")
    print(f"CPU-bound processes: {t_cpu_procs:.2f}s "
          "(each process has its own GIL)")
    print("Conclusion: threads suit I/O-bound work (waiting releases the GIL);"
          " CPU-bound work in CPython needs processes to scale.")


# ------------------------------------------- tasks 3+4: transfer service
class TransferError(Exception):
    def __init__(self, code):
        super().__init__(f"transfer failed: {ERRORS.get(code, code)}")
        self.code = code


def usp_transfer_funds(conn, from_acct, to_acct, amount):
    """Python mirror of usp_TransferFunds; returns OUTPUT @status int."""
    if not isinstance(amount, (int, float)) or amount <= 0:
        return 1
    if from_acct == to_acct:
        return 1
    cur = conn.cursor()
    cur.execute("SELECT 1 FROM Accounts WHERE account_id=?", (from_acct,))
    if cur.fetchone() is None:
        return 2
    cur.execute("SELECT 1 FROM Accounts WHERE account_id=?", (to_acct,))
    if cur.fetchone() is None:
        return 2
    cur.execute("UPDATE Accounts SET balance=balance-? WHERE account_id=?"
                " AND balance>=?", (amount, from_acct, amount))
    if cur.rowcount == 0:
        return 3
    cur.execute("UPDATE Accounts SET balance=balance+? WHERE account_id=?",
                (amount, to_acct))
    cur.execute("INSERT INTO Transfers(from_acct,to_acct,amount)"
                " VALUES (?,?,?)", (from_acct, to_acct, amount))
    return 0


class TransferService:
    """pyodbc-style service: begin txn, debit, credit, commit/rollback."""

    def transfer(self, from_acct, to_acct, amount):
        for name, v in (("from_acct", from_acct), ("to_acct", to_acct)):
            if not isinstance(v, int) or v <= 0:
                raise ValueError(f"{name} must be a positive int")
        if not isinstance(amount, (int, float)) or amount <= 0:
            raise ValueError("amount must be positive")
        conn = connect()  # one dedicated connection per call/thread
        try:
            conn.execute("BEGIN")
            # Production pyodbc shape:
            #   status = cursor.execute("{CALL usp_TransferFunds(?,?,?,?)}",
            #                           (from_acct, to_acct, amount, 0)).fetchval()
            status = usp_transfer_funds(conn, from_acct, to_acct, amount)
            if status != 0:
                conn.rollback()
                raise TransferError(status)
            conn.commit()
        except Exception:
            try:
                conn.rollback()
            except Exception:
                pass
            raise
        finally:
            conn.close()

    def balances(self):
        conn = connect()
        rows = conn.execute(
            "SELECT account_id,holder,balance FROM Accounts ORDER BY 1"
        ).fetchall()
        conn.close()
        return [(r[0], r[1], r[2]) for r in rows]


def demo_transfer_rollback(svc):
    print("--- Tasks 3+4: transaction + OUTPUT status + rollback ---")
    svc.transfer(1, 2, 1000.0)
    print(f"after Rs.1000 Asha->Ravi: {svc.balances()}")
    try:
        svc.transfer(2, 1, 1_000_000.0)  # Ravi cannot cover -> status 3
    except TransferError as exc:
        print(f"rollback OK (code={exc.code}: {exc})")
    print(f"after failed transfer:  {svc.balances()}")
    assert svc.balances() == [(1, "Asha", 9000.0), (2, "Ravi", 6000.0)]
    try:
        svc.transfer(1, 2, -50)
    except ValueError as exc:
        print(f"validation OK: {exc}")


# ------------------------------------------------- task 5: queue
def demo_queue(svc):
    print("--- Task 5: queue.Queue producers -> DB worker ---")
    work, done = queue.Queue(), queue.Queue()

    def worker():
        while True:
            item = work.get()
            if item is None:  # sentinel: shut down
                work.task_done()
                break
            try:
                svc.transfer(*item)
                done.put(("ok", item))
            except Exception as exc:  # noqa: BLE001
                done.put(("fail", item, str(exc)))
            finally:
                work.task_done()

    def producer(start):
        for i in range(10):
            work.put((1, 2, 10.0))  # Asha -> Ravi Rs.10
        _ = start  # per-producer tag unused; kept for clarity

    wt = threading.Thread(target=worker, daemon=True)
    wt.start()
    with ThreadPoolExecutor(max_workers=2) as pool:
        list(pool.map(producer, (0, 1)))
    work.put(None)  # stop sentinel after producers finish
    work.join()
    wt.join()
    oks = fails = 0
    while not done.empty():
        r = done.get()
        oks += r[0] == "ok"
        fails += r[0] == "fail"
    print(f"20 queued transfers: {oks} ok, {fails} failed; "
          f"balances={svc.balances()}")


def main():
    init_db()
    svc = TransferService()
    demo_race()
    demo_gil()
    init_db()  # reset balances after demos that do not touch the DB
    demo_transfer_rollback(svc)
    init_db()
    demo_queue(svc)
    print("SET 2 DONE")


if __name__ == "__main__":
    sys.exit(main())
