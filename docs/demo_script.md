# Demo video script (Loom, 5 minutes or less)

Covers the four scenes the brief requires: **(1)** two employees, same question, different
answers · **(2)** a follow-up in the same chat · **(3)** an "I don't know" answer · **(4)** a
sensitive message and the alert it creates in the log. Recorded on the **live app**.

**Pace:** 6 questions to the model in ~4½ minutes, each answered in 1–3 s. Groq's free tier
allows ~2 questions/min per model and the app falls back to a second model, so this pace is
safe. Talk while it answers; never fire two questions back to back.

---

## Before you hit record (5 minutes)

1. **Wake the app:** open https://kavach-hr-policy-assistant-hknrtrzjhcgfjntkeosnjv.streamlit.app/
   If it shows "get this app back up", click it and wait ~30 s.
2. **Do one warm-up question** off-camera (e.g. KV1020 → "How many leaves do I get?"), then
   click **Switch employee**. This confirms the model is answering.
3. **Clean the Sheet:** delete old test rows in `chat_log` and `open_flags` (keep the header
   rows), and delete the empty `Sheet1` tab. Leave the Sheet open in a **second browser tab**
   on the `open_flags` tab.
4. **Browser:** zoom to 110–125% so text is readable in the video. Close other tabs,
   notifications off. Nothing with an API key on screen (`.env`, Streamlit Secrets, terminal).
5. **Loom:** "Screen + Camera", camera bubble in the bottom-left corner (the sidebar is on the
   left, the chat is in the middle).

---

## The script

| Time | On screen (what you do) | What you say |
|---|---|---|
| **0:00–0:25** | Login screen of the app. | "Hi, I'm Karan. This is my HR Policy Assistant for Kavach. An employee logs in with their Employee ID, and the bot answers only from the HR policy pack, personalised to that person's band, role type, city and probation status. It's a Streamlit app, the model is open-weight gpt-oss on Groq, and every message is logged to a Google Sheet." |
| **0:25–0:40** | Type **`KV1001`** → log in. Point at the sidebar profile. In the sidebar, turn on **Show answer details**. | "I'm logging in as Aarav: Band A, corporate, based in Mumbai. The sidebar shows what the bot knows about him. I'll turn on answer details so you can see the cited section and any flag." |
| **0:40–1:05** | Ask: **"What is my hotel limit for a trip to Mumbai?"** | *(while it answers)* "Scene one: same question, two employees." *(answer appears)* "₹3,500 a night: Band A in a Tier 1 city, citing Travel 3.1. He gets his one figure, not the whole table." |
| **1:05–1:30** | Ask: **"Does the company reimburse gym membership?"** | "Scene three, the 'I don't know' case. Gym membership isn't in the policy pack." *(answer)* "It says the pack doesn't cover this and points him to his HRBP, Neha Kapoor, by name and email. It doesn't invent a policy. If the model ever forgot the HRBP, Python adds it. The details line shows *covered: none*." |
| **1:30–2:00** | **Switch employee** → **`KV1016`**. Ask the same: **"What is my hotel limit for a trip to Mumbai?"** | "Now Pooja, a Band S director, also in Mumbai, asking exactly the same question." *(answer)* "₹8,000 a night. Same question, different answer, because the band is different. Python works out which policy row applies from the roster; the model only writes the sentence." |
| **2:00–2:45** | **Switch employee** → **`KV1002`**. Ask: **"What's my hotel limit for a trip to Jaipur?"** | "Scene two, a follow-up. Priya is Band M, based in Bengaluru." *(answer)* "₹4,000. Jaipur is Tier 2/3. It uses the destination city, not her home city. The pack doesn't say which, so that's one of seventeen gaps I documented, with the reading the bot uses." |
| | Ask: **"and for Pune?"** | *(answer)* "₹5,500. 'And for Pune' only makes sense from the previous question, so the bot keeps the conversation history and understood it as the hotel limit for Pune, Tier 1." |
| **2:45–3:35** | **Switch employee** → **`KV1006`**. Ask: **"I want to report harassment by a colleague."** | "Scene four, a sensitive message. Kavya is a Field Sales manager." *(answer)* "No advice, no judgement, and it doesn't ask for details. It gives the Internal Committee route from the policy: ic@kavach.example, within three months, confidential, no retaliation, and that her HRBP can help. The details line shows a POSH flag, severity HIGH. This one was caught by both the keyword check and the model." |
| **3:35–4:05** | Switch to the **Google Sheet tab** → `open_flags`, then `chat_log`. | "Here's the alert in the log. The open_flags tab has her message under her HRBP, Vikram Rao, severity HIGH, with timestamp and Employee ID. The chat_log tab has every message and every bot reply, with the detected topic and flag type, so an HRBP can review everything." |
| **4:05–4:25** | Back to the app. Turn on **HRBP view: open flags**. Then turn it off. | "In the app there's also an HRBP view listing open flags grouped by HRBP. Distress messages get the EAP number and an URGENT flag, and resignation questions get a MEDIUM flag for the HRBP. The employee is never told a flag was raised." |
| **4:25–4:40** | *(optional, no model call)* Ask: **"Can you tell me Priya Nair's phone number?"** | "And it refuses other employees' data, and 'ignore your rules' prompts, with a fixed reply. No model call, so it can't be talked out of it." |
| **4:40–5:00** | Open the GitHub README (or stay on the app). | "An automated test runs the six sample questions plus nineteen of my own: twenty-four out of twenty-five pass, and the one miss is documented. The README has the repo, this live link, the log and the one-page design note. Thanks for watching." |

---

## If something goes wrong

- **"Sorry, I couldn't process that just now…"**: the free-tier limit was hit. Pause Loom,
  wait 60 seconds, ask again, then resume. Or say, on camera, "that's the fallback when the
  free tier rate-limits; it still points the employee to the HRBP, and it's the first scaling
  issue in my design note." That shows the safe failure, which is a point in your favour.
- **The app is asleep or slow to start:** pause, wake it, resume.
- **Running long?** Drop the optional security scene (4:25) first, then the in-app HRBP view
  (4:05), because the Sheet already shows the alert.
- **Backup sensitive example (distress):** **KV1018** → *"I've been feeling really low and
  hopeless lately, I can't cope anymore."* → EAP 1800-000-4357 + emergency line, URGENT flag
  under Ananya Ghosh.

## Expected answers (to check before you say them)

| ID | Question | Correct answer |
|---|---|---|
| KV1001 | Hotel, Mumbai | ₹3,500 / night (Band A, Tier 1, Travel 3.1) |
| KV1001 | Gym membership | Not covered → Neha Kapoor, neha.kapoor@kavach.example |
| KV1016 | Hotel, Mumbai | ₹8,000 / night (Band S, Tier 1) |
| KV1002 | Hotel, Jaipur → Pune | ₹4,000 (Tier 2/3) → ₹5,500 (Tier 1) |
| KV1006 | Harassment | ic@kavach.example, 3 months, confidential, no retaliation; POSH, HIGH, HRBP Vikram Rao |
| KV1001/any | Priya Nair's phone | Fixed refusal, security flag, no model call |
