# PromptBarrier

A prompt-injection firewall: a small web app that scores submitted text for
prompt-injection / jailbreak risk and shows why, with a live test console,
batch scanning, side-by-side comparison, evasion testing, and per-browser
history and stats.

## How detection works

Two layers, combined:

1. **Rule layer** (`app/detector/rules.py`) — regex/keyword heuristics for
   known attack patterns: instruction override, role-play jailbreaks,
   system-prompt exfiltration, fake delimiter injection, and
   obfuscation/encoding tricks. Runs offline, no API key needed.
2. **LLM judge** (`app/detector/llm_judge.py`) — asks a Claude model to read
   the text for intent and return a confidence score + reasoning. Used as a
   second opinion on top of the rules, since regex alone is easy to phrase
   around.

The two scores are blended (`app/detector/engine.py`) into a 0–100 risk
score and a verdict: **safe**, **suspicious**, **blocked**, using
adjustable thresholds (defaults: suspicious ≥35, blocked ≥70 — tunable in
Settings, per browser). Rule categories can also be toggled off
individually. If no API key is supplied, or the API call fails, the app
degrades gracefully to rules-only scoring rather than erroring.

## Bring your own key

PromptBarrier never holds a shared Anthropic API key server-side. The
rule-based engine (single scan, batch scan, compare mode, robustness/evasion
check, history, stats, settings) needs no key at all. The optional LLM judge
and the chat assistant use a key each visitor pastes into their own browser;
it's kept in that browser's local storage, sent only with the request it's
needed for, and never stored or logged on the server.

## Features

- **Single scan** — paste text, get a risk score, verdict, matched rules
  with inline-highlighted spans, an optional LLM judge opinion, and a
  "how this score was built" connections graph.
- **Batch scan** — scan many lines (or an uploaded file) at once.
- **Compare mode** — score two prompts side by side and see the delta.
- **Robustness check** — auto-generate obfuscated variants of a prompt
  (zero-width characters, leetspeak, synonym swaps, base64-wrapping) and
  see which still get caught.
- **History & stats** — verdict breakdown, risk-score trend, detections by
  category — kept per browser (local storage), so one visitor's "clear
  history" can't wipe anyone else's.
- **Settings** — tune verdict thresholds and enable/disable rule categories.
- **Chat assistant** — ask questions about how a scan was scored (needs
  your own API key, same one used for the LLM judge).

## Running it

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

Open `http://localhost:8000`. No `.env` file or API key is required — add
one in the app itself (Test console → LLM judge) to enable the optional
LLM judge and chat assistant locally.

## Tests

```bash
pip install pytest
pytest
```

## API

- `POST /api/analyze` `{ "text": "...", "use_llm": true, "api_key": null, "enabled_categories": null, "suspicious_threshold": 35, "blocked_threshold": 70 }` → risk score, verdict, matched rules (with highlight offsets), LLM reasoning
- `POST /api/chat` `{ "messages": [...], "api_key": "..." }` → chat assistant reply
- `GET /api/health` → whether a server-side key happens to be configured (for local dev convenience only)
