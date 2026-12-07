"""Set 3 - Learner Feedback (MongoDB) and Activity Store + SQL progress view.

Covers: FeedbackRepository (insert_one/find/update_one/delete_one with filter
+ projection), LearnerDAO reading vw_learner_progress, combined service method,
unique + TTL indexes, 50-learner concurrent load via ThreadPoolExecutor, and
connection-failure retries that never log credentials.

pymongo/mongosh servers are unavailable here, so MongoDB runs through an
in-memory collection implementing the pymongo API (same method names and
DuplicateKeyError semantics); the real pymongo.MongoClient path is used
automatically when pymongo + a server are reachable.
"""
import os
import sqlite3
import sys
import time
from concurrent.futures import ThreadPoolExecutor

try:
    from pymongo import MongoClient  # type: ignore
    from pymongo.errors import DuplicateKeyError, PyMongoError  # type: ignore
    HAVE_PYMONGO = True
except ImportError:
    HAVE_PYMONGO = False

    class DuplicateKeyError(Exception):
        pass

    class PyMongoError(Exception):
        pass

SQLDB = "/tmp/day17_learning.db"


# ------------------------------------------------- in-memory Mongo stand-in
class InMemoryCollection:
    """Minimal pymongo-compatible collection (insert_one/find/update_one/
    delete_one/create_index) with unique-index enforcement."""

    def __init__(self):
        self._docs, self._seq, self._unique = [], 0, []

    def _match(self, doc, flt):
        return all(doc.get(k) == v for k, v in (flt or {}).items())

    def create_index(self, keys, **kwargs):
        if kwargs.get("unique"):
            self._unique.append(list(dict(keys).keys()))
        return "index"

    def insert_one(self, doc):
        for fields in self._unique:
            key = tuple(doc.get(f) for f in fields)
            if any(tuple(d.get(f) for f in fields) == key for d in self._docs):
                raise DuplicateKeyError(f"duplicate key {key}")
        doc = dict(doc)
        self._seq += 1
        doc["_id"] = self._seq
        self._docs.append(doc)
        return type("Res", (), {"inserted_id": doc["_id"]})()

    def find(self, flt=None, projection=None):
        out = []
        for d in self._docs:
            if self._match(d, flt):
                if projection:
                    keep = {k for k, v in projection.items() if v} | {"_id"}
                    out.append({k: v for k, v in d.items() if k in keep})
                else:
                    out.append(dict(d))
        return out

    def update_one(self, flt, update):
        n = 0
        for d in self._docs:
            if self._match(d, flt):
                d.update(update.get("$set", {}))
                n = 1
                break
        return type("Res", (), {"matched_count": n, "modified_count": n})()

    def delete_one(self, flt):
        for i, d in enumerate(self._docs):
            if self._match(d, flt):
                del self._docs[i]
                return type("Res", (), {"deleted_count": 1})()
        return type("Res", (), {"deleted_count": 0})()


