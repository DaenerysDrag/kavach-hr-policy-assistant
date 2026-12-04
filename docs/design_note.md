# Kavach HR Policy Assistant: design note

**Approach.** Python handles every part where correctness can be checked: who the user is, which policy row applies, safety checks, required contacts and logging. The LLM (open-weight `gpt-oss-120b` on Groq; Gemini Flash is a one-setting alternative) handles the language: understanding the question and writing the reply. There is no RAG. The whole policy pack (~2.4k tokens) is sent with every call, which is more reliable than retrieval at this size because a missed chunk can't cause a wrong answer.

**1. Answer, ask, or "I don't know".** On login, Python looks up the roster and works out *rule selectors* rather than numbers. Examples: "Notice row: On probation (any band)", "WFH: not eligible (Field Sales, 2.4)", "Intern: no travel/DA/WFH rule → not covered". Numbers live only in the pack, so there's one source of truth. The model must reply as schema-checked JSON (`answer, policy_sections_cited, topic, flag_type, needs_followup, covered`), and Python validates it (retry once, then a safe fallback that names the HRBP).
- **Answer:** the rule is in the pack and every input is known. It gives this employee's figure only, with a section citation.
- **Ask:** an input is missing, such as band for an unknown ID, destination city for a hotel limit, or distance for travel mode. It asks one short question (`needs_followup`). Band-independent rules (CL/SL 12 days) are answered straight away. The last 10 exchanges are kept as memory, so "and for Pune?" works.
- **I don't know:** `covered = none/partial`. It says what the pack doesn't cover and names the HRBP. Python appends the HRBP name and email if the model left them out. 17 known gaps are listed in `policy_gaps.md` along with the fixed reading the bot uses.
- **Code guards, not prompts, for the rules that must hold:** Python adds a section citation when the reply omits one, and for an unknown employee it replaces any clarifying question that quotes rupee figures with a fixed "which band are you in?". The prompt alone did not stop the model doing that. **Result: 24/25** on the 6 samples plus 19 extra tests (`sample_results.md`); the one miss is S1 omitting "no carry-forward".

**2. Sensitive messages.** There are two layers combined with OR, which favours recall:
- **Keyword/regex lists** in English, Hinglish and Devanagari, checked before the LLM.
- **The LLM's own `flag_type`.**

Then:
- POSH → IC route (ic@kavach.example, 3 months, confidential, no retaliation), HIGH.
- Exit → factual answer plus a neutral offer to talk to the HRBP, MEDIUM. The employee is never told about the flag.
- Distress → EAP 1800-000-4357, plus emergency services/helpline, URGENT.

Python checks that the required contact is in the reply, and every flag is written to `open_flags`, grouped by HRBP. Security attempts (prompt injection, another employee's ID or name, "my colleague's phone") get a **fixed refusal with no LLM call**, so nobody can talk the bot out of it. A message that is sensitive *and* names a colleague ("harassment by Karan Malhotra") goes to POSH, not to the refusal.

**What could go wrong:**
- Keywords miss paraphrases, sarcasm, typos and code-mixed slang ("I'm done with this place").
- The LLM layer catches some of these, but not reliably.
- False positives ("stress test", "POSH policy question") raise flags that cost HRBP time. We accept that trade.
- A distress message in a language we don't cover could get only a normal answer.
- Rows are logged verbatim, so the Sheet needs strict access control.

**3. Not built, on purpose.**
- **RAG or a vector DB:** not needed at 2.4k tokens, and it adds retrieval misses.
- **WhatsApp:** the brief values logic over channel.
- **Real authentication:** the Employee ID is a stand-in. Anyone can type any ID.
- **Live leave balances:** we give the entitlement and point to PeopleHub.
- **Fine-tuning and a multi-agent setup:** not needed at this size.

**4. What breaks first with 3,000 users on day one:**
1. **The LLM free tier.** Groq's free tier allows 8,000 tokens/min and each question uses ~3.8k, so about 2 questions per minute for the whole company; beyond that come 429s, then fallback answers. Provider outages are real too: Gemini returned 503/504 for hours during this build. This happened during testing: the 200k-tokens/day limit ran out. *Built:* on a 429, `llm.py` now retries on `gpt-oss-20b` (separate quota, run at medium reasoning because at low it asked for a city it had been given). *Next:* paid tier, a queue with backoff, and failover to Gemini.
2. **Google Sheets write quota** (~60 writes/min per user) and a growing sheet. *Fix:* Postgres/BigQuery for the log, with a Sheet or Looker view for HRBPs.
3. **No real authentication**, so anyone can read anyone's personalised answers. *Fix:* SSO (Google/Azure AD), with the profile taken from the HRMS instead of a CSV.
4. **Alerts aren't pushed.** URGENT flags wait in a sheet. *Fix:* email or Slack the HRBP on URGENT/HIGH, with an SLA.

**5. Cost per 1,000 questions** (Groq `openai/gpt-oss-120b`, list price $0.15 per 1M input and $0.60 per 1M output tokens; one report says Groq raised it to $0.33/$0.71 on 1 Dec 2026, so both are shown):
- **Measured per call:** about **3,850 input + 150 output** tokens (output includes ~40 reasoning tokens at low effort), from `docs/sample_results.md`. Input dominates because the whole pack goes in every call.
- **Working:** 1,000 × (3,850 × $0.15 + 150 × $0.60) / 1M ≈ **$0.67 per 1,000 questions** (≈ **$1.38** at the higher reported price).
- **Security refusals cost $0** because they skip the LLM.
- **At scale:** 3,000 employees × 2 questions/week ≈ 26k questions/month ≈ **$17–36/month**.
- **Prompt caching** of the fixed prefix (rules + pack, ~3.7k of the 3.85k input tokens) is billed at half price on Groq, cutting the input cost by up to ~half.
- **The real constraint is throughput, not cost:** the free tier's 8,000 tokens/min fits ~2 questions/min, so day one needs the paid tier (see 4.1).

**6. AI coding tools.** Claude Code generated the code, tests and first drafts of the docs from my written spec (architecture, rules, test list). I reviewed and changed the decisions recorded in `docs/ai_usage.md`: the hotel destination-city reading, the guard ordering for POSH vs security, and the demo pairs.
