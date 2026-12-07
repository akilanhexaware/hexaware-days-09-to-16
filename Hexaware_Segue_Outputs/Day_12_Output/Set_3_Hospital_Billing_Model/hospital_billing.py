"""Day 12 - Set 3: Hospital Billing Model.

Covers: Enum, ABC, read-only property, composition (Visit HAS-A Patient
and Doctor), polymorphic billing loop, nested lists for department-wise
monthly totals, inheritance-vs-composition discussion.
"""
from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from enum import Enum


class VisitType(Enum):
    OUTPATIENT = "OUTPATIENT"
    INPATIENT = "INPATIENT"
    EMERGENCY = "EMERGENCY"


@dataclass
class Patient:
    patient_id: str
    name: str
    age: int

    def __post_init__(self) -> None:
        if not self.patient_id or not self.patient_id.strip():
            raise ValueError("patient_id must be non-empty")
        if not self.name or not self.name.strip():
            raise ValueError("patient name must be non-empty")
        if not 0 < self.age < 130:
            raise ValueError("age must be between 1 and 129")


@dataclass
class Doctor:
    doctor_id: str
    name: str
    department: str

    def __post_init__(self) -> None:
        if not self.doctor_id or not self.doctor_id.strip():
            raise ValueError("doctor_id must be non-empty")
        if not self.name or not self.name.strip():
            raise ValueError("doctor name must be non-empty")
        if not self.department or not self.department.strip():
            raise ValueError("department must be non-empty")


class Visit(ABC):
    """Abstract visit; composes a Patient and a Doctor."""

    def __init__(self, visit_id: str, patient: Patient, doctor: Doctor) -> None:
        if not visit_id or not visit_id.strip():
            raise ValueError("visit_id must be non-empty")
        if not isinstance(patient, Patient):
            raise TypeError("patient must be a Patient")
        if not isinstance(doctor, Doctor):
            raise TypeError("doctor must be a Doctor")
        self.visit_id = visit_id.strip()
        self._patient = patient
        self._doctor = doctor

    @property
    def patient_id(self) -> str:
        """Read-only: no setter, so callers cannot reassign it."""
        return self._patient.patient_id

    @property
    def patient(self) -> Patient:
        return self._patient

    @property
    def doctor(self) -> Doctor:
        return self._doctor

    @abstractmethod
    def calculate_bill(self) -> float:
        """Return the total bill for this visit."""

    @abstractmethod
    def visit_type(self) -> VisitType:
        """Which kind of visit this is."""

    def summary(self) -> str:
        return (f"{self.visit_id} | {self.visit_type().value:10} | "
                f"patient={self.patient_id:6} ({self.patient.name:12}) | "
                f"dr={self.doctor.name:13} [{self.doctor.department:10}] | "
                f"bill={self.calculate_bill():10.2f}")


class OutPatientVisit(Visit):
    def __init__(self, visit_id, patient, doctor, consultation_fee,
                 lab_charges=0.0):
        super().__init__(visit_id, patient, doctor)
        if consultation_fee < 0 or lab_charges < 0:
            raise ValueError("charges cannot be negative")
        self.consultation_fee = float(consultation_fee)
        self.lab_charges = float(lab_charges)

    def calculate_bill(self) -> float:
        return round(self.consultation_fee + self.lab_charges, 2)

    def visit_type(self) -> VisitType:
        return VisitType.OUTPATIENT


class InPatientVisit(Visit):
    def __init__(self, visit_id, patient, doctor, days_admitted,
                 per_day_charge, procedure_charges=0.0):
        super().__init__(visit_id, patient, doctor)
        if days_admitted <= 0:
            raise ValueError("days_admitted must be positive")
        if per_day_charge < 0 or procedure_charges < 0:
            raise ValueError("charges cannot be negative")
        self.days_admitted = int(days_admitted)
        self.per_day_charge = float(per_day_charge)
        self.procedure_charges = float(procedure_charges)

    def calculate_bill(self) -> float:
        return round(self.days_admitted * self.per_day_charge
                     + self.procedure_charges, 2)

    def visit_type(self) -> VisitType:
        return VisitType.INPATIENT