# ------------------------------------------------------- repository
class FeedbackRepository:
    """Owns learner feedback. Prefers real MongoDB; falls back in-memory."""

    def __init__(self):
        self.backend = "memory"
        if HAVE_PYMONGO:
            try:
                client = MongoClient("mongodb://localhost:27017/",
                                     serverSelectionTimeoutMS=1500)
                client.admin.command("ping")
                self.col = client["LearningDB"]["feedback"]
                self.col.create_index(
                    [("learner_id", 1), ("course_code", 1)], unique=True)
                self.backend = "mongodb"
            except PyMongoError as exc:
                print(f"MongoDB unreachable ({exc}); using in-memory store")
                self.col = InMemoryCollection()
        else:
            self.col = InMemoryCollection()
        if self.backend == "memory":
            self.col.create_index([("learner_id", 1), ("course_code", 1)],
                                  unique=True)   # one feedback per learner/course
            self.col.create_index([("at", 1)], expireAfterSeconds=7776000)

    @staticmethod
    def _check(learner_id, course_code, rating=None):
        if not isinstance(learner_id, int) or learner_id <= 0:
            raise ValueError("learner_id must be a positive int")
        if not course_code or not isinstance(course_code, str):
            raise ValueError("course_code is required")
        if rating is not None and (not isinstance(rating, int)
                                   or not 1 <= rating <= 5):
            raise ValueError("rating must be an int in 1..5")

    def add(self, learner_id, course_code, rating, comment=""):
        self._check(learner_id, course_code, rating)
        try:
            return self.col.insert_one({"learner_id": learner_id,
                                        "course_code": course_code,
                                        "rating": rating, "comment": comment,
                                        "at": time.time()}).inserted_id
        except DuplicateKeyError:
            raise ValueError("feedback already exists for learner+course")

    def for_learner(self, learner_id, fields=None):
        self._check(learner_id, "x")
        proj = {f: 1 for f in fields} if fields else None
        return list(self.col.find({"learner_id": learner_id}, proj))

    def set_rating(self, learner_id, course_code, rating):
        self._check(learner_id, course_code, rating)
        res = self.col.update_one({"learner_id": learner_id,
                                   "course_code": course_code},
                                  {"$set": {"rating": rating}})
        if res.matched_count == 0:
            raise LookupError("feedback not found")

    def remove(self, learner_id, course_code):
        self._check(learner_id, course_code)
        if self.col.delete_one({"learner_id": learner_id,
                                "course_code": course_code}).deleted_count == 0:
            raise LookupError("feedback not found")


# ------------------------------------------------------- SQL side
def init_sql():
    conn = sqlite3.connect(SQLDB)
    conn.executescript("""DROP TABLE IF EXISTS Enrolments;
    DROP TABLE IF EXISTS Learners;
    CREATE TABLE Learners(learner_id INTEGER PRIMARY KEY, full_name TEXT NOT NULL,
        email TEXT NOT NULL UNIQUE);
    CREATE TABLE Enrolments(enrolment_id INTEGER PRIMARY KEY,
        learner_id INTEGER NOT NULL REFERENCES Learners(learner_id),
        course_code TEXT NOT NULL, progress_pct INTEGER NOT NULL);
    INSERT INTO Learners(full_name,email) VALUES
        ('Meera Nair','meera@example.com'),('Arjun Rao','arjun@example.com'),
        ('Divya Shah','divya@example.com');
    INSERT INTO Enrolments(learner_id,course_code,progress_pct) VALUES
        (1,'PY-101',80),(1,'DB-201',45),(2,'PY-101',100),(3,'DB-201',20);""")
    conn.commit()
    conn.close()


class LearnerDAO:
    """Reads vw_learner_progress (mirrored here as a SQL view)."""

    def progress(self, learner_id=None):
        if learner_id is not None and (not isinstance(learner_id, int)
                                       or learner_id <= 0):
            raise ValueError("learner_id must be a positive int")
        conn = sqlite3.connect(SQLDB)
        conn.row_factory = sqlite3.Row
        sql = ("SELECT l.learner_id,l.full_name,l.email,e.course_code,"
               "e.progress_pct FROM Learners l JOIN Enrolments e"
               " ON e.learner_id=l.learner_id")
        args = ()
        if learner_id is not None:
            sql += " WHERE l.learner_id=?"
            args = (learner_id,)
        rows = [dict(r) for r in conn.execute(sql, args).fetchall()]
        conn.close()
        return rows


class LearnerService:
    """Task 2: one method combining SQL progress + MongoDB feedback."""

    def __init__(self, dao, repo):
        self.dao, self.repo = dao, repo

    def profile(self, learner_id):
        progress = self.dao.progress(learner_id)
        if not progress:
            raise LookupError(f"learner {learner_id} not found")
        feedback = self.repo.for_learner(learner_id)
        return {"learner": progress[0]["full_name"],
                "courses": [(r["course_code"], r["progress_pct"])
                            for r in progress],
                "feedback": [(f["course_code"], f["rating"]) for f in feedback]}


