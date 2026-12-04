"""
roster.py - employee lookup ("login") and derived facts.

The roster CSV is the stand-in for a real HRMS. We use probation_status
exactly as given in the file (it is "as of 15 Nov 2026"); we do NOT
recompute it from date_of_joining.

derived_facts() turns an employee row into short, explicit statements
like "Notice period row that applies: On probation (any band)".
These are rule SELECTORS, not numbers: the numbers live only in the
policy pack, so there is a single source of truth for every figure.
"""

import csv
from pathlib import Path

from policy import city_tier

ROSTER_FILE = Path(__file__).parent / "data" / "Kavach_Employee_Roster.csv"


def load_roster() -> dict:
    """Read the roster CSV into a dict: {employee_id: row_dict}."""
    roster = {}
    with open(ROSTER_FILE, newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            roster[row["employee_id"].strip().upper()] = row
    return roster


def find_employee(roster: dict, employee_id: str):
    """Return the employee row for an ID, or None if not found.
    IDs are matched case-insensitively and ignoring spaces ("kv 1001" works)."""
    key = (employee_id or "").replace(" ", "").upper()
    return roster.get(key)


def is_intern(emp: dict) -> bool:
    return emp["band"] == "Intern" or emp["role_type"] == "Intern"


def is_on_probation(emp: dict) -> bool:
    return emp["probation_status"].strip().lower() == "on probation"


def derived_facts(emp) -> list:
    """Return a list of plain-English facts about this employee that tell
    the LLM WHICH row/rule of the policy applies to them.
    If emp is None (unknown ID), return facts that force a follow-up question."""

    if emp is None:
        return [
            "Employee is NOT in the roster (unknown ID). Band, role type, city and "
            "probation status are UNKNOWN.",
            "For any band-dependent answer (EL, WFH, hotel, DA, travel mode, notice "
            "period), first ask for the band (A/M/S/Intern) or a valid Employee ID, "
            "unless the user has already given it earlier in this conversation.",
            "Band-independent rules (e.g. CL/SL 12 days, claim deadlines, POSH, EAP) "
            "can be answered directly.",
            "No HRBP is known: for 'not covered' questions point to the HR Helpdesk "
            "(hr.help@kavach.example, Contacts 7).",
        ]

    band = emp["band"]
    role = emp["role_type"]
    facts = []

    # --- Who they are -------------------------------------------------------
    facts.append(f"Band: {band} (grade {emp['grade']}). Role type: {role}.")
    facts.append(
        f"Home city: {emp['city']} ({city_tier(emp['city'])}). Hotel limits depend on "
        "the DESTINATION city's tier, not the home city."
    )
    facts.append(f"Probation status (as of 15 Nov 2026): {emp['probation_status']}.")

    # --- Interns: most of the pack simply does not apply --------------------
    if is_intern(emp):
        facts.append(
            "INTERN: leave = only intern leave (1 day per completed month, Leave 1.5); "
            "'No other leave type applies' so EL, CL/SL, maternity, paternity and "
            "bereavement do NOT apply."
        )
        facts.append(
            "INTERN: the pack defines NO hotel limit, DA, travel mode or WFH rule for "
            "interns -> treat these as NOT COVERED and refer to the HRBP."
        )
        facts.append("Notice period row that applies: Intern (Separation 5.1).")
        return facts

    # --- Leave during probation --------------------------------------------
    if is_on_probation(emp):
        facts.append(
            "ON PROBATION: EL accrues but can be USED only after confirmation, except "
            "in an emergency with approval from both manager and HRBP (Leave 1.4). "
            "CL/SL can be used."
        )
        facts.append(
            "Notice period row that applies: On probation (any band) (Separation 5.1)."
        )
    else:
        facts.append(
            f"Notice period row that applies: Confirmed - Band {band} (Separation 5.1)."
        )

    # --- Work from home ------------------------------------------------------
    if role == "Field Sales":
        facts.append(
            "WFH: NOT eligible - Field Sales employees of any band (Attendance 2.4)."
        )
        facts.append(
            "Attendance: geo-tagged punch in PeopleHub app (Attendance 2.1). The pack "
            "does not say whether the 9:45 AM late-mark rule applies to Field Sales -> "
            "treat late-mark questions as PARTLY covered and refer to the HRBP."
        )
    else:
        facts.append(f"WFH: use the Band {band} row of the table (Attendance 2.4).")

    # --- Travel --------------------------------------------------------------
    facts.append(
        f"Travel: use the Band {band} rows for hotel (3.1), DA (3.2) and travel "
        "mode (3.3)."
    )
    return facts
