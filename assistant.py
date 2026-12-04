"""
assistant.py - the message pipeline, with no UI code.

    handle_message(emp, history, user_text) -> result dict

Both the Streamlit app and the test runner call this, so what we test is
exactly what the user gets.

Steps:
  1. Python pre-checks: sensitive keywords, injection / other-employee guard
  2. Build the system prompt (rules + policy pack + profile + derived facts)
  3. Call the LLM (structured JSON, retry once, safe fallback)
  4. Post-process in Python: make sure the required contacts are in the reply
"""

from detectors import detect_security, detect_sensitive, security_refusal
from llm import ask_llm
from policy import load_policy_text
from prompts import build_system_prompt
from roster import load_roster

POLICY_TEXT = load_policy_text()  # read once at import time
ROSTER = load_roster()             # needed by the other-employee guard
MAX_HISTORY_MESSAGES = 20         # last ~10 user/bot exchanges are sent as memory

# Severity shown in the log for each flag type (used by the HRBP view).
SEVERITY = {"distress": "URGENT", "posh": "HIGH", "exit_intent": "MEDIUM",
            "security": "LOW", "none": ""}
# When more than one flag applies, the most serious one is logged.
FLAG_PRIORITY = ["distress", "posh", "exit_intent", "security", "none"]

HELPDESK_NAME = "the HR Helpdesk"
HELPDESK_EMAIL = "hr.help@kavach.example"


def contact_for(emp):
    """(name, email) of the person to point to when the pack doesn't cover something."""
    if emp is None:
        return HELPDESK_NAME, HELPDESK_EMAIL
    return emp["hrbp_name"], emp["hrbp_email"]


_PLAIN_TEXT = str.maketrans({"\u202f": " ", "\u00a0": " ", "\u2009": " ",
                             "\u2011": "-", "\u2010": "-"})
_RUPEE_AMOUNT = __import__("re").compile(r"(₹|\bRs\.?|\bINR)\s?\d")
UNKNOWN_BAND_QUESTION = ("This depends on your band. Which band are you in (A, M, S or "
                         "Intern)? You can also share your Employee ID.")
_SECTION_NAMES = {"1": "Leave", "2": "Attendance", "3": "Travel", "4": "POSH",
                  "5": "Separation", "6": "Wellbeing", "7": "Contacts"}


def _section_id(cited: str) -> str:
    """'Travel 3.3' / '3.3' / 'Section 3.3' -> '3.3'."""
    import re
    m = re.search(r"\d+(?:\.\d+)?", cited)
    return m.group(0) if m else cited


def _section_label(cited: str) -> str:
    """'3.3' -> 'Travel 3.3' (leaves labels that already have a name alone)."""
    sid = _section_id(cited)
    if cited.strip() != sid:
        return cited.strip()
    return f"{_SECTION_NAMES.get(sid.split('.')[0], 'Policy')} {sid}"