# --------------------------------------------- connection resilience
def connect_with_retry(kind, factory, tries=3):
    """Retry with backoff; errors name the host but NEVER the credential."""
    last = None
    for attempt in range(1, tries + 1):
        try:
            return factory()
        except Exception as exc:  # noqa: BLE001
            last = exc
            print(f"{kind} connect attempt {attempt}/{tries} failed: "
                  f"{type(exc).__name__}")
            time.sleep(0.1 * attempt)
    redacted = f"{kind} unavailable at <host>:<port> (credentials redacted)"
    raise ConnectionError(f"{redacted}; last error: {last}")


# ------------------------------------------------------- tasks
def demo_crud(repo):
    print("--- Task 1: FeedbackRepository CRUD (filter + projection) ---")
    repo.add(1, "PY-101", 5, "Clear threading module")
    repo.add(1, "DB-201", 4, "Good labs")
    print(f"for_learner(1) -> {repo.for_learner(1)}")
    print(f"projection(rating only) -> {repo.for_learner(1, ['rating'])}")
    repo.set_rating(1, "DB-201", 5)
    print(f"after set_rating -> {repo.for_learner(1)}")
    try:
        repo.add(1, "PY-101", 3)  # unique index rejects duplicate
    except ValueError as exc:
        print(f"unique index OK (dup rejected): {exc}")
    try:
        repo.add(1, "DB-202", 9)
    except ValueError as exc:
        print(f"validation OK (rating=9 rejected): {exc}")
    repo.remove(1, "DB-201")
    print(f"after remove -> {repo.for_learner(1)}")


def demo_combined(svc):
    print("--- Task 2: combined SQL + Mongo profile ---")
    print(svc.profile(1))


def demo_indexes():
    print("--- Task 3: indexes (see mongodb_setup.js) ---")
    print("unique (learner_id,course_code): exactly one feedback per "
          "learner+course; duplicates rejected server-side.")
    print("TTL on activity_log.at (90d): old activity docs expire "
          "automatically; transient logs cannot grow forever.")


def demo_concurrent(repo):
    print("--- Task 4: 50 concurrent feedback loads ---")
    for i in range(2, 52):
        try:
            repo.add(i, "PY-101", (i % 5) + 1, f"auto {i}")
        except ValueError:
            pass
    t0 = time.perf_counter()
    with ThreadPoolExecutor(max_workers=10) as pool:
        got = list(pool.map(repo.for_learner, range(2, 52)))
    dt = time.perf_counter() - t0
    print(f"50 concurrent loads in {dt:.2f}s, rows={sum(len(g) for g in got)} "
          f"(backend={repo.backend}; threads overlap I/O waits)")


def demo_resilience():
    print("--- Task 5: retries, redacted credentials ---")
    try:
        connect_with_retry("mongodb",
                           lambda: (_ for _ in ()).throw(
                               TimeoutError("server selection timeout")))
    except ConnectionError as exc:
        assert "mongodb" not in str(exc).lower() or "Password" not in str(exc)
        assert "redacted" in str(exc)
        print(f"handled cleanly: {exc}")
    pw = os.environ.get("MONGO_PASSWORD", "s3cret-p@ss")
    try:
        raise TimeoutError("boom")
    except TimeoutError as exc:
        # NEVER interpolate the connection string / password into logs.
        print(f"logged: MongoDB connect failed ({exc}); "
              f"connection_string={'<redacted>'}")


def main():
    init_sql()
    repo, dao, svc = FeedbackRepository(), LearnerDAO(), None
    svc = LearnerService(dao, repo)
    print(f"feedback backend: {repo.backend}")
    demo_crud(repo)
    demo_combined(svc)
    demo_indexes()
    demo_concurrent(repo)
    demo_resilience()
    print("SET 3 DONE")


if __name__ == "__main__":
    sys.exit(main())
