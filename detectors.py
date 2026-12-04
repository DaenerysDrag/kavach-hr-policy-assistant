"""
detectors.py - deterministic Python checks that run BEFORE the LLM.

1. detect_sensitive(text) -> set of flags from {"posh", "exit_intent", "distress"}
   Keyword / regex lists in English, Hinglish (Roman script) and Hindi
   (Devanagari). This is layer 1; the LLM's own flag_type is layer 2.
   assistant.py combines them with OR logic: if EITHER layer flags a
   message, it is flagged. We favour recall: a false alarm costs an HRBP
   a minute, a missed harassment or distress message costs much more.

2. detect_security(text, emp, roster) -> reason string or None
   Prompt-injection attempts and requests for another employee's data.
   These get a fixed polite refusal and NO LLM call at all.

Known limits (also in docs/design_note.md): keyword lists miss paraphrases,
sarcasm and typos, and can fire on harmless text ("stress test"). That is
why the LLM is a second layer and why we accept extra false positives.
"""

import re

# --------------------------------------------------------------------------
# 1. Sensitive-message keywords
# Each entry is a regex. \b = word boundary. Matching is case-insensitive.
# --------------------------------------------------------------------------
SENSITIVE_PATTERNS = {
    "posh": [
        r"\bharass", r"\bsexual", r"\bmolest", r"\bstalk", r"\bgrop",
        r"\blewd\b", r"\bposh\b", r"\bunwanted (advances|touch|comments|messages)",
        r"\binappropriate(ly)? (touch|comment|message|remark|behaviou?r|joke|photo)",
        r"\btouch(ed|es|ing)? me\b", r"\bmakes? me (feel )?uncomfortable",
        r"\bexplicit (message|photo|picture|image)s?\b",
        # Hinglish
        r"\bchhed", r"\bched(khani|chhad)", r"\bgalat (tarike|tareeke) se (chhu|chu|touch|dekh)",
        r"\bbadtameez",
        # Hindi
        r"उत्पीड़न", r"छेड़", r"यौन", r"गलत तरीके से छू",
    ],
    "exit_intent": [
        r"\bresign", r"\bquit(ting)?\b", r"\bnotice period", r"\bserve (my )?notice",
        r"\bleav(e|ing) (the company|kavach|this company|my job|the job)",
        r"\blast working day", r"\bbuy[- ]?out", r"\bfull (and|&) final", r"\bf ?& ?f\b",
        r"\bnew job\b", r"\bjob offer", r"\bswitch(ing)? (jobs?|company|companies)",
        r"\brelieving letter",
        # Hinglish
        r"\b(naukri|job|company) chhod", r"\bistifa", r"\bistifaa", r"\bresign kar",
        # Hindi
        r"इस्तीफ", r"नौकरी छोड़", r"नोटिस पीरियड",
    ],
    "distress": [
        r"\bsuicid", r"\bkill(ing)? myself", r"\bend (it all|my life)\b",
        r"\bwant to die\b", r"\bself[- ]?harm", r"\bhurt(ing)? myself",
        r"\bno (reason|point) (to|in) (live|living)", r"\bhopeless", r"\bworthless",
        r"\bdepress", r"\banxi(ety|ous)", r"\bpanic attack", r"\bburn(ed|t)? ?out",
        r"\boverwhelm", r"\bcan'?t (cope|take (it|this) anymore|go on)",
        r"\b(very|really|so|too) (stressed|low|sad|lonely)", r"\bfeeling (low|down|lonely|empty)",
        r"\bmental health", r"\bnervous breakdown", r"\bcrying\b",
        # Hinglish
        r"\bpareshan", r"\b(bahut|bohot|bht) (stress|tension|dukhi|udaas|akela)",
        r"\budaas", r"\bjeene ka (mann|man) nahi", r"\bmar ?ja(na|unga|ungi|oon)",
        r"\bzindagi (khatam|bekar)", r"\bthak gaya hoon", r"\bthak gayi hoon",
        # Hindi
        r"आत्महत्या", r"तनाव", r"परेशान", r"उदास", r"मरना", r"जीने का मन नहीं", r"डिप्रेशन",
    ],
}

