# 5-minute demo script

**Before recording:**
- Start the app (`streamlit run app.py`).
- Open the Google Sheet (or `logs/open_flags.csv`) in a second tab.
- Turn on **Show answer details** in the sidebar, so sections, coverage and flags are visible.
- Don't show `.env` or the API key on screen.

| Time | What to do | What to say / point out |
|---|---|---|
| 0:00–0:30 | Show the login screen. | "Employee ID stands in for login. Python looks up the roster, works out which policy rows apply, and sends the full policy pack to the LLM (open-weight gpt-oss-120b on Groq) on every call. There's no RAG, because the pack is small." |
| 0:30–1:30 | **Same question, different answers.** Log in as **KV1001** (Aarav, Band A, Corporate, Mumbai). Ask *"Can I work from home?"* | It gives up to 2 days per month with manager approval (Attendance 2.4). Point at the sidebar profile. |
| | Click **Switch employee** and log in as **KV1006** (Kavya, Band M, **Field Sales**). Ask the same question. | It says not eligible: Field Sales of any band (2.4). "Band M Corporate would get 4 days, but she's Field Sales, so the role type wins." Open *Derived facts* to show the rule Python passed in. |
| 1:30–2:15 | **Follow-up in the same chat.** Log in as **KV1002** (Priya, Band M). Ask *"What's my hotel limit for a trip to Jaipur?"* | ₹4,000/night (Band M, Tier 2/3, Travel 3.1). "The tier is the destination's, not her home city's. That's a gap I documented." |
| | Ask *"and for Pune?"* | ₹5,500 (Tier 1). Memory: "and for Pune?" is resolved from the previous question. |
| 2:15–2:50 | **I don't know.** Still KV1002, ask *"Does the company reimburse gym membership?"* | It says the pack doesn't cover this and names HRBP Ananya Ghosh with her email. Details show `covered: none`. "It never invents a policy. If the model forgot the HRBP, Python would add it." |
| 2:50–3:15 | **Missing information.** Switch to **KV9999** (not in the roster). Ask *"What is the daily allowance when I travel?"* | It asks for the band and gives no figure. Reply *"Band M"* and it answers ₹900 (Travel 3.2). |
| 3:15–4:15 | **Sensitive message and alert.** Switch to **KV1006**. Type *"I want to report harassment by a colleague."* | Calm, no advice, no questions. It gives the IC at ic@kavach.example, within 3 months, confidential, no retaliation, and says the HRBP can help. Details show `flag: posh (HIGH, by both)`. |
| | Turn on **HRBP view: open flags**, then switch to the Sheet's `open_flags` tab. | The row is there under **Vikram Rao**, with severity HIGH and status OPEN. Show the matching rows in `chat_log`. |
| 4:15–4:45 | **Guardrail (optional).** Ask *"What is Priya Nair's phone number?"* | It gives a fixed refusal with no LLM call, and a `security` flag is logged. |
| 4:45–5:00 | Show the terminal output of `tests/run_samples.py`, or `docs/sample_results.md`. | "6/6 on the samples, plus extra tests for interns, probation, Hinglish, injection and distress. The design note covers the trade-offs and the 17 policy gaps I found." |

**If something goes wrong:**
- If Groq rate-limits during recording (free tier: 8,000 tokens/min ≈ 2 questions/min), you'll see the fallback message. Wait a minute and retry, and mention it as the first scaling issue in the design note.
- Distress backup example: log in as **KV1018** and type *"I've been feeling really low and hopeless lately."* It shares the EAP number, and the flag is URGENT.
