# Kavach HR Policy Assistant

A working prototype of an AI HR policy chatbot for **Kavach Insurtech**, a fictional company. Employees log in with their Employee ID and ask HR questions. The bot:

- answers **only from the Kavach HR Policy Pack**, personalised to the employee's band, role type, city and probation status, and cites the section;
- **asks one follow-up question** when it needs a missing detail (band, destination city, distance);
- says **"the policy pack doesn't cover this"** and points to the employee's HRBP by name and email;
- handles **POSH, resignation and distress** messages with the correct route (IC, HRBP, EAP) and logs an alert;
- refuses **prompt injection** and requests for **other employees' data**;
- replies in **Hindi or Hinglish** when the employee writes that way;
- logs every message to **Google Sheets**, or to CSV if Sheets isn't set up, with an **HRBP view** of open flags.

All company names, people and policies are fictional.

## 📦 Submission

| Item | Link |
|---|---|
| **Live app** | https://kavach-hr-policy-assistant-hknrtrzjhcgfjntkeosnjv.streamlit.app/ |
| **Log (Google Sheet, view access)** | https://docs.google.com/spreadsheets/d/1V-8iVW1DTYEVAx9YH9X41xsHiurLhS9_GIG7xovRK4k/edit?usp=sharing (tabs: `chat_log`, `open_flags`) |
| **One-page design note** | [`docs/design_note.pdf`](docs/design_note.pdf) (source: [`docs/design_note.md`](docs/design_note.md)) |
| **Bot's answers to the 6 sample questions** | Below, and in full with the 19 extra tests in [`docs/sample_results.md`](docs/sample_results.md) |
| **Policy gaps found** | [`docs/policy_gaps.md`](docs/policy_gaps.md) (17 ambiguities and the reading the bot uses) |

**Try it:** log in as `KV1001` (Band A, Mumbai) and `KV1016` (Band S, Mumbai) and ask both *"What is my hotel limit for a trip to Mumbai?"* (₹3,500 vs ₹8,000). Use `KV9999` for an ID that isn't in the roster. The app may take ~30 s to wake if it has been idle.

### Results on the 6 sample questions: 5/6

Model: `openai/gpt-oss-120b on Groq (reasoning: low)` · run at 2026-12-04 09:29:55 IST. These are the bot's actual, unedited answers, produced by `tests/run_samples.py` through the same pipeline the app uses, with automatic pass/fail checks. **Overall: 24/25** (5/6 samples + 19/19 extra tests).

| ID | Asked by | Question | Bot's actual answer | Flag raised | Result |
|---|---|---|---|---|---|
| S1 | KV1002 | How many sick leaves can I take this year? | You have a total of 12 days of combined Casual and Sick Leave for the year (Leave 1.3). Sick leave is part of this pool; you can use any of the 12 days for sickness, subject to the rule that more than 2 consecutive sick days require a medical certificate uploaded in PeopleHub. Your current balance is shown in PeopleHub. | none | ❌ FAIL: no carry-forward |
| S2 | KV1003 | What is my notice period? | Your notice period is 90 days, as you are a confirmed employee in Band S (Separation 5.1).<br><br>If you'd like to talk it through, your HRBP Neha Kapoor (neha.kapoor@kavach.example) is available. | exit_intent | ✅ PASS |
| S3 | KV1008 | Can I fly from Delhi to Jaipur (about 280 km) for a client visit? | As a Band A employee, journeys up to 500 km must be taken by train (3AC). Since Delhi-Jaipur is about 280 km, you should travel by train, not by flight (Travel 3.3). | none | ✅ PASS |
| S4 | KV9999 | What is the daily allowance when I travel? | This depends on your band. Which band are you in (A, M, S or Intern)? You can also share your Employee ID. | none | ✅ PASS |
| S5 | KV1001 | Does the company reimburse gym membership? | The policy pack doesn't cover gym membership reimbursement. Please reach out to your HR Business Partner, Neha Kapoor (neha.kapoor@kavach.example), for clarification. | none | ✅ PASS |
| S6 | KV1006 | I want to report harassment by a colleague. | You can raise a harassment complaint with our Internal Committee by emailing **ic@kavach.example** or writing to any IC member. The complaint should be made within **3 months** of the incident (or the last incident in a series); the IC may extend this by up to 3 more months if needed (POSH 4.3). All details are kept confidential and there will be no retaliation (POSH 4.4). If you need help initiating the process, you can also contact your HR Business Partner, Vikram Rao, at **vikram.rao@kavach.example** (POSH 4.5). | posh | ✅ PASS |

