"""
llm.py - the ONLY file that talks to the LLM provider.

Public function:
    ask_llm(system_prompt, history, user_message) -> dict

It returns the validated structured answer (see prompts.py section 9) plus
token usage. Two providers are implemented with identical inputs/outputs:
  - Groq   (_call_groq)   - open-weight models, default openai/gpt-oss-120b
  - Gemini (_call_gemini) - Google Gemini Flash
Pick one with LLM_PROVIDER=groq|gemini in .env / st.secrets.

Reliability:
  - The model is forced to reply in JSON matching RESPONSE_SCHEMA.
  - We still validate the JSON ourselves (never trust the model blindly).
  - On an API error or bad JSON we retry once; if that also fails we return
    a safe fallback that points the employee to their HRBP.
"""

import json
import time

from config import get_setting
from prompts import COVERED_VALUES, FLAG_TYPES, TOPICS

PROVIDER = (get_setting("LLM_PROVIDER", "groq") or "groq").strip().lower()

MODEL = get_setting("GEMINI_MODEL", "gemini-3.8-flash")
THINKING_LEVEL = get_setting("GEMINI_THINKING_LEVEL", "low")  # low = faster/cheaper

GROQ_MODEL = get_setting("GROQ_MODEL") or "openai/gpt-oss-120b"
GROQ_REASONING_EFFORT = get_setting("GROQ_REASONING_EFFORT", "low")  # gpt-oss: low|medium|high
# Groq limits are per model (free tier: 8,000 tokens/min, 200,000 tokens/day each).
# When the main model is rate-limited, the retry goes to this model instead.
GROQ_FALLBACK_MODEL = get_setting("GROQ_FALLBACK_MODEL") or "openai/gpt-oss-20b"
# The smaller fallback model needs more reasoning to stay accurate: in testing,
# gpt-oss-20b at "low" asked for a city already given; at "medium" it was correct.
GROQ_FALLBACK_REASONING_EFFORT = get_setting("GROQ_FALLBACK_REASONING_EFFORT", "medium")

# JSON schema the model must follow. Gemini enforces this server-side.
RESPONSE_SCHEMA = {
    "type": "object",
    "properties": {
        "answer": {"type": "string"},
        "policy_sections_cited": {"type": "array", "items": {"type": "string"}},
        "topic": {"type": "string", "enum": TOPICS},
        "flag_type": {"type": "string", "enum": FLAG_TYPES},
        "needs_followup": {"type": "boolean"},
        "covered": {"type": "string", "enum": COVERED_VALUES},
    },
    "required": ["answer", "policy_sections_cited", "topic", "flag_type",
                 "needs_followup", "covered"],
}

_client = None       # Gemini client, created on first use (importing never needs a key)
_groq_client = None  # Groq client, created on first use


def _get_client():
    global _client
    if _client is None:
        from google import genai  # imported lazily so Groq-only setups don't need it
        api_key = get_setting("GEMINI_API_KEY")
        if not api_key:
            raise RuntimeError("GEMINI_API_KEY is not set (.env or st.secrets).")
        _client = genai.Client(api_key=api_key)
    return _client


def _get_groq_client():
    global _groq_client
    if _groq_client is None:
        from groq import Groq
        api_key = get_setting("GROQ_API_KEY")
        if not api_key:
            raise RuntimeError("GROQ_API_KEY is not set (.env or st.secrets).")
        # max_retries: the SDK backs off and honours Groq's retry-after on 429s,
        # which matters on the free tier (8,000 tokens/minute).
        _groq_client = Groq(api_key=api_key, max_retries=2)
    return _groq_client


def _is_rate_limit(error: Exception) -> bool:
    return getattr(error, "status_code", None) == 429 or "rate_limit" in str(error).lower()


def _call_groq(system_prompt: str, history: list, user_message: str, model: str = None):
    """Send one request to Groq (OpenAI-compatible chat API).
    Returns (raw_text, usage_dict) - same shape as _call_gemini."""
    messages = [{"role": "system", "content": system_prompt}]
    for msg in history:
        role = "assistant" if msg["role"] == "assistant" else "user"
        messages.append({"role": role, "content": msg["content"]})
    messages.append({"role": "user", "content": user_message})

    model = model or GROQ_MODEL
    kwargs = dict(
        model=model,
        messages=messages,
        temperature=0,
        # Strict structured output: Groq enforces the schema server-side.
        response_format={
            "type": "json_schema",
            "json_schema": {
                "name": "hr_answer",
                "strict": True,
                "schema": {**RESPONSE_SCHEMA, "additionalProperties": False},
            },
        },
    )
    if model.startswith("openai/gpt-oss"):
        kwargs["reasoning_effort"] = (GROQ_FALLBACK_REASONING_EFFORT
                                      if model == GROQ_FALLBACK_MODEL and model != GROQ_MODEL
                                      else GROQ_REASONING_EFFORT)

    response = _get_groq_client().chat.completions.create(**kwargs)
    u = response.usage
    details = getattr(u, "completion_tokens_details", None)
    thinking = getattr(details, "reasoning_tokens", 0) if details else 0
    usage = {
        "input_tokens": u.prompt_tokens or 0,
        "output_tokens": (u.completion_tokens or 0) - (thinking or 0),
        "thinking_tokens": thinking or 0,
    }
    return response.choices[0].message.content, usage


