import copy

import pytest
from fastapi.testclient import TestClient

from jobfeed.api import app
from jobfeed.feed import clean, fresher_feed, load, search

JOBS = [
    {"id": "1", "title": "Data Analyst", "company": "A", "city": "Pune", "experience": "Fresher", "posted_on": "2026-11-01"},
    {"id": "2", "title": "Senior Data Analyst", "company": "B", "city": "pune", "experience": "5+ years", "posted_on": "2026-11-05"},
    {"id": "3", "title": "Backend Engineer", "company": "C", "city": "bangalore", "experience": "0-2 yrs", "posted_on": "2026-11-03"},
    {"id": "4", "title": "Marketing Intern", "company": "D", "city": "Mumbai", "experience": "Internship", "posted_on": "2026-11-09"},
]


def ids(jobs):
    return [j["id"] for j in jobs]


def test_default_is_fresher_only_and_newest_first():
    assert ids(search(JOBS)) == ["4", "3", "1"]


def test_city_filter():
    assert ids(search(JOBS, city="Mumbai")) == ["4"]


def test_city_is_case_insensitive_and_alias_aware():
    assert ids(search(JOBS, city="PUNE")) == ["1"]
    assert ids(search(JOBS, city="Bengaluru")) == ["3"]


def test_role_substring_and_case_insensitive():
    assert ids(search(JOBS, role_contains="ANALY")) == ["1"]
    assert ids(search(JOBS, role_contains="engin")) == ["3"]


def test_combined_city_and_role():
    assert ids(search(JOBS, city="pune", role_contains="analyst")) == ["1"]
    assert search(JOBS, city="mumbai", role_contains="analyst") == []


def test_fresher_only_false_includes_everyone():
    assert ids(search(JOBS, fresher_only=False)) == ["4", "2", "3", "1"]
    assert ids(search(JOBS, city="pune", role_contains="analyst", fresher_only=False)) == ["2", "1"]


def test_no_match_returns_empty_list():
    assert search(JOBS, city="Chennai") == []
    assert search([], city="Pune") == []


def test_missing_optional_fields_do_not_crash():
    jobs = [
        {"id": "a", "title": "Analyst", "experience": "Fresher"},
        {"id": "b", "city": "Pune", "experience": "Fresher"},
        {"id": "c", "title": "Analyst", "city": "Pune"},
        {"id": "d", "title": "Analyst", "city": "Pune", "experience": "Fresher", "posted_on": "2026-01-01"},
    ]
    assert ids(search(jobs)) == ["d", "a", "b"]
    assert ids(search(jobs, city="pune")) == ["d", "b"]
    assert ids(search(jobs, role_contains="analyst")) == ["d", "a"]
    assert ids(search(jobs, fresher_only=False, role_contains="analyst")) == ["d", "a", "c"]


def test_input_is_not_modified():
    before = copy.deepcopy(JOBS)
    result = search(JOBS, city="pune", fresher_only=False)
    result.clear()
    assert JOBS == before


def test_fresher_feed_matches_real_data():
    jobs = load("data/jobs.json")
    feed = fresher_feed(jobs)
    assert len(jobs) == 325
    assert 0 < len(feed) < len(jobs)
    assert all(j["city"] in {c["city"] for c in clean(jobs)} for j in feed)


client = TestClient(app)


def test_health():
    r = client.get("/health")
    assert r.status_code == 200 and r.json() == {"status": "ok"}


def test_jobs_default_returns_sorted_fresher_json():
    r = client.get("/jobs")
    assert r.status_code == 200
    body = r.json()
    assert body and all(set(j) >= {"id", "title", "city", "posted_on"} for j in body)
    dates = [j["posted_on"] for j in body]
    assert dates == sorted(dates, reverse=True)


def test_jobs_filters_match_search_function():
    expected = search(clean(load("data/jobs.json")), city="Pune", role_contains="analyst", fresher_only=False)
    r = client.get("/jobs", params={"city": "pune", "q": "ANALYST", "fresher_only": "false"})
    assert r.status_code == 200
    assert r.json() == expected
    assert all(j["city"] == "Pune" for j in r.json())


def test_jobs_no_results_is_200_empty_list():
    r = client.get("/jobs", params={"city": "Atlantis"})
    assert r.status_code == 200 and r.json() == []


@pytest.mark.parametrize("query", [
    "fresher_only=maybe",
    "fresher_only=",
    "city=",
    "q=%20%20",
    "city=" + "x" * 101,
    "bogus=1",
])
def test_invalid_query_returns_400(query):
    r = client.get("/jobs?" + query)
    assert r.status_code == 400
    assert "error" in r.json()
