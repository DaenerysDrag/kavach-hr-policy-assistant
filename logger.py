"""
logger.py - writes every message, bot reply and flag somewhere an HRBP can read.

Two destinations, chosen automatically:
  1. Google Sheets (if GOOGLE_SHEET_ID + service-account credentials are set)
       tab "chat_log"   : one row per user message and per bot reply
       tab "open_flags" : one row per flagged message, sorted by HRBP (the HRBP view)
  2. Local CSV fallback (zero setup):
       logs/chat_log.csv and logs/open_flags.csv

If Sheets is configured but a write fails (network, quota), that row is written
to the CSV instead, so nothing is lost.

Credentials (never committed):
  - Local: GOOGLE_SERVICE_ACCOUNT_FILE=credentials/service_account.json in .env
  - Streamlit Cloud: a [gcp_service_account] table in st.secrets
"""

import csv
import os
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from config import get_setting

IST = ZoneInfo("Asia/Kolkata")
LOG_DIR = Path(__file__).parent / "logs"
# Tests set LOG_PREFIX=test_ so they don't mix with the demo log.
PREFIX = os.environ.get("LOG_PREFIX", "")
CHAT_CSV = LOG_DIR / f"{PREFIX}chat_log.csv"
FLAGS_CSV = LOG_DIR / f"{PREFIX}open_flags.csv"

CHAT_COLUMNS = ["timestamp_ist", "session_id", "employee_id", "role", "message",
                "detected_topic", "flag_type", "flag_severity", "detected_by",
                "covered", "hrbp_name", "sections_cited"]
FLAG_COLUMNS = ["hrbp_name", "hrbp_email", "timestamp_ist", "severity", "flag_type",
                "employee_id", "employee_name", "session_id", "message", "status"]

_sheet = None          # gspread Spreadsheet, once connected
_sheets_tried = False  # so we only try to connect once per process


# --------------------------------------------------------------------------
# Google Sheets connection (optional)
# --------------------------------------------------------------------------
def _connect_sheets():
    """Return a gspread Spreadsheet, or None if Sheets isn't configured/working."""
    global _sheet, _sheets_tried
    if _sheets_tried:
        return _sheet
    _sheets_tried = True

    if os.environ.get("LOG_BACKEND") == "csv":  # forced by tests
        return None
    sheet_id = get_setting("GOOGLE_SHEET_ID")
    if not sheet_id:
        return None

    try:
        import gspread

        cred_file = get_setting("GOOGLE_SERVICE_ACCOUNT_FILE")
        if cred_file and Path(cred_file).exists():
            client = gspread.service_account(filename=cred_file)
        else:
            import streamlit as st  # Streamlit Cloud: credentials live in st.secrets
            client = gspread.service_account_from_dict(dict(st.secrets["gcp_service_account"]))

        sheet = client.open_by_key(sheet_id)
        _ensure_tab(sheet, "chat_log", CHAT_COLUMNS)
        _ensure_tab(sheet, "open_flags", FLAG_COLUMNS)
        _sheet = sheet
        print("[logger] Logging to Google Sheets.")
    except Exception as e:
        print(f"[logger] Google Sheets unavailable ({e}); using CSV fallback.")
        _sheet = None
    return _sheet


def _ensure_tab(sheet, title, columns):
    """Create the worksheet with a header row if it doesn't exist yet."""
    import gspread
    try:
        ws = sheet.worksheet(title)
    except gspread.WorksheetNotFound:
        ws = sheet.add_worksheet(title=title, rows=1000, cols=len(columns))
    if not ws.row_values(1):
        ws.append_row(columns)


def backend_name() -> str:
    return "Google Sheets" if _connect_sheets() else f"CSV ({CHAT_CSV.name})"


# --------------------------------------------------------------------------
# CSV helpers
# --------------------------------------------------------------------------
def _append_csv(path: Path, columns: list, rows: list):
    LOG_DIR.mkdir(exist_ok=True)
    new_file = not path.exists()
    with open(path, "a", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        if new_file:
            writer.writerow(columns)
        writer.writerows(rows)


def _read_csv(path: Path) -> list:
    if not path.exists():
        return []
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


# --------------------------------------------------------------------------
# Public API
# --------------------------------------------------------------------------
def now_ist() -> str:
    return datetime.now(IST).strftime("%Y-%m-%d %H:%M:%S")


def log_turn(session_id: str, employee_id: str, emp, user_text: str, result: dict):
    """Log one exchange: the user row, the bot row and (if flagged) an open flag."""
    ts = now_ist()
    hrbp_name = emp["hrbp_name"] if emp else ""
    hrbp_email = emp["hrbp_email"] if emp else "hr.help@kavach.example"
    flag = result["flag_type"] if result["flag_type"] != "none" else ""
    sections = ", ".join(result.get("policy_sections_cited", []))

    # The flag sits on BOTH rows so a reviewer reading row-by-row sees context.
    user_row = [ts, session_id, employee_id, "user", user_text, result["topic"],
                flag, result["flag_severity"], result.get("detected_by", ""),
                "", hrbp_name, ""]
    bot_row = [ts, session_id, employee_id, "bot", result["answer"], result["topic"],
               flag, result["flag_severity"], result.get("detected_by", ""),
               result["covered"], hrbp_name, sections]
    flag_rows = []
    if flag:
        flag_rows.append([hrbp_name or "(no HRBP - unknown ID)", hrbp_email, ts,
                          result["flag_severity"], flag, employee_id,
                          emp["name"] if emp else "(unknown)", session_id,
                          user_text, "OPEN"])

    sheet = _connect_sheets()
    if sheet is not None:
        try:
            # append_rows = one API call for both rows (Sheets write quota matters).
            sheet.worksheet("chat_log").append_rows([user_row, bot_row],
                                                    value_input_option="RAW")
            if flag_rows:
                ws = sheet.worksheet("open_flags")
                ws.append_rows(flag_rows, value_input_option="RAW")
                # Keep the HRBP view grouped: sort by HRBP name, then time.
                ws.sort((1, "asc"), (3, "asc"), range=f"A2:J{ws.row_count}")
            return
        except Exception as e:
            print(f"[logger] Sheets write failed ({e}); writing this turn to CSV.")

    _append_csv(CHAT_CSV, CHAT_COLUMNS, [user_row, bot_row])
    if flag_rows:
        _append_csv(FLAGS_CSV, FLAG_COLUMNS, flag_rows)


def read_open_flags() -> list:
    """Return all open flags (list of dicts) sorted by HRBP, newest first within each."""
    rows = []
    sheet = _connect_sheets()
    if sheet is not None:
        try:
            rows = sheet.worksheet("open_flags").get_all_records()
        except Exception as e:
            print(f"[logger] Could not read Sheets flags ({e}).")
    rows += _read_csv(FLAGS_CSV)  # include any rows that fell back to CSV
    rows.sort(key=lambda r: r["timestamp_ist"], reverse=True)
    rows.sort(key=lambda r: r["hrbp_name"])  # stable sort keeps time order inside
    return rows
