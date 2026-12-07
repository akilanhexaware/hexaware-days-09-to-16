"""Day 13 - Set 1: Customer Master De-duplication.
Covers: __eq__/__hash__/__repr__/__str__, frozen dataclass vs NamedTuple,
string cleaning + immutability/interning, typing.Protocol, classmethod/staticmethod.
"""
import sys
from dataclasses import dataclass
from typing import NamedTuple, Protocol


# ---------- Task 1: Customer with dunders on normalised email ----------
class Customer:
    def __init__(self, full_name: str, email: str, phone: str, channel: str = ""):
        if not email or "@" not in email:
            raise ValueError(f"Invalid email: {email!r}")
        self.full_name = full_name.strip()
        self.email = email
        self.phone = phone
        self.channel = channel

    @property
    def normalised_email(self) -> str:
        return self.email.strip().lower()

    def __eq__(self, other):
        if not isinstance(other, Customer):
            return NotImplemented
        return self.normalised_email == other.normalised_email

    def __hash__(self):
        return hash(self.normalised_email)

    def __repr__(self):
        return (f"Customer(full_name={self.full_name!r}, "
                f"email={self.normalised_email!r}, channel={self.channel!r})")

    def __str__(self):
        return f"{self.full_name} <{self.normalised_email}>"

    # ---------- Task 5a: classmethod alternative constructor ----------
    @classmethod
    def from_csv_line(cls, line: str) -> "Customer":
        parts = [p.strip() for p in line.split(",")]
        if len(parts) != 4:
            raise ValueError(f"Expected 4 fields (name,email,phone,channel), got {len(parts)}: {line!r}")
        name, email, phone, channel = parts
        if not cls.is_valid_email(email):
            raise ValueError(f"Bad email in CSV line: {line!r}")
        return cls(name, email, phone, channel)

    # ---------- Task 5b: staticmethod validation helper ----------
    @staticmethod
    def is_valid_email(email: str) -> bool:
        if not isinstance(email, str):
            return False
        email = email.strip()
        if "@" not in email or " " in email:
            return False
        local, _, domain = email.partition("@")
        return bool(local) and "." in domain and len(domain) >= 3


# ---------- Task 2: same value object as frozen dataclass + NamedTuple ----------
@dataclass(frozen=True)
class CustomerDC:
    full_name: str
    email: str
    phone: str


class CustomerNT(NamedTuple):
    full_name: str
    email: str
    phone: str


# ---------- Task 3: string-cleaning helpers ----------
def clean_name(raw: str) -> str:
    return " ".join(raw.strip().split())


def split_full_name(full_name: str):
    parts = clean_name(full_name).split(" ")
    first = parts[0] if parts else ""
    last = " ".join(parts[1:]) if len(parts) > 1 else ""
    return first, last


def mask_phone(phone: str) -> str:
    digits = "".join(ch for ch in phone if ch.isdigit())
    if len(digits) < 4:
        raise ValueError(f"Phone too short to mask: {phone!r}")
    return "*" * (len(digits) - 4) + digits[-4:]


# ---------- Task 4: Protocol without inheritance ----------
class Notifier(Protocol):
    def send(self, message: str) -> str: ...


class EmailNotifier:
    def __init__(self, address: str):
        self.address = address

    def send(self, message: str) -> str:
        return f"Email to {self.address}: {message}"


class SmsNotifier:
    def __init__(self, number: str):
        self.number = number

    def send(self, message: str) -> str:
        return f"SMS to {self.number}: {message}"


def notify_all(notifiers: list, message: str) -> list:
    # Structural typing: no common base class required.
    return [n.send(message) for n in notifiers]


