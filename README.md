# PromptBarrier

A prompt-injection firewall: a small web app that scores submitted text for
prompt-injection / jailbreak risk and shows why, with a live test console,
a scan history, and aggregate stats.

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
score and a verdict: **safe** (≤34), **suspicious** (35–69), **blocked**
(≥70). If no `ANTHROPIC_API_KEY` is set, or the API call fails, the app
degrades gracefully to rules-only scoring rather than erroring.

## Running it

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env   # fill in ANTHROPIC_API_KEY to enable the LLM judge
uvicorn app.main:app --reload
```

Open `http://localhost:8000`.

## Tests

```bash
pip install pytest
pytest
```

## API

- `POST /api/analyze` `{ "text": "...", "use_llm": true }` → risk score, verdict, matched rules, LLM reasoning
- `GET /api/history?limit=50` → recent scans
- `GET /api/stats` → totals, block rate, detections by category
- `GET /api/health` → whether the LLM judge is configured
