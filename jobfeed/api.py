"""HTTP API for the job feed. Run with: uvicorn jobfeed.api:app"""
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from jobfeed.feed import clean, load, search

DATA_PATH = Path(__file__).resolve().parent.parent / "data" / "jobs.json"
ALLOWED_PARAMS = {"city", "q", "fresher_only"}
MAX_TEXT_LENGTH = 100
TRUE_VALUES = {"true", "1", "yes"}
FALSE_VALUES = {"false", "0", "no"}

app = FastAPI(title="Job feed")
_jobs = clean(load(DATA_PATH))


def _bad_request(message):
    return JSONResponse({"error": message}, status_code=400)


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/jobs")
def list_jobs(request: Request):
    params = request.query_params
    unknown = sorted(set(params) - ALLOWED_PARAMS)
    if unknown:
        return _bad_request(f"unknown query parameter(s): {', '.join(unknown)}")

    text = {}
    for name in ("city", "q"):
        if name in params:
            value = params[name].strip()
            if not value or len(value) > MAX_TEXT_LENGTH:
                return _bad_request(f"'{name}' must be 1-{MAX_TEXT_LENGTH} characters")
            text[name] = value

    raw = params.get("fresher_only", "true").strip().lower()
    if raw in TRUE_VALUES:
        fresher_only = True
    elif raw in FALSE_VALUES:
        fresher_only = False
    else:
        return _bad_request("'fresher_only' must be true or false")

    return search(_jobs, city=text.get("city"), role_contains=text.get("q"), fresher_only=fresher_only)