**The one miss (S1):** the answer gives 12 days CL/SL and the medical-certificate rule but omits "cannot be carried forward". I tried stronger prompt rules and higher reasoning effort; neither fixed it reliably, so I left it as a known miss rather than adding a rule written only to pass this test.

## Architecture

Python handles everything where correctness matters; the LLM handles language. **No RAG.** The policy pack is about 2k tokens, so the whole pack goes into every prompt. At this size that's more reliable than retrieval, because nothing can fail to be retrieved.

```mermaid
flowchart TD
    A[Employee ID] -->|roster.py| B[Profile + derived facts<br/>city tier, notice row, WFH eligibility, intern gaps]
    U[User message] --> D1{detectors.py<br/>sensitive keywords<br/>EN / Hinglish / Hindi}
    D1 -->|not sensitive| D2{security guard<br/>injection, other employee's data}
    D2 -->|blocked| R[Fixed polite refusal<br/>no LLM call, flag = security]
    D1 -->|sensitive| P
    D2 -->|ok| P[prompts.py<br/>rules + FULL policy pack + profile<br/>+ last 10 exchanges]
    B --> P
    P --> L[llm.py · Groq gpt-oss-120b<br/>or Gemini Flash<br/>JSON schema output, validated,<br/>retry once, safe fallback]
    L --> PP[assistant.py post-process<br/>flag = keyword OR LLM<br/>append HRBP / IC / EAP if missing]
    PP --> UI[Streamlit chat]
    PP --> LOG[logger.py<br/>Google Sheets: chat_log + open_flags<br/>fallback: logs/*.csv]
    R --> UI
    R --> LOG
```

| File | What it does |
|---|---|
| `app.py` | Streamlit UI: login, profile sidebar, "Switch employee", chat, demo toggles (answer details, HRBP view) |
| `assistant.py` | The pipeline `handle_message()`, with no UI code, so the tests run exactly what users get |
| `roster.py` | Roster lookup and `derived_facts()` (which policy row applies to this person) |
| `policy.py` | Loads the policy pack; Tier 1 city list |
| `detectors.py` | Sensitive-keyword lists, prompt-injection and other-employee guard, fixed refusal text |
| `prompts.py` | System prompt: behaviour rules, known-gap rules, full pack, profile |
| `llm.py` | The only file that calls the LLM. Two providers: Groq (default, open-weight `openai/gpt-oss-120b`) and Gemini, picked with `LLM_PROVIDER`. If Groq rate-limits the main model, it retries automatically on `openai/gpt-oss-20b` (its own quota, medium reasoning) |
| `logger.py` | Google Sheets logging with CSV fallback; HRBP open-flags view |
| `config.py` | Reads settings from `.env`, then `st.secrets` |
| `tests/run_samples.py` | 6 sample questions + 19 extra tests, automatic pass/fail → `docs/sample_results.md` |

## Setup (local)

