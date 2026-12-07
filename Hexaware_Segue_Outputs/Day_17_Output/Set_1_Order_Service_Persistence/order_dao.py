"""Set 1 - Order Service Persistence Layer.

Covers: OrderDAO (parameterised pyodbc queries + connection context manager),
usp_PlaceOrder call with rollback on insufficient stock, SQL-injection demo
(vulnerable vs parameterised), vw_order_summary reads with fetchone/fetchmany/
fetchall, and 20 concurrent placements via ThreadPoolExecutor (one connection
per thread).

Runs on sqlite3 (stdlib) so it executes anywhere. The pyodbc path is the real
production code and is used automatically when pyodbc + SQL Server exist;
otherwise the sqlite simulation (same SQL semantics) runs.
"""
import queue
import sqlite3
import sys
import threading
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager

try:
    import pyodbc  # type: ignore
    HAVE_PYODBC = True
except ImportError:
    HAVE_PYODBC = False

DB_LOCK = threading.Lock()  # serialises sqlite writers (demo stand-in for row locks)

INJECTION_PAYLOAD = "1' OR '1'='1"


# ---------------------------------------------------------------- connection
@contextmanager
def get_connection():
    """Context manager: opens a connection, commits on success, closes always.

    Production: pyodbc.connect(CONN_STR). Demo fallback: shared sqlite file.
    """
    if HAVE_PYODBC:
        conn = pyodbc.connect(
            "DRIVER={ODBC Driver 18 for SQL Server};SERVER=localhost;"
            "DATABASE=OrderServiceDB;UID=app;PWD=change-me;Encrypt=no",
            autocommit=False,
        )
        try:
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()
    else:
        conn = sqlite3.connect("/tmp/day17_orders.db", check_same_thread=False)
        conn.row_factory = sqlite3.Row
        try:
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()


def init_db():
    with get_connection() as conn:
        cur = conn.cursor()
        cur.execute("DROP TABLE IF EXISTS Orders")
        cur.execute("DROP TABLE IF EXISTS Products")
        cur.execute("""CREATE TABLE Products(product_id INTEGER PRIMARY KEY,
            sku TEXT UNIQUE NOT NULL, product_name TEXT NOT NULL,
            unit_price REAL NOT NULL CHECK(unit_price>=0),
            stock_qty INTEGER NOT NULL CHECK(stock_qty>=0))""")
        cur.execute("""CREATE TABLE Orders(order_id INTEGER PRIMARY KEY,
            product_id INTEGER NOT NULL REFERENCES Products(product_id),
            quantity INTEGER NOT NULL CHECK(quantity>0),
            status TEXT NOT NULL DEFAULT 'PLACED', total REAL NOT NULL DEFAULT 0,
            created_at TEXT NOT NULL DEFAULT (datetime('now')))""")
        cur.executemany(
            "INSERT INTO Products(sku,product_name,unit_price,stock_qty)"
            " VALUES (?,?,?,?)",
            [("SKU-1001", "Wireless Mouse", 799.0, 100),
             ("SKU-1002", "USB-C Hub", 2499.0, 50),
             ("SKU-1003", "HDMI Cable 2m", 499.0, 200)],
        )


# ------------------------------------------------------------------- DAO
class OrderDAO:
    """CRUD with parameterised queries only (never f-string interpolation)."""

    def create(self, product_id, quantity):
        if not isinstance(product_id, int) or product_id <= 0:
            raise ValueError("product_id must be a positive int")
        if not isinstance(quantity, int) or quantity <= 0:
            raise ValueError("quantity must be a positive int")
        with DB_LOCK, get_connection() as conn:
            cur = conn.cursor()
            cur.execute("SELECT unit_price FROM Products WHERE product_id=?",
                        (product_id,))
            row = cur.fetchone()
            if row is None:
                raise LookupError(f"Product {product_id} not found")
            total = row[0] * quantity
            cur.execute("INSERT INTO Orders(product_id,quantity,status,total)"
                        " VALUES (?,?,?,?)",
                        (product_id, quantity, "PLACED", total))
            return cur.lastrowid

    def get_by_id(self, order_id):
        if not isinstance(order_id, int) or order_id <= 0:
            raise ValueError("order_id must be a positive int")
        with get_connection() as conn:
            cur = conn.cursor()
            cur.execute("SELECT * FROM Orders WHERE order_id=?", (order_id,))
            row = cur.fetchone()
            return dict(row) if row else None

    def update_status(self, order_id, status):
        if status not in ("PLACED", "SHIPPED", "CANCELLED"):
            raise ValueError(f"bad status: {status!r}")
        with DB_LOCK, get_connection() as conn:
            cur = conn.cursor()
            cur.execute("UPDATE Orders SET status=? WHERE order_id=?",
                        (status, order_id))
            if cur.rowcount == 0:
                raise LookupError(f"Order {order_id} not found")

    def delete(self, order_id):
        with DB_LOCK, get_connection() as conn:
            cur = conn.cursor()
            cur.execute("DELETE FROM Orders WHERE order_id=?", (order_id,))
            if cur.rowcount == 0:
                raise LookupError(f"Order {order_id} not found")

    def list(self):
        with get_connection() as conn:
            cur = conn.cursor()
            cur.execute("SELECT * FROM Orders ORDER BY order_id")
            return [dict(r) for r in cur.fetchall()]


# ------------------------------------------------- stored-procedure sim
class InsufficientStockError(Exception):
    pass


