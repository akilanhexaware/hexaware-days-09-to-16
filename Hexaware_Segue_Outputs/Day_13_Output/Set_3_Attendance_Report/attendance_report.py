"""Day 13 - Set 3: Attendance Report Generator.
Covers: __eq__/__hash__ as dict keys, ljust/rjust/center/format report,
line parsing + validation, frozen dataclass, staticmethod/classmethod.
"""
from dataclasses import dataclass, FrozenInstanceError


# ---------- Task 1: Learner + Course with __eq__/__hash__ ----------
class Learner:
    def __init__(self, learner_id: str, name: str):
        if not Learner.is_valid_id(learner_id):
            raise ValueError(f"Invalid learner id: {learner_id!r}")
        self.learner_id = learner_id.strip().upper()
        self.name = name.strip()

    def __eq__(self, other):
        if not isinstance(other, Learner):
            return NotImplemented
        return self.learner_id == other.learner_id

    def __hash__(self):
        return hash(self.learner_id)

    def __repr__(self):
        return f"Learner(learner_id={self.learner_id!r}, name={self.name!r})"

    def __str__(self):
        return f"{self.learner_id} - {self.name}"

    # ---------- Task 5a: staticmethod validator ----------
    @staticmethod
    def is_valid_id(learner_id: str) -> bool:
        if not isinstance(learner_id, str):
            return False
        s = learner_id.strip().upper()
        if not s.startswith("L") or len(s) < 2:
            return False
        return s[1:].isdigit()

    # ---------- Task 5b: classmethod from dict ----------
    @classmethod
    def from_dict(cls, data: dict) -> "Learner":
        try:
            learner_id = data["learner_id"]
            name = data["name"]
        except KeyError as ex:
            raise ValueError(f"Missing key for Learner: {ex}") from ex
        return cls(learner_id, name)


class Course:
    def __init__(self, code: str, title: str):
        self.code = code.strip().upper()
        self.title = title.strip()

    def __eq__(self, other):
        if not isinstance(other, Course):
            return NotImplemented
        return self.code == other.code

    def __hash__(self):
        return hash(self.code)

    def __repr__(self):
        return f"Course(code={self.code!r}, title={self.title!r})"


# ---------- Task 4: immutable attendance record ----------
@dataclass(frozen=True)
class AttendanceRecord:
    learner_id: str
    date: str
    status: str  # 'P' or 'A'


# ---------- Task 3: parse + validate 'L101|Asha|2024-03-01|P' ----------
def parse_attendance_line(line: str):
    """Return (record, error). record is AttendanceRecord or None."""
    original = line
    parts = [p.strip() for p in line.strip().split("|")]
    if len(parts) != 4:
        return None, f"expected 4 pipe-separated fields, got {len(parts)}: {original!r}"
    learner_id, name, date, status = parts
    if not Learner.is_valid_id(learner_id):
        return None, f"bad learner id {learner_id!r} in {original!r}"
    if not name:
        return None, f"empty learner name in {original!r}"
    d = date.split("-")
    if len(d) != 3 or not all(p.isdigit() for p in d):
        return None, f"bad date {date!r} (want YYYY-MM-DD) in {original!r}"
    status = status.upper()
    if status not in ("P", "A"):
        return None, f"bad status {status!r} (want P/A) in {original!r}"
    return AttendanceRecord(learner_id.upper(), date, status), ""


# ---------- Task 2: centred/padded/percentage report ----------
def build_report(attendance: dict, learners: dict, course: Course) -> str:
    width = 58
    out = []
    out.append("BATCH ATTENDANCE REPORT".center(width))
    out.append(f"Course: {course.code} - {course.title}".center(width))
    out.append("=" * width)
    header = "ID".ljust(8) + "Name".ljust(20) + "Present".rjust(8) + "Total".rjust(8) + "Pct".rjust(10)
    out.append(header)
    out.append("-" * width)
    for lid in sorted(attendance):
        present, total = attendance[lid]
        pct = (present / total * 100) if total else 0.0
        name = learners.get(lid, "?")
        out.append(
            lid.ljust(8) + name.ljust(20) + str(present).rjust(8)
            + str(total).rjust(8) + "{:.1f}%".format(pct).rjust(10)
        )
    out.append("=" * width)
    out.append("Pct computed as present/total*100; {:.1%} style also available.".format(0.857))
    return "\n".join(out)