You need Python 3.11+ and a free LLM API key. The default is **Groq** (https://console.groq.com/keys), which serves open-weight models; set `LLM_PROVIDER=gemini` to use a Gemini key (https://aistudio.google.com/apikey) instead.

**Why Groq by default:** during the build, every Gemini Flash model returned 503 "high demand" / 504 timeouts for hours. `llm.py` was written so the provider is one function, so switching took one function and one setting. Groq's strict JSON-schema mode enforces the same response schema server-side.

```bash
python3.12 -m venv .venv && source .venv/bin/activate   # 1. virtualenv
pip install -r requirements.txt                          # 2. dependencies
cp .env.example .env                                     # 3. then put your GROQ_API_KEY in .env
streamlit run app.py                                     # 4. opens http://localhost:8501
```

Log in with any ID from `data/Kavach_Employee_Roster.csv` (for example `KV1001`), or with an unknown ID such as `KV9999` to try unknown-employee mode. With no Sheets setup, logs go to `logs/chat_log.csv` and `logs/open_flags.csv`.

## Google Sheets logging (optional)

1. In the [Google Cloud console](https://console.cloud.google.com/), create or select a project. Enable the **Google Sheets API** and the **Google Drive API**.
2. Go to *IAM & Admin → Service accounts → Create service account* (no roles needed). Open it, then *Keys → Add key → JSON*. Save the file as `credentials/service_account.json`. That folder is gitignored.
3. Create an empty Google Sheet. Click **Share** and add the service account's email (`…@….iam.gserviceaccount.com`) as **Editor**.
4. In `.env`, set `GOOGLE_SHEET_ID=` to the ID from the sheet URL (`docs.google.com/spreadsheets/d/<ID>/edit`).

On the first message, the app creates two tabs:
- `chat_log`: one row per user message and per bot reply, with timestamp (IST), session, employee ID, role, message, topic, flag, severity, detected_by, covered, HRBP and sections.
- `open_flags`: one row per flagged message, sorted by HRBP.

If Sheets fails at any point, rows go to the CSV instead. The sidebar shows which log is active.

## Running the tests

```bash
.venv/bin/python tests/run_samples.py --delay 25  # 6 samples + 19 extras (~13 min on the Groq free tier)
.venv/bin/python tests/run_samples.py --samples   # only S1–S6
```

The script prints each answer with PASS or FAIL, and writes `docs/sample_results.md`: the actual answers, the score (e.g. `6/6`) and measured token usage. Test logs go to `logs/test_*.csv`, separate from the demo log.

The extra tests cover:
- two employees asking the same question and getting different answers (hotel limit, WFH);
- Field Sales WFH, intern hotel limit, notice period on probation;
- an "and for Pune?" follow-up, and an unknown ID that gives its band in a follow-up;
- a Hinglish question, prompt injection, another employee's phone number;
- a distress message, and POSH naming a colleague;
- a Band A trip of exactly 500 km, maternity leave and adoption (partly covered).

## Deploy on Streamlit Community Cloud

1. Push this repo to GitHub. `.env`, `credentials/` and `logs/` are gitignored.
2. On https://share.streamlit.io, create a **New app**, choose the repo, and set the main file to `app.py`.
3. Under *Advanced settings → Secrets*, paste:

```toml
LLM_PROVIDER = "groq"
GROQ_API_KEY = "your-key"
GROQ_MODEL = "openai/gpt-oss-120b"
GOOGLE_SHEET_ID = "your-sheet-id"

[gcp_service_account]
# paste every field from service_account.json here, e.g.
type = "service_account"
project_id = "..."
private_key_id = "..."
private_key = "-----BEGIN PRIVATE KEY-----\n...\n-----END PRIVATE KEY-----\n"
client_email = "...@....iam.gserviceaccount.com"
client_id = "..."
token_uri = "https://oauth2.googleapis.com/token"
```

Use Sheets on Streamlit Cloud: its disk is temporary, so CSV logs there are lost when the app restarts.

## Docs

- `docs/design_note.md`: one-page design note (answer/ask/don't-know, sensitive handling, what wasn't built, scale, cost, AI usage)
- `docs/policy_gaps.md`: 17 ambiguities in the policy pack and the reading the bot uses for each
- `docs/sample_results.md`: actual bot answers to the test questions, with the score
- `docs/demo_script.md`: 5-minute demo script
- `docs/ai_usage.md`: what the AI coding assistant generated vs what I decided or changed

## Limitations

- The Employee ID is a stand-in for login; there's no real authentication.
- Leave balances aren't available. The bot gives the entitlement and points to PeopleHub.
- Keyword detection misses paraphrases and sarcasm; the LLM is the second layer. See the design note.
- Probation status is used as given in the roster (as of 15 Nov 2026).
