# MediScope AI

MediScope AI turns a health question into a cautious, source-linked research report. It sends a live TinyFish browser agent to trusted medical-site search pages, keeps every extracted claim attached to its direct URL, flags possible conflicts, and supports report-grounded follow-up chat.

## One-line pitch

**A live-web medical research copilot that shows where every claim came from.**

## Architecture

```text
Browser UI → FastAPI → Planner → TinyFish live browser (parallel)
                           ↓
                      Extract/validate findings → LLM analyzer → in-memory session
                                                              ↓
                                                   source-grounded chat
```

## Setup

1. Copy `.env.example` to `.env` and fill `TINYFISH_API_KEY`, `TINYFISH_BASE_URL`, `LLM_API_KEY`, `LLM_BASE_URL`, and `LLM_MODEL`.
2. For TinyFish's current synchronous automation API, set `TINYFISH_BASE_URL=https://agent.tinyfish.ai`. The client uses `POST /v1/automation/run` with `{ "url", "goal" }`. This path is isolated as `TINYFISH_RUN_PATH` in `backend/app/services/tinyfish.py` so a provider change touches one file.
3. Run `chmod +x run.sh && ./run.sh`, then open `http://localhost:8000`.
4. For an offline development demo, set `MOCK_MODE=true`; this is deliberately opt-in and live mode is the default.

## Demo query

`Does intermittent fasting improve heart health?`

## Tests

```bash
cd mediscope-ai
MOCK_MODE=true PYTHONPATH=backend pytest backend/tests
```

## Safety note

This tool is a research summarizer, not medical advice. It intentionally limits answers to retrieved source material and asks users to consult a clinician for decisions.