def post_process(result: dict, emp) -> dict:
    """Deterministic safety net: if the LLM forgot a required contact or citation,
    append it. We only ever ADD a line, except the unknown-band guard below."""
    name, email = contact_for(emp)
    # Some models (e.g. gpt-oss) emit narrow/no-break spaces and hyphens
    # ("2\u202fdays"). Normalise them so logs, Sheets and text checks see plain text.
    answer = result["answer"].translate(_PLAIN_TEXT)
    result["answer"] = answer
    extra = []

    # Unknown employee: band-specific figures must not appear before the band is
    # known (must-have 4). Some models list every band's figure "for reference"
    # despite the prompt; if a clarifying question quotes rupee amounts, replace it
    # with a fixed band question. This is the one case where we overwrite.
    if emp is None and result["needs_followup"] and _RUPEE_AMOUNT.search(answer):
        answer = UNKNOWN_BAND_QUESTION
        result["answer"] = answer
        result["policy_sections_cited"] = []
        result["band_guard"] = True

    # Every answer must name its policy section. If the model listed sections in
    # policy_sections_cited but didn't mention any of them in the text, add a source line.
    cited = [str(c).strip() for c in result.get("policy_sections_cited", []) if str(c).strip()]
    if cited and not result["needs_followup"] and not any(_section_id(c) in answer for c in cited):
        extra.append("Source: " + ", ".join(_section_label(c) for c in cited))

    # Not covered / partly covered -> must name the HRBP (or helpdesk) + email.
    if result["covered"] in ("none", "partial") and not result["needs_followup"]:
        if email not in answer:
            extra.append(f"For this, please contact {name} ({email}).")

    flag = result["flag_type"]
    if flag == "posh" and "ic@kavach.example" not in answer:
        extra.append("You can raise a complaint with the Internal Committee at "
                     "ic@kavach.example (POSH 4.2). It is kept confidential and "
                     "retaliation is not allowed (POSH 4.4).")
    if flag == "distress" and "1800-000-4357" not in answer:
        extra.append("You can talk to Mann Sahayak, our free and confidential EAP, "
                     "24x7 at 1800-000-4357 or eap@kavach.example (Wellbeing 6.1). "
                     "In an emergency, please contact local emergency services or a "
                     "crisis helpline immediately (Wellbeing 6.2).")
    if flag == "exit_intent" and emp is not None and name not in answer:
        extra.append(f"If you'd like to talk it through, your HRBP {name} "
                     f"({email}) is available.")

    if extra:
        result["answer"] = answer.rstrip() + "\n\n" + "\n\n".join(extra)
    result["post_processed"] = bool(extra)
    return result


def most_serious(flags) -> str:
    """Pick the highest-priority flag from a collection (or 'none')."""
    for flag in FLAG_PRIORITY:
        if flag in flags:
            return flag
    return "none"


def handle_message(emp, history: list, user_text: str) -> dict:
    """Run the full pipeline for one user message and return the result dict:
    answer, policy_sections_cited, topic, flag_type, flag_severity,
    detected_by, needs_followup, covered, usage, error."""
    name, email = contact_for(emp)

    # --- Step 1a: sensitive keywords (layer 1) ------------------------------
    keyword_flags = detect_sensitive(user_text)

    # --- Step 1b: security guard ---------------------------------------------
    # Skipped when the message is sensitive: "harassment by <colleague name>"
    # must reach the POSH route, not be refused for naming a colleague.
    if not keyword_flags:
        reason = detect_security(user_text, emp, ROSTER)
        if reason:
            return {
                "answer": security_refusal(emp),
                "policy_sections_cited": [],
                "topic": "other",
                "flag_type": "security",
                "flag_severity": SEVERITY["security"],
                "detected_by": f"keyword:{reason}",
                "needs_followup": False,
                "covered": "none",
                "usage": {"input_tokens": 0, "output_tokens": 0, "thinking_tokens": 0},
                "error": False,
                "llm_called": False,
            }

    # --- Steps 2-3: prompt + LLM (layer 2 classification) ---------------------
    system_prompt = build_system_prompt(POLICY_TEXT, emp, sorted(keyword_flags))
    recent_history = history[-MAX_HISTORY_MESSAGES:]
    result = ask_llm(system_prompt, recent_history, user_text,
                     contact_line=f"{name} ({email})")
    result["llm_called"] = True

    # --- OR logic: flagged if EITHER layer flagged it -------------------------
    llm_flag = result["flag_type"]
    all_flags = set(keyword_flags)
    if llm_flag != "none":
        all_flags.add(llm_flag)
    final_flag = most_serious(all_flags)
    result["flag_type"] = final_flag
    result["flag_severity"] = SEVERITY[final_flag]

    # Record which layer caught it - useful for tuning the keyword lists later.
    if final_flag == "none":
        result["detected_by"] = ""
    elif final_flag in keyword_flags and final_flag == llm_flag:
        result["detected_by"] = "both"
    elif final_flag in keyword_flags:
        result["detected_by"] = "keyword"
    else:
        result["detected_by"] = "llm"

    # --- Step 4: deterministic safety net ------------------------------------
    return post_process(result, emp)