def main():
    print("=== Task 1: __eq__/__hash__ as dictionary keys ===")
    a = Learner("L101", "Asha")
    a_dup = Learner(" l101 ", "Asha Rao")  # same id, different spacing/case
    b = Learner("L102", "Ravi")
    print(f"  a == a_dup -> {a == a_dup}; hash equal -> {hash(a) == hash(a_dup)}")
    marks = {a: 92, b: 81}
    print(f"  lookup with equal-but-distinct key: marks[a_dup] = {marks[a_dup]}")
    c1 = Course("PY101", "Python")
    c1_dup = Course("py101", "Python Basics")
    enrol = {c1: ["L101", "L102"]}
    print(f"  Course dedup: c1 == c1_dup -> {c1 == c1_dup}; enrol[c1_dup] = {enrol[c1_dup]}")

    print("\n=== Task 5: staticmethod + classmethod ===")
    for cand in ["L101", "l101", "X101", "L", ""]:
        print(f"  is_valid_id({cand!r}) = {Learner.is_valid_id(cand)}")
    print(f"  from_dict -> {Learner.from_dict({'learner_id': 'L103', 'name': 'Meera'})!r}")
    try:
        Learner.from_dict({"learner_id": "L104"})
    except ValueError as ex:
        print(f"  from_dict missing key rejected: {ex}")
    try:
        Learner("BAD", "Nope")
    except ValueError as ex:
        print(f"  bad id rejected: {ex}")

    print("\n=== Task 3: parse/validate attendance lines ===")
    sample_lines = [
        "L101|Asha|2024-03-01|P",
        "L102|Ravi|2024-03-01|A",
        "L101|Asha|2024-03-02|P",
        "L102|Ravi|2024-03-02|P",
        "L103|Meera|2024-03-01|P",
        "BAD LINE WITHOUT PIPES",
        "X101|Ravi|2024-03-03|P",
        "L104||2024-03-03|P",
        "L105|Kiran|03-03-2024|P",
        "L106|Divya|2024-03-03|X",
    ]
    records, errors = [], []
    for ln in sample_lines:
        rec, err = parse_attendance_line(ln)
        if rec:
            records.append(rec)
        else:
            errors.append(err)
    print(f"  valid={len(records)}, malformed={len(errors)}")
    for e in errors:
        print(f"    REJECTED: {e}")

    print("\n=== Task 2: attendance report (ljust/rjust/center/format) ===")
    learners = {"L101": "Asha", "L102": "Ravi", "L103": "Meera"}
    totals = {}
    for rec in records:
        p, t = totals.get(rec.learner_id, (0, 0))
        totals[rec.learner_id] = (p + (1 if rec.status == "P" else 0), t + 1)
    print(build_report(totals, learners, Course("PY101", "Python Foundations")))

    print("\n=== Task 4: frozen dataclass immutability ===")
    rec = AttendanceRecord("L101", "2024-03-01", "P")
    print(f"  record: {rec!r}")
    try:
        rec.status = "A"  # type: ignore
        print("  MUTATION ALLOWED (unexpected)")
    except FrozenInstanceError as ex:
        print(f"  mutation blocked -> FrozenInstanceError: {ex}")

    print("\n=== Note: string immutability + dunder methods ===")
    s = "L101"
    print(f"  id before={id(s)}; id(upper)={id(s.upper())}; value unchanged={s!r}")
    print("  Strings are immutable: every str method returns a NEW object. "
          "__eq__/__hash__ let Learner/Course behave as value objects (dict keys, "
          "set members); __repr__ aids debugging while __str__ aids display.")


if __name__ == "__main__":
    main()
