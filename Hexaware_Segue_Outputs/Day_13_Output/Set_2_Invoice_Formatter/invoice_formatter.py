"""Day 13 - Set 2: Invoice Text Formatter.
Covers: += vs join/StringIO timing, f-string aligned invoice with template,
__str__ vs __repr__, typing.Final tax rate, Protocol Printable.
"""
import io
import time
from dataclasses import dataclass, field
from typing import Final, Protocol

TAX_RATE: Final[float] = 0.18


@dataclass
class InvoiceLine:
    sku: str
    description: str
    qty: int
    unit_price: float

    def __post_init__(self):
        if self.qty < 0:
            raise ValueError("qty must be >= 0")
        if self.unit_price < 0:
            raise ValueError("unit_price must be >= 0")

    @property
    def amount(self) -> float:
        return self.qty * self.unit_price

    def __str__(self):
        return f"{self.description} x{self.qty} @ Rs.{self.unit_price:,.2f} = Rs.{self.amount:,.2f}"

    def __repr__(self):
        return (f"InvoiceLine(sku={self.sku!r}, description={self.description!r}, "
                f"qty={self.qty!r}, unit_price={self.unit_price!r})")


@dataclass
class Invoice:
    invoice_no: str
    customer: str
    lines: list = field(default_factory=list)

    def add_line(self, line: InvoiceLine):
        if not isinstance(line, InvoiceLine):
            raise TypeError("add_line expects an InvoiceLine")
        self.lines.append(line)

    @property
    def subtotal(self) -> float:
        return sum(line.amount for line in self.lines)

    @property
    def tax(self) -> float:
        return self.subtotal * TAX_RATE

    @property
    def total(self) -> float:
        return self.subtotal + self.tax

    def __str__(self):
        # Human-readable document (used by print()).
        return render_invoice_document(self)

    def __repr__(self):
        # Unambiguous, ideally eval-able (used in logs/debugger).
        return (f"Invoice(invoice_no={self.invoice_no!r}, customer={self.customer!r}, "
                f"lines={self.lines!r})")


INVOICE_TEMPLATE = """\
======================================================================
{title:^70}
Invoice No : {inv_no:<20} Customer : {customer}
----------------------------------------------------------------------
{header}
----------------------------------------------------------------------
{body}
----------------------------------------------------------------------
{subtotal}
{tax}
{grand}
======================================================================
"""


def _row(sku, desc, qty, price, amt):
    return f"{sku:<10} {desc:<30} {qty:>5} {price:>14} {amt:>15}"


def render_invoice_plus(lines: list) -> str:
    out = ""
    for ln in lines:
        out += _row(ln.sku, ln.description, ln.qty,
                    f"{ln.unit_price:,.2f}", f"{ln.amount:,.2f}") + "\n"
    return out


def render_invoice_join(lines: list) -> str:
    return "".join(
        _row(ln.sku, ln.description, ln.qty,
             f"{ln.unit_price:,.2f}", f"{ln.amount:,.2f}") + "\n"
        for ln in lines
    )


def render_invoice_stringio(lines: list) -> str:
    buf = io.StringIO()
    for ln in lines:
        buf.write(_row(ln.sku, ln.description, ln.qty,
                       f"{ln.unit_price:,.2f}", f"{ln.amount:,.2f}"))
        buf.write("\n")
    return buf.getvalue()


def render_invoice_document(inv: Invoice) -> str:
    header = f"{'SKU':<10} {'Description':<30} {'Qty':>5} {'Unit Price':>14} {'Amount':>15}"
    body = render_invoice_join_body(inv.lines)
    return INVOICE_TEMPLATE.format(
        title="HEXAware Retail - TAX INVOICE",
        inv_no=inv.invoice_no, customer=inv.customer, header=header, body=body.rstrip("\n"),
        subtotal=f"{'Subtotal':>58} Rs.{inv.subtotal:>12,.2f}",
        tax=f"{'GST @ 18%':>58} Rs.{inv.tax:>12,.2f}",
        grand=f"{'GRAND TOTAL':>58} Rs.{inv.total:>12,.2f}",
    )