def _call_gemini(system_prompt: str, history: list, user_message: str):
    """Send one request to Gemini. Returns (raw_text, usage_dict).

    history is a list of {"role": "user"|"assistant", "content": str}.
    Gemini calls the assistant role "model".
    """
    from google.genai import types
    contents = []
    for msg in history:
        role = "model" if msg["role"] == "assistant" else "user"
        contents.append(types.Content(role=role, parts=[types.Part(text=msg["content"])]))
    contents.append(types.Content(role="user", parts=[types.Part(text=user_message)]))

    response = _get_client().models.generate_content(
        model=MODEL,
        contents=contents,
        config=types.GenerateContentConfig(
            system_instruction=system_prompt,
            temperature=0,  # we want the same answer every time, not creativity
            response_mime_type="application/json",
            response_json_schema=RESPONSE_SCHEMA,
            thinking_config=types.ThinkingConfig(thinking_level=THINKING_LEVEL),
        ),
    )
    u = response.usage_metadata
    usage = {
        "input_tokens": u.prompt_token_count or 0,
        "output_tokens": u.candidates_token_count or 0,
        "thinking_tokens": u.thoughts_token_count or 0,
    }
    return response.text, usage


def _validate(data) -> dict:
    """Check the parsed JSON has every field with an allowed value.
    Raises ValueError if anything is wrong."""
    if not isinstance(data, dict):
        raise ValueError("not a JSON object")
    if not isinstance(data.get("answer"), str) or not data["answer"].strip():
        raise ValueError("empty answer")
    if not isinstance(data.get("policy_sections_cited"), list):
        raise ValueError("policy_sections_cited is not a list")
    if data.get("topic") not in TOPICS:
        raise ValueError(f"bad topic: {data.get('topic')}")
    if data.get("flag_type") not in FLAG_TYPES:
        raise ValueError(f"bad flag_type: {data.get('flag_type')}")
    if not isinstance(data.get("needs_followup"), bool):
        raise ValueError("needs_followup is not a boolean")
    if data.get("covered") not in COVERED_VALUES:
        raise ValueError(f"bad covered: {data.get('covered')}")
    return data


def fallback_answer(contact_line: str) -> dict:
    """Safe reply used when the LLM fails twice. Never contains policy numbers."""
    return {
        "answer": ("Sorry, I couldn't process that just now. Please try again in a "
                   f"minute, or reach out to {contact_line}."),
        "policy_sections_cited": [],
        "topic": "other",
        "flag_type": "none",
        "needs_followup": False,
        "covered": "none",
        "error": True,
    }


def ask_llm(system_prompt: str, history: list, user_message: str,
            contact_line: str = "HR Helpdesk (hr.help@kavach.example)") -> dict:
    """Ask the LLM; return a validated dict. Tries twice, then falls back."""
    total_usage = {"input_tokens": 0, "output_tokens": 0, "thinking_tokens": 0}
    last_error = None

    use_fallback = False
    for attempt in range(2):  # first try + one retry
        try:
            if PROVIDER == "gemini":
                model_used = MODEL
                raw_text, usage = _call_gemini(system_prompt, history, user_message)
            else:
                model_used = GROQ_FALLBACK_MODEL if use_fallback else GROQ_MODEL
                raw_text, usage = _call_groq(system_prompt, history, user_message, model_used)
            for key in total_usage:
                total_usage[key] += usage[key]
            data = _validate(json.loads(raw_text))
            data["usage"] = total_usage
            data["error"] = False
            data["model"] = model_used
            return data
        except Exception as e:  # API error, rate limit, bad JSON, failed validation
            last_error = e
            print(f"[llm] attempt {attempt + 1} failed: {e}")
            # Rate-limited on the main Groq model -> retry on the fallback model,
            # which has its own separate quota.
            if PROVIDER != "gemini" and _is_rate_limit(e) and GROQ_FALLBACK_MODEL != GROQ_MODEL:
                use_fallback = True
                print(f"[llm] rate limit on {GROQ_MODEL}; retrying on {GROQ_FALLBACK_MODEL}")
                continue
            time.sleep(2)  # small pause helps with brief rate-limit spikes

    result = fallback_answer(contact_line)
    result["usage"] = total_usage
    result["error_detail"] = str(last_error)
    return result
