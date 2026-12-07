# job-feed-starter

A small Python job feed. `jobfeed/feed.py` cleans `data/jobs.json` (325 fictional posts) into a fresher feed
and provides `search()`; `jobfeed/api.py` exposes it as a FastAPI service.

## Prerequisites
Python 3.9+ and pip.

## Install
```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
```

## Run the tests
```bash
pytest -q
```

## Start the server
Run from the repository root:
```bash
uvicorn jobfeed.api:app --reload --port 8000
```

## API
Posts are deduplicated and city names normalized (e.g. `bangalore` -> `Bengaluru`) before searching.
Results are sorted newest first (`posted_on`).

| Endpoint | Description |
|---|---|
| `GET /health` | `{"status": "ok"}` |
| `GET /jobs` | Search jobs; returns a JSON array of job objects |

`GET /jobs` query parameters (all optional):

| Param | Meaning |
|---|---|
| `city` | Case-insensitive city match (aliases like `Bangalore` work) |
| `q` | Case-insensitive substring match on the job title |
| `fresher_only` | `true` (default) or `false` (also accepts `1/0/yes/no`) |

`city` and `q`, if present, must be 1-100 non-blank characters. Invalid values or unknown parameters
return HTTP 400 with `{"error": "..."}`. A search with no matches returns 200 and `[]`.

```bash
curl "http://127.0.0.1:8000/jobs?city=Pune&q=analyst"
```
```json
[{"id": "J156", "title": "Data Analyst", "company": "Acme Labs", "city": "Pune",
  "experience": "0-2 yrs", "posted_on": "2026-11-13", "url": "https://jobs.example.com/156"}]
```
`curl "http://127.0.0.1:8000/jobs?fresher_only=maybe"` -> `400 {"error": "'fresher_only' must be true or false"}`

## Python usage
```python
from jobfeed.feed import load, clean, search
search(clean(load()), city="Pune", role_contains="analyst", fresher_only=False)
```