def render_invoice_join_body(lines: list) -> str:
    return "".join(
        _row(ln.sku, ln.description, ln.qty,
             f"{ln.unit_price:,.2f}", f"{ln.amount:,.2f}") + "\n"
        for ln in lines
    )


# ---------- Task 5: Printable protocol ----------
class Printable(Protocol):
    def print_preview(self) -> str: ...


class ShippingLabel:
    def __init__(self, name: str, city: str):
        self.name = name
        self.city = city

    def print_preview(self) -> str:
        return f"SHIP TO: {self.name} ({self.city})"


class ReceiptSummary:
    def __init__(self, total: float):
        self.total = total

    def print_preview(self) -> str:
        return f"RECEIPT TOTAL Rs.{self.total:,.2f}"


def collect_previews(items: list) -> list:
    return [item.print_preview() for item in items]


def make_sample_lines(n: int) -> list:
    return [InvoiceLine(f"SKU{i:05d}", f"Item number {i}", (i % 5) + 1, 49.5 + (i % 97))
            for i in range(1, n + 1)]


def main():
    print("=== Task 1: += vs join vs StringIO for 1,000 line items ===")
    lines = make_sample_lines(1000)
    repeats = 20
    timings = {}
    for label, fn in [("+=", render_invoice_plus),
                      ("join", render_invoice_join_body),
                      ("StringIO", render_invoice_stringio)]:
        start = time.perf_counter()
        for _ in range(repeats):
            out = fn(lines)
        elapsed = (time.perf_counter() - start) / repeats * 1000
        timings[label] = elapsed
        assert len(out) > 0
    assert render_invoice_plus(lines) == render_invoice_join_body(lines) == render_invoice_stringio(lines)
    print(f"  {'Method':<10} {'ms per invoice (avg of 20)':>28}")
    for label in ["+=", "join", "StringIO"]:
        print(f"  {label:<10} {timings[label]:>28.3f}")
    print("  All three outputs identical. join/StringIO win because += copies the "
          "whole string each iteration (O(n^2)); join sizes once (O(n)).")

    print("\n=== Task 2: formatted invoice (f-strings, alignment, separators) ===")
    inv = Invoice("INV-2024-0007", "Asha Rao")
    for ln in [InvoiceLine("SKU0001", "Wireless Mouse", 2, 1299.00),
               InvoiceLine("SKU0002", "USB-C Hub (7-in-1)", 1, 3499.50),
               InvoiceLine("SKU0003", "Laptop Stand", 3, 899.99)]:
        inv.add_line(ln)
    print(inv)
    try:
        InvoiceLine("X", "bad", -1, 10.0)
    except ValueError as ex:
        print(f"  Negative qty rejected: {ex}")

    print("=== Task 3: __str__ vs __repr__ ===")
    sample = inv.lines[0]
    print(f"  print(line)  -> __str__ : {sample}")
    print(f"  repr(line)   -> __repr__: {sample!r}")
    print("  Rule: print()/str()/f'{x}' use __str__ (readable); debugger, logging, "
          "containers (list/dict display) and !r use __repr__ (unambiguous). "
          "Fallback: __repr__ is used when __str__ is missing.")

    print("\n=== Task 4: typing.Final tax rate ===")
    print(f"  TAX_RATE = {TAX_RATE} (declared Final[float])")
    print("  Reassigning TAX_RATE type-checks as an error under mypy/pyright, e.g.:")
    print('    error: Cannot assign to final name "TAX_RATE"  [misc]')
    print("  (Final is a static-checker contract only; Python still allows the "
          "assignment at runtime, so treat it as must-not-reassign.)")

    print("\n=== Task 5: Printable protocol on unrelated classes ===")
    for p in collect_previews([ShippingLabel("Asha Rao", "Chennai"),
                               ReceiptSummary(inv.total)]):
        print(f"  {p}")


if __name__ == "__main__":
    main()
