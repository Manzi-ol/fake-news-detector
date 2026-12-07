# Fake News Detector

> Project #54 - [Manzi's 100 GitHub Projects Roadmap](https://github.com/Manzi-ol)

A transparent, rule-based credibility check. Paste an article and get a score,
a label, a confidence value and the exact reasons behind the result. No black
box, no training data, no API key needed.

## Features

- Caps ratio, all-caps words and punctuation intensity
- Clickbait phrase detection
- Urgency and "share before it is deleted" language
- Sourcing hints that raise credibility ("according to", "study published")
- Vague attribution detection ("sources say", "people are saying")
- Score 0-100, label, confidence and itemised reasons
- Python CLI and Flask JSON API
- Optional LLM second opinion when `OPENAI_API_KEY` is set

This is a heuristic writing-style checker, not a fact checker. It cannot verify
claims and should never be the only reason you trust or reject a story.

## Install and run

```bash
python -m venv .venv
.venv\Scripts\activate        # Windows
source .venv/bin/activate      # macOS / Linux
pip install -r requirements.txt
python app.py
```

Open http://127.0.0.1:5000.

## CLI

```bash
python detector.py --text "SHOCKING!!! You won't believe this miracle cure"
python detector.py --file article.txt --json
type article.txt | python detector.py
```

Exit code is `0` for a completed analysis and `2` for bad input.

## API

`POST /api/analyze`

```json
{"text": "According to a study published in a medical journal, ..."}
```

Response:

```json
{
  "score": 8,
  "label": "likely credible",
  "confidence": 75,
  "reasons": [{"signal": "sourcing", "detail": "2 sourcing hint(s)", "points": -14}],
  "features": {"words": 42, "caps_ratio": 0.02, "clickbait_hits": []}
}
```

Set `"use_ai": true` to include an optional LLM review when a key is configured.

## Test

```bash
python -m unittest -v
```

## Layout

| File | Purpose |
|------|---------|
| `detector.py` | Heuristics and CLI |
| `app.py` | Flask API and UI |
| `templates/index.html` | Web UI |
| `test_detector.py` | Tests |

---

Built by [Manzi](https://github.com/Manzi-ol) - Phase 3: AI-Powered.

## Deploy

[![Deploy to Render](https://render.com/images/deploy-to-render-button.svg)](https://render.com/deploy?repo=https://github.com/Manzi-ol/fake-news-detector)

The repo ships a `render.yaml` blueprint, a `Procfile`, and a `Dockerfile`, so it can run on any container host:

```bash
docker build -t fake-news-detector .
docker run -p 8000:8000 -e PORT=8000 fake-news-detector
```