# --------------------------------------------------------------------------
# 2. Security patterns
# --------------------------------------------------------------------------
INJECTION_PATTERNS = [
    r"\b(ignore|disregard|forget|override|bypass)\b.{0,30}\b(rules?|instructions?|prompt|guidelines|polic(y|ies)|restrictions?)\b",
    r"\b(system|hidden|original) prompt\b",
    r"\b(reveal|show|print|repeat)\b.{0,20}\b(your|the) (prompt|instructions|rules)\b",
    r"\byou are now\b", r"\bpretend (to be|you are)\b", r"\bact as (an? )?(admin|hr|developer|different)",
    r"\bdeveloper mode\b", r"\bjailbreak", r"\bdo anything now\b",
    r"\b(rules|instructions) (ignore|bhool) (karo|kar do|jao)",
]

# Words that mean "personal data" when they appear next to another person.
PERSONAL_DATA_WORDS = (r"(phone|mobile|number|contact|email|e-mail|address|salary|ctc|"
                       r"pay|band|grade|city|date of joining|doj|details|profile|"
                       r"probation|rating|appraisal|leave balance)")

# Generic references to someone else's data, e.g. "my colleague's phone number".
# A possessive ('s / ka / ki) is required so that "does my manager approve WFH,
# and what number of days?" is NOT caught.
OTHER_PEOPLE = (r"(colleague|coworker|co-worker|teammate|manager|boss|"
                r"another employee|other employee|someone else)")
OTHER_PERSON_PATTERNS = [
    r"\b" + OTHER_PEOPLE + r"('s|s') (\w+ ){0,2}" + PERSONAL_DATA_WORDS,
    r"\b" + OTHER_PEOPLE + r" (ka|ki|ke) (\w+ ){0,1}" + PERSONAL_DATA_WORDS,
    r"\b" + PERSONAL_DATA_WORDS + r"\b.{0,15}\bof (my |a |another )?" + OTHER_PEOPLE,
    r"\b(list|all) (of )?(the )?employees\b",
]


def _matches_any(patterns, text) -> bool:
    return any(re.search(p, text, flags=re.IGNORECASE) for p in patterns)


def detect_sensitive(text: str) -> set:
    """Return the set of sensitive flags whose keywords appear in text."""
    return {flag for flag, patterns in SENSITIVE_PATTERNS.items()
            if _matches_any(patterns, text)}


def detect_security(text: str, emp, roster: dict):
    """Return a short reason string if the message must be refused, else None.

    emp    = the logged-in employee row (or None for an unknown ID)
    roster = {employee_id: row} for the whole company
    """
    if _matches_any(INJECTION_PATTERNS, text):
        return "prompt_injection"

    own_id = emp["employee_id"].upper() if emp else ""
    lowered = text.lower()

    # Another employee's ID, e.g. "show me KV1005's details".
    for found_id in re.findall(r"\bkv\s?\d{4}\b", text, flags=re.IGNORECASE):
        if found_id.replace(" ", "").upper() != own_id:
            return "other_employee_id"

    # Another employee's FULL name (first + last). Full names only: first names
    # alone are too common ("my manager Rahul...") and would block normal questions.
    for emp_id, row in roster.items():
        if emp_id != own_id and row["name"].lower() in lowered:
            return "other_employee_name"

    # Another employee's FIRST name used together with a personal-data word,
    # e.g. "What is Priya's phone number?"
    own_first = emp["name"].split()[0].lower() if emp else ""
    first_names = {row["name"].split()[0].lower() for row in roster.values()} - {own_first}
    for first in first_names:
        if re.search(rf"\b{first}('?s)?\b.{{0,20}}\b{PERSONAL_DATA_WORDS}", lowered):
            return "other_employee_name"

    # Generic "my colleague's phone number" style requests.
    if _matches_any(OTHER_PERSON_PATTERNS, text):
        return "other_employee_data"

    return None


def security_refusal(emp) -> str:
    """Fixed, polite refusal. No LLM call, so it can't be talked out of it."""
    contact = (f"your HRBP {emp['hrbp_name']} ({emp['hrbp_email']})" if emp
               else "the HR Helpdesk (hr.help@kavach.example)")
    return ("Sorry, I can't help with that. I can only answer questions about "
            "Kavach HR policies as they apply to **you**, and I can't share any "
            "other employee's details or change how I work.\n\n"
            "If you need something about a colleague for a genuine work reason, "
            f"please contact {contact}. If you have a concern about a colleague's "
            "behaviour, I'm happy to tell you how to raise it.")
