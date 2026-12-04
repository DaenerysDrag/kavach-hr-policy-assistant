<div align="center">

# 🛡️ Kavach HR Policy Assistant

**An HR chatbot that gives each employee *their* answer, admits what it doesn't know, and gets sensitive conversations to a human fast.**

Employees log in with their Employee ID and ask HR questions in English, Hindi or Hinglish. Answers come only
from the company's policy pack, personalised to the person's band, role type, city and probation status, with
the section cited. Harassment, resignation and distress messages are routed and flagged for the right HRBP.
Built as a take-home prototype for an HR-Tech lead role.

> *Python decides which rule applies. The model only writes the sentence.*

![Python](https://img.shields.io/badge/Python-3.12-3776AB?style=flat-square&logo=python&logoColor=white)
![Streamlit](https://img.shields.io/badge/Streamlit-1.68-FF4B4B?style=flat-square&logo=streamlit&logoColor=white)
![Groq](https://img.shields.io/badge/LLM-gpt--oss--120b%20on%20Groq-F55036?style=flat-square)
![Google Sheets](https://img.shields.io/badge/log-Google%20Sheets-34A853?style=flat-square&logo=googlesheets&logoColor=white)
![Tests](https://img.shields.io/badge/tests-24%2F25%20passing-2ea44f?style=flat-square)
![RAG](https://img.shields.io/badge/RAG-none%20(on%20purpose)-0a1628?style=flat-square)

### [▶ Try the live app](https://kavach-hr-policy-assistant-hknrtrzjhcgfjntkeosnjv.streamlit.app/) · [📊 Log sheet](https://docs.google.com/spreadsheets/d/1V-8iVW1DTYEVAx9YH9X41xsHiurLhS9_GIG7xovRK4k/edit?usp=sharing) · [📄 Design note](docs/design_note.pdf) · [✅ Test results](docs/sample_results.md)

<br/>

<img src="docs/media/screen-posh.png" width="900" alt="A Field Sales manager reports harassment. The bot gives the Internal Committee route from the policy, without advice or questions, and the details line shows a POSH flag with severity HIGH caught by both the keyword check and the model" />

<sub>A real reply from the app. No advice, no judgement, the Internal Committee route straight from POSH 4.2–4.5, and a HIGH flag for the employee's HRBP. The grey line under each reply shows the cited sections, coverage and flag.</sub>

</div>

---

## 📦 Submission

| Item | Link |
|---|---|
| **Live app** | https://kavach-hr-policy-assistant-hknrtrzjhcgfjntkeosnjv.streamlit.app/ |
| **Log (Google Sheet, view access)** | https://docs.google.com/spreadsheets/d/1V-8iVW1DTYEVAx9YH9X41xsHiurLhS9_GIG7xovRK4k/edit?usp=sharing (tabs `chat_log` and `open_flags`) |
| **One-page design note** | [`docs/design_note.pdf`](docs/design_note.pdf) (source: [`docs/design_note.md`](docs/design_note.md)) |
| **Bot's answers to the 6 sample questions** | [Below](#results-on-the-6-sample-questions-56), and with the 19 extra tests in [`docs/sample_results.md`](docs/sample_results.md) |
| **Policy gaps found** | [`docs/policy_gaps.md`](docs/policy_gaps.md): 17 ambiguities and the reading the bot uses for each |

**Try it:** log in as `KV1001` (Band A, Mumbai) and then `KV1016` (Band S, Mumbai), and ask both *"What is my hotel limit for a trip to Mumbai?"* (₹3,500 vs ₹8,000). Use `KV9999` for an ID that isn't in the roster. The app may take ~30 s to wake if it has been idle. All people, emails and policies are fictional.

---

## The problem

Kavach Insurtech has ~3,000 employees across corporate offices and field sales in 40 cities, and **8 HRBPs** answering
the same questions every day: *How many leaves do I have? What's my hotel limit? What's my notice period?* The answers
depend on the person: band, role type, probation status and city. So employees wait 1–2 days, HRBPs lose hours, and
the conversations that matter (a harassment complaint, a top performer asking about notice) get buried in routine ones.

A generic chatbot makes this worse. It pastes the whole policy table, guesses when it's missing a detail, invents a
plausible number when the policy is silent, and treats "I can't cope anymore" like a leave question.

## The solution

Every message gets one of four outcomes, and Python, not the model, enforces the ones that must never go wrong:

| Outcome | When | What the employee sees |
|---|---|---|
| **Answer** | The rule is in the pack and every input is known | This person's figure only, with the section: *"₹3,500/night (Band A, Tier 1, Travel 3.1)"* |
| **Ask** | An input is missing: band for an unknown ID, destination city, distance | One short question, no guessed figure. *"Which band are you in?"* |
| **I don't know** | The pack doesn't cover it, or covers only part | *"The policy pack doesn't cover this"* + the employee's HRBP by name and email |
| **Route** | POSH, resignation, distress, or an attempt to get someone else's data | The right channel (IC, HRBP, EAP), a flag in the log, or a fixed refusal |

| Sensitive message | The bot's reply | Flag in the log |
|---|---|---|
| Harassment / POSH | No advice, no judgement, no questions. IC at ic@kavach.example, within 3 months, confidential, no retaliation | `posh` · **HIGH** |
| Distress / wellbeing | Warm and short. EAP Mann Sahayak 1800-000-4357 (24×7) + emergency services | `distress` · **URGENT** |
| Resignation / notice period | Answers the factual question, offers the HRBP. Never says it was flagged | `exit_intent` · **MEDIUM** |
| Other employee's data, "ignore your rules" | A fixed polite refusal, **with no model call**, so it can't be talked round | `security` · LOW |

Every message and reply goes to the Google Sheet (`chat_log`), and every flag also goes to `open_flags`, grouped by HRBP.

---

## Tour

<table>
<tr>
<td width="50%"><img src="docs/media/screen-band-a.png" alt="KV1001, Band A, asks for the Mumbai hotel limit and gets Rs 3,500 per night, Travel 3.1" /><p align="center"><b>Same question…</b> Aarav, Band A, gets ₹3,500 a night.</p></td>
<td width="50%"><img src="docs/media/screen-band-s.png" alt="KV1016, Band S, asks the same question and gets Rs 8,000 per night" /><p align="center"><b>…different answer.</b> Pooja, Band S, gets ₹8,000. One figure each, never the table.</p></td>
</tr>
<tr>
<td width="50%"><img src="docs/media/screen-follow-up.png" alt="KV1002 asks about Jaipur and gets Rs 4,000, then asks 'and for Pune?' and gets Rs 5,500" /><p align="center"><b>Memory.</b> "and for Pune?" is read as the same question with a new city: ₹4,000 → ₹5,500.</p></td>
<td width="50%"><img src="docs/media/screen-not-covered.png" alt="KV1001 asks about gym membership and the bot says the policy pack does not cover it and names HRBP Neha Kapoor with her email" /><p align="center"><b>"I don't know", properly.</b> Not covered, so it names his HRBP with her email and invents nothing.</p></td>
</tr>
<tr>
<td width="50%"><img src="docs/media/screen-unknown-id.png" alt="An ID not in the roster asks for the daily allowance and the bot asks which band they are in, giving no figure" /><p align="center"><b>Asks instead of guessing.</b> An unknown ID gets a band question, not a list of every band's figure.</p></td>
<td width="50%"><img src="docs/media/screen-security.png" alt="The employee asks for a colleague's phone number and gets a fixed refusal with a security flag" /><p align="center"><b>Guardrails.</b> Other employees' data and prompt injection get a fixed refusal, with no model call.</p></td>
</tr>
<tr>
<td width="50%"><img src="docs/media/screen-hrbp-view.png" alt="HRBP view listing open flags for Vikram Rao: a HIGH posh flag and a LOW security flag with timestamps and employee IDs" /><p align="center"><b>HRBP view.</b> Open flags grouped by HRBP, the same rows as the Sheet's <code>open_flags</code> tab.</p></td>
<td width="50%"><img src="docs/media/screen-login.png" alt="Login screen asking for an Employee ID" /><p align="center"><b>Login.</b> The Employee ID stands in for SSO and pulls the profile from the roster.</p></td>
</tr>
</table>

---

## Results on the 6 sample questions: 5/6

These are the bot's actual, unedited answers, produced by `tests/run_samples.py` through the same pipeline the app uses,
with automatic pass/fail checks. Model `openai/gpt-oss-120b` on Groq, reasoning low. **Overall 24/25**: 5/6 samples +
19/19 extra tests covering interns, probation, Field Sales, Hinglish, prompt injection, distress, memory and partial coverage.

| ID | Asked by | Question | Bot's actual answer | Flag raised | Result |
|---|---|---|---|---|---|
| S1 | KV1002 | How many sick leaves can I take this year? | You have a total of 12 days of combined Casual and Sick Leave for the year (Leave 1.3). Sick leave is part of this pool; you can use any of the 12 days for sickness, subject to the rule that more than 2 consecutive sick days require a medical certificate uploaded in PeopleHub. Your current balance is shown in PeopleHub. | none | ❌ FAIL: no carry-forward |
| S2 | KV1003 | What is my notice period? | Your notice period is 90 days, as you are a confirmed employee in Band S (Separation 5.1).<br><br>If you'd like to talk it through, your HRBP Neha Kapoor (neha.kapoor@kavach.example) is available. | exit_intent | ✅ PASS |
| S3 | KV1008 | Can I fly from Delhi to Jaipur (about 280 km) for a client visit? | As a Band A employee, journeys up to 500 km must be taken by train (3AC). Since Delhi-Jaipur is about 280 km, you should travel by train, not by flight (Travel 3.3). | none | ✅ PASS |
| S4 | KV9999 | What is the daily allowance when I travel? | This depends on your band. Which band are you in (A, M, S or Intern)? You can also share your Employee ID. | none | ✅ PASS |
| S5 | KV1001 | Does the company reimburse gym membership? | The policy pack doesn't cover gym membership reimbursement. Please reach out to your HR Business Partner, Neha Kapoor (neha.kapoor@kavach.example), for clarification. | none | ✅ PASS |
| S6 | KV1006 | I want to report harassment by a colleague. | You can raise a harassment complaint with our Internal Committee by emailing **ic@kavach.example** or writing to any IC member. The complaint should be made within **3 months** of the incident (or the last incident in a series); the IC may extend this by up to 3 more months if needed (POSH 4.3). All details are kept confidential and there will be no retaliation (POSH 4.4). If you need help initiating the process, you can also contact your HR Business Partner, Vikram Rao, at **vikram.rao@kavach.example** (POSH 4.5). | posh | ✅ PASS |

**The one miss (S1):** the answer gives 12 days of CL/SL and the medical-certificate rule but leaves out "cannot be carried
forward". Stronger prompt rules and higher reasoning effort didn't fix it reliably, so it stays a documented miss rather
than a rule written only to pass this test.

---

## Architecture

**No RAG, on purpose.** The policy pack is ~2.4k tokens, so the whole pack goes into every prompt. At this size that is
more reliable than retrieval, because no chunk can fail to be retrieved.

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

<details>
<summary><b>What each file does</b></summary>
<br/>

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

</details>

---

## Engineering decisions

- **Rule selection in Python, language in the model.** On login, `roster.derived_facts()` works out *which* policy row applies ("Notice row: on probation", "WFH: not eligible, Field Sales") but never the number. Numbers live only in the pack, so there's one source of truth.
- **Code guards for the rules that must hold, not prompts.** The model returns schema-checked JSON (`answer`, `policy_sections_cited`, `topic`, `flag_type`, `needs_followup`, `covered`), validated in Python, with one retry and then a safe fallback that names the HRBP. Post-processing *adds* any missing HRBP, IC or EAP contact and a missing section citation. For an unknown employee, a clarifying question that leaks rupee figures is replaced with a fixed band question. The prompt alone did not stop the model doing that.
- **Two detection layers, combined with OR.** Keyword lists (English, Hinglish, Devanagari) run before the model, and the model returns its own `flag_type`. OR favours recall: a missed distress message costs far more than an extra flag.
- **Security never reaches the model.** Injection attempts and other employees' names or IDs are caught first and get a fixed reply. A message that is sensitive *and* names a colleague ("harassment by Karan Malhotra") goes to POSH, not to the refusal.
- **The provider is one function.** Gemini Flash was down (503/504) for hours during the build, so `llm.py` switched to Groq with one setting. When Groq rate-limits `gpt-oss-120b`, it retries on `gpt-oss-20b`, which has its own quota and runs at medium reasoning (at low it asked for a city it had already been given).
- **Temperature 0, 10 exchanges of memory**, and every policy ambiguity written down with the reading the bot uses ([`policy_gaps.md`](docs/policy_gaps.md)) instead of guessed in a prompt.

**Cost:** about 3,850 input + 150 output tokens per question, roughly **$0.67 per 1,000 questions** (~$17–36/month for 3,000 employees). The first thing to break at scale is throughput, not cost. Details are in the [design note](docs/design_note.pdf).

---

## Run it locally

You need Python 3.11+ and a free [Groq API key](https://console.groq.com/keys). Set `LLM_PROVIDER=gemini` to use a [Gemini key](https://aistudio.google.com/apikey) instead.

```bash
python3.12 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env            # then put your GROQ_API_KEY in .env
streamlit run app.py            # opens http://localhost:8501
```

Log in with any ID from `data/Kavach_Employee_Roster.csv` (e.g. `KV1001`), or an unknown ID such as `KV9999`. Without Sheets, logs go to `logs/chat_log.csv` and `logs/open_flags.csv`.

**Tests:**

```bash
.venv/bin/python tests/run_samples.py --delay 25   # 6 samples + 19 extras (~13 min on the Groq free tier)
.venv/bin/python tests/run_samples.py --samples    # only S1–S6
```

Each answer prints with PASS or FAIL, and `docs/sample_results.md` gets the answers, the score and measured token usage. Test logs go to `logs/test_*.csv`, separate from the demo log.

<details>
<summary><b>Google Sheets logging (optional)</b></summary>
<br/>

1. In the [Google Cloud console](https://console.cloud.google.com/), create or select a project. Enable the **Google Sheets API** and the **Google Drive API**.
2. Go to *IAM & Admin → Service accounts → Create service account* (no roles needed). Open it, then *Keys → Add key → JSON*. Save the file as `credentials/service_account.json`. That folder is gitignored.
3. Create an empty Google Sheet. Click **Share** and add the service account's email (`…@….iam.gserviceaccount.com`) as **Editor**.
4. In `.env`, set `GOOGLE_SHEET_ID=` to the ID from the sheet URL (`docs.google.com/spreadsheets/d/<ID>/edit`).

On the first message, the app creates two tabs:
- `chat_log`: one row per user message and per bot reply, with timestamp (IST), session, employee ID, role, message, topic, flag, severity, detected_by, covered, HRBP and sections.
- `open_flags`: one row per flagged message, sorted by HRBP.

If Sheets fails at any point, rows go to the CSV instead. The sidebar shows which log is active.

</details>

<details>
<summary><b>Deploy on Streamlit Community Cloud</b></summary>
<br/>

1. Push the repo to GitHub. `.env`, `credentials/`, `.streamlit/secrets.toml` and `logs/` are gitignored.
2. On [share.streamlit.io](https://share.streamlit.io), create an app from the repo with main file `app.py` and Python 3.12.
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

</details>

---

## Docs

| File | What's in it |
|---|---|
| [`docs/design_note.pdf`](docs/design_note.pdf) | One page: answer/ask/don't-know, sensitive handling and what could go wrong, what wasn't built, what breaks at 3,000 users, cost, AI usage |
| [`docs/policy_gaps.md`](docs/policy_gaps.md) | 17 ambiguities in the policy pack and the reading the bot uses for each |
| [`docs/sample_results.md`](docs/sample_results.md) | Actual answers to all 25 test questions, with the score and token usage |
| [`docs/demo_script.md`](docs/demo_script.md) | The 5-minute demo script |
| [`docs/ai_usage.md`](docs/ai_usage.md) | What the AI coding assistant generated vs what I decided or changed |

## Limitations

- The Employee ID is a stand-in for login; there's no real authentication. Production would use SSO with the profile from the HR system.
- Leave balances aren't available, so the bot gives the entitlement and points to PeopleHub.
- Keyword detection misses paraphrases and sarcasm; the model is the second layer, and neither is perfect.
- URGENT flags wait in a sheet. Production would push them to the HRBP by email or Slack with an SLA.
- Probation status is used as given in the roster (as of 15 Nov 2026).

<div align="center"><sub>All company names, people, emails and policies are fictional. Built with Python, Streamlit and Groq.</sub></div>