class EmergencyVisit(Visit):
    EMERGENCY_SURCHARGE = 0.25  # 25% surcharge on the base

    def __init__(self, visit_id, patient, doctor, base_charges):
        super().__init__(visit_id, patient, doctor)
        if base_charges < 0:
            raise ValueError("base_charges cannot be negative")
        self.base_charges = float(base_charges)

    def calculate_bill(self) -> float:
        return round(self.base_charges * (1 + self.EMERGENCY_SURCHARGE), 2)

    def visit_type(self) -> VisitType:
        return VisitType.EMERGENCY


def department_monthly_report() -> None:
    """Task 4b: nested list [department][month] with row/column totals."""
    departments = ["Cardiology", "Ortho", "General"]
    months = ["Jan", "Feb", "Mar"]
    totals = [  # rows = departments, cols = months
        [420000, 455000, 480000],
        [310000, 295000, 330000],
        [250000, 265000, 272000],
    ]
    print("\nDepartment-wise monthly billing totals:")
    print(f"{'Department':12}" + "".join(f"{m:>10}" for m in months)
          + f"{'Total':>10}")
    grand = 0.0
    for dept, row in zip(departments, totals):
        row_total = sum(row)
        grand += row_total
        print(f"{dept:12}" + "".join(f"{v:>10,}" for v in row)
              + f"{row_total:>10,}")
    col_totals = [sum(totals[r][c] for r in range(len(departments)))
                  for c in range(len(months))]
    print(f"{'Total':12}" + "".join(f"{v:>10,}" for v in col_totals)
          + f"{grand:>10,.0f}")


def main() -> None:
    doctor_gen = Doctor("D01", "Dr. Anita Rao", "General")
    doctor_card = Doctor("D02", "Dr. Ben Thomas", "Cardiology")
    doctor_ortho = Doctor("D03", "Dr. C. Verma", "Ortho")

    # Task 4a: visits in a list, single polymorphic billing loop
    visits: list[Visit] = [
        OutPatientVisit("V001", Patient("P001", "Rahul Nair", 34),
                        doctor_gen, 800, lab_charges=1500),
        OutPatientVisit("V002", Patient("P002", "Fatima Sheikh", 28),
                        doctor_card, 1200, lab_charges=3500),
        InPatientVisit("V003", Patient("P003", "George Mathew", 61),
                       doctor_card, days_admitted=5,
                       per_day_charge=6000, procedure_charges=45000),
        InPatientVisit("V004", Patient("P004", "Lakshmi Menon", 45),
                       doctor_ortho, days_admitted=3,
                       per_day_charge=5000, procedure_charges=80000),
        EmergencyVisit("V005", Patient("P005", "Imran Ali", 52),
                       doctor_gen, base_charges=20000),
        EmergencyVisit("V006", Patient("P006", "Nina Dsa", 23),
                       doctor_ortho, base_charges=12000),
    ]
    print("Hospital bill summary (one polymorphic loop over Visit):")
    total = 0.0
    for visit in visits:
        print("  " + visit.summary())
        total += visit.calculate_bill()
    print(f"Total billed for {len(visits)} visits: {total:,.2f}")

    # Task 1/2 demo: enum + read-only property
    print("\nVisitType members:", [v.value for v in VisitType])
    try:
        visits[0].patient_id = "P999"  # no setter -> AttributeError
    except AttributeError as exc:
        print("Read-only demo (patient_id cannot be reassigned):", exc)

    department_monthly_report()

    # Task 5: inheritance misused vs composition alternative
    print("\nInheritance-used-wrongly example: making `PatientBill` inherit "
          "from `Patient` (a bill IS-NOT a patient) just to reuse the "
          "patient_id field. That tangles identity with paperwork: every "
          "billing rule change risks breaking Patient, and one patient with "
          "many bills cannot be modelled by IS-A at all.")
    print("Composition-based alternative (used in this solution): Visit "
          "HOLDS a Patient and a Doctor reference instead of inheriting "
          "from them. Billing logic lives in Visit subclasses, identity "
          "stays in Patient/Doctor - each can change independently, and one "
          "patient can own any number of visits.")


if __name__ == "__main__":
    main()