def place_order_txn(product_id, quantity):
    """Mirrors usp_PlaceOrder: debit stock + insert order atomically.

    Production call: cursor.execute("{CALL usp_PlaceOrder(?, ?, ?)}", ...).
    """
    if quantity <= 0:
        raise ValueError("quantity must be positive")
    with DB_LOCK, get_connection() as conn:
        cur = conn.cursor()
        try:
            cur.execute("SELECT stock_qty, unit_price FROM Products"
                        " WHERE product_id=?", (product_id,))
            prod = cur.fetchone()
            if prod is None:
                raise LookupError("Product not found")
            stock, price = prod[0], prod[1]
            if stock < quantity:
                raise InsufficientStockError(
                    f"need {quantity}, have {stock}")
            cur.execute("UPDATE Products SET stock_qty=stock_qty-?"
                        " WHERE product_id=?", (quantity, product_id))
            cur.execute("INSERT INTO Orders(product_id,quantity,status,total)"
                        " VALUES (?,?,?,?)",
                        (product_id, quantity, "PLACED", price * quantity))
            return cur.lastrowid
        except Exception:
            conn.rollback()  # explicit rollback like the proc's CATCH block
            raise


# ------------------------------------------------------------- tasks
def demo_injection(dao):
    print("--- Task 3: injection demo ---")
    oid = dao.create(1, 1)
    # VULNERABLE pattern (string formatting) - shown only to prove the danger:
    user_input = "1' OR '1'='1"  # attacker input, concatenated raw
    vuln_sql = f"SELECT * FROM Orders WHERE CAST(order_id AS TEXT)='{user_input}'"
    with get_connection() as conn:
        n_vuln = len(conn.execute(vuln_sql).fetchall())
    print(f"vulnerable query returned {n_vuln} rows (injection leaked data)")
    # SAFE pattern: parameterised query treats payload as a literal value.
    with get_connection() as conn:
        cur = conn.cursor()
        cur.execute("SELECT * FROM Orders WHERE CAST(order_id AS TEXT)=?",
                    (INJECTION_PAYLOAD,))
        n_safe = len(cur.fetchall())
    print(f"parameterised query returned {n_safe} rows (injection blocked)")
    assert n_vuln >= 1 and n_safe == 0


def demo_fetch_styles():
    print("--- Task 4: fetchone / fetchmany / fetchall ---")
    with get_connection() as conn:
        cur = conn.cursor()
        cur.execute("SELECT order_id,total,status FROM Orders ORDER BY order_id")
        one = cur.fetchone()
        print(f"fetchone -> 1 row: {tuple(one)} "
              "(constant memory; good for single-row lookups)")
        many = cur.fetchmany(3)
        print(f"fetchmany(3) -> {len(many)} rows "
              "(bounded memory; good for batched processing)")
    with get_connection() as conn:
        cur = conn.cursor()
        cur.execute("SELECT order_id,total,status FROM Orders ORDER BY order_id")
        all_rows = cur.fetchall()
    print(f"fetchall -> {len(all_rows)} rows "
          "(whole result in memory; avoid for huge result sets)")


def demo_concurrent_orders(dao):
    print("--- Task 5: 20 concurrent placements (ThreadPoolExecutor) ---")
    results, errors = queue.Queue(), queue.Queue()

    def worker(i):
        try:
            # ONE fresh connection per thread: pyodbc connections/cursors are
            # not thread-safe, so sharing one across threads corrupts state.
            oid = place_order_txn(3, 1)
            results.put(oid)
        except Exception as exc:  # noqa: BLE001
            errors.put(f"task {i}: {exc}")

    with ThreadPoolExecutor(max_workers=8) as pool:
        list(pool.map(worker, range(20)))
    print(f"placed={results.qsize()} errors={errors.qsize()}")
    assert results.qsize() == 20 and errors.qsize() == 0


def main():
    init_db()
    dao = OrderDAO()
    print("--- Task 1: OrderDAO CRUD ---")
    oid = dao.create(1, 2)
    print(f"created order {oid}; get_by_id -> {dao.get_by_id(oid)}")
    dao.update_status(oid, "SHIPPED")
    print(f"after update_status -> {dao.get_by_id(oid)['status']}")
    try:
        dao.create(1, 0)
    except ValueError as exc:
        print(f"validation OK (qty=0 rejected): {exc}")
    try:
        dao.update_status(oid, "LOST")
    except ValueError as exc:
        print(f"validation OK (bad status rejected): {exc}")
    print(f"list -> {len(dao.list())} order(s)")
    dao.delete(oid)
    print(f"after delete, get_by_id -> {dao.get_by_id(oid)}")

    print("--- Task 2: usp_PlaceOrder + rollback ---")
    ok = place_order_txn(2, 5)
    print(f"placed order {ok} for 5x USB-C Hub")
    try:
        place_order_txn(2, 10_000)  # exceeds stock -> rollback
    except InsufficientStockError as exc:
        print(f"rollback OK: {exc}")
    with get_connection() as conn:
        left = conn.execute(
            "SELECT stock_qty FROM Products WHERE product_id=2").fetchone()[0]
        n = conn.execute("SELECT COUNT(*) FROM Orders").fetchone()[0]
    print(f"stock after failed txn={left} (45 expected), orders={n}")

    demo_injection(dao)
    demo_fetch_styles()
    demo_concurrent_orders(dao)
    print("SET 1 DONE")


if __name__ == "__main__":
    sys.exit(main())