def main():
    print("=== Task 1: duplicate removal via __eq__/__hash__ on normalised email ===")
    raw = [
        ("  Asha Rao ", "ASHA.RAO@Example.com ", "9876543210", "web"),
        ("Asha  Rao", "asha.rao@example.com", "9876543210", "store"),
        ("Asha Rao", " asha.rao@EXAMPLE.com", "+91-9876543210", "phone"),
        ("Ravi Menon", "ravi.menon@example.com", "9811112222", "web"),
        ("RAVI MENON", "RAVI.MENON@example.com ", "9811112222", "store"),
        ("Meera Iyer", "meera.iyer@example.com", "9790001111", "web"),
    ]
    customers = [Customer(n, e, p, c) for n, e, p, c in raw]
    print(f"Input records: {len(customers)}, unique in set: {len(set(customers))}")
    for c in sorted(set(customers), key=lambda x: x.normalised_email):
        print(f"  repr: {c!r}")
        print(f"  str : {c}")
    print("Note: __eq__ and __hash__ both use normalised_email (strip+lower), so "
          "equal objects hash equally -> set dedup is consistent.")

    print("\n=== Task 5: from_csv_line + is_valid_email ===")
    line = "Kiran Shah, kiran.shah@example.com , 9820011223, web"
    c = Customer.from_csv_line(line)
    print(f"  Parsed: {c!r}")
    for bad in ["no-at-sign", "a@b", "x @example.com", ""]:
        print(f"  is_valid_email({bad!r}) = {Customer.is_valid_email(bad)}")
    try:
        Customer.from_csv_line("Only,TwoFields")
    except ValueError as ex:
        print(f"  Malformed CSV correctly rejected: {ex}")

    print("\n=== Task 2: frozen dataclass vs NamedTuple ===")
    dc = CustomerDC("Asha Rao", "asha@example.com", "9876543210")
    nt = CustomerNT("Asha Rao", "asha@example.com", "9876543210")
    print(f"  dataclass: {dc!r}")
    print(f"  namedtuple: {nt!r}")
    for label, obj in [("dataclass", dc), ("namedtuple", nt)]:
        try:
            obj.email = "changed@example.com"  # type: ignore
            print(f"  {label}: MUTATION ALLOWED (unexpected)")
        except Exception as ex:
            print(f"  {label}: mutation blocked -> {type(ex).__name__}: {ex}")
    print(f"  sys.getsizeof dataclass={sys.getsizeof(dc)} bytes, "
          f"namedtuple={sys.getsizeof(nt)} bytes")
    print("  Defaults: dataclass needs @dataclass field(default=..); NamedTuple "
          "supports defaults via `class X(NamedTuple): f: str = 'd'`; both give "
          "free __eq__/__repr__; NamedTuple additionally is a tuple (indexing, "
          "unpacking, _asdict/_replace).")

    print("\n=== Task 3: string cleaning, immutability, interning ===")
    messy = "   aSHa   rAO  "
    cleaned = clean_name(messy).title()
    print(f"  raw={messy!r} -> stripped/collapsed/titled={cleaned!r}")
    print(f"  split_full_name -> {split_full_name('  Asha   Rao ')}")
    print(f"  mask_phone('+91-98765 43210') -> {mask_phone('+91-98765 43210')}")
    s = "asha"
    print(f"  id(s)={id(s)}; s.upper() creates new object id={id(s.upper())}; "
          f"s unchanged={s!r} (immutability)")
    a = "hello_world_intern"
    b = "hello_world_intern"
    print(f"  interning: id(a)==id(b) -> {id(a) == id(b)} "
          f"(CPython interns identifiers/literals; ==")
    x = "".join(["hello_world", "_no_intern_1"])
    y = "".join(["hello_world", "_no_intern_1"])
    print(f"  runtime-built strings equal but identical? {x == y}, {x is y} "
          f"(== compares value, `is` compares identity -> use sys.intern for speed)")

    print("\n=== Task 4: Notifier Protocol (no inheritance) ===")
    notifiers = [EmailNotifier("asha@example.com"), SmsNotifier("+919876543210")]
    print(f"  isinstance EmailNotifier/Notifier (runtime, no @runtime_checkable): "
          f"structural only - both define send()")
    for result in notify_all(notifiers, "Your record was merged."):
        print(f"  {result}")


if __name__ == "__main__":
    main()
