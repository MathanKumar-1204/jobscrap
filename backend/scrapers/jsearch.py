"""JSearch (RapidAPI): licensed access to Google for Jobs listings.

Google for Jobs indexes Indeed, Glassdoor, LinkedIn, Naukri, foundit, ZipRecruiter and company sites.
Glassdoor blocks direct requests from servers, so its jobs come from here instead.
(Indeed no longer shares its listings with Google for Jobs, so it cannot be covered this way.)
Needs JSEARCH_API_KEY (free tier on https://rapidapi.com/letscrape-6bRBa3QguO5/api/jsearch).

Each search costs one request per JSearch-backed source; identical concurrent requests are shared.
"""
from __future__ import annotations

import os
import threading
import time
from concurrent.futures import Future

from .base import Job, SearchParams, session, ts_to_iso, TIMEOUT

HOST = "jsearch.p.rapidapi.com"
COUNTRY_CODES = {"india": "in", "usa": "us", "uk": "gb", "canada": "ca", "australia": "au",
                 "germany": "de", "singapore": "sg", "uae": "ae"}
COUNTRY_NAMES = {"india": "India", "usa": "USA", "uk": "UK", "canada": "Canada", "australia": "Australia",
                 "germany": "Germany", "singapore": "Singapore", "uae": "UAE"}
JOB_TYPES = {"fulltime": "FULLTIME", "parttime": "PARTTIME", "contract": "CONTRACTOR", "internship": "INTERN"}
DATES = {1: "today", 3: "3days", 7: "week", 30: "month"}
PERIODS = {"HOUR": 2080, "DAY": 260, "WEEK": 52, "MONTH": 12, "YEAR": 1}

_lock = threading.Lock()
_calls: dict[str, tuple[float, Future]] = {}
_CACHE_SECONDS = 120


def api_key() -> str:
    return os.getenv("JSEARCH_API_KEY", "").strip()


def enabled() -> bool:
    return bool(api_key())


def _fetch(p: SearchParams, via: str = "") -> list[dict]:
    where = p.location or COUNTRY_NAMES.get(p.country, "")
    query = f"{p.query} in {where}" if where else p.query
    params = {
        # "via <site>" makes Google for Jobs return listings published on that site
        "query": f"{query} via {via}" if via else query,
        "page": "1",
        "num_pages": "1",  # each extra page costs another request from the monthly quota
        "country": COUNTRY_CODES.get(p.country, "in"),
    }
    if p.job_type in JOB_TYPES:
        params["employment_types"] = JOB_TYPES[p.job_type]
    if p.work_mode == "remote":
        params["work_from_home"] = "true"
    if p.posted_within:
        params["date_posted"] = next((v for d, v in DATES.items() if p.posted_within <= d), "month")
    r = session().get(f"https://{HOST}/search-v2", params=params, timeout=TIMEOUT + 10,
                      headers={"x-rapidapi-key": api_key(), "x-rapidapi-host": HOST})
    if r.status_code in (401, 403):
        raise RuntimeError("JSearch rejected the API key (check JSEARCH_API_KEY and your RapidAPI subscription)")
    if r.status_code == 429:
        raise RuntimeError("JSearch monthly quota used up")
    r.raise_for_status()
    data = r.json().get("data") or []
    return data.get("jobs", []) if isinstance(data, dict) else data


def fetch_shared(p: SearchParams, via: str = "") -> list[dict]:
    """Return the raw JSearch results for p, making at most one HTTP call for concurrent callers."""
    key = repr((p.query, p.location, p.country, p.job_type, p.work_mode, p.posted_within, via))
    with _lock:
        now = time.time()
        for k in [k for k, (t, _) in _calls.items() if now - t > _CACHE_SECONDS]:
            del _calls[k]
        entry = _calls.get(key)
        owner = entry is None
        if owner:
            fut: Future = Future()
            _calls[key] = (now, fut)
        else:
            fut = entry[1]
    if owner:
        try:
            fut.set_result(_fetch(p, via))
        except Exception as e:  # noqa: BLE001 - shared with the waiting threads
            fut.set_exception(e)
            with _lock:
                _calls.pop(key, None)
    return fut.result(timeout=TIMEOUT + 15)


def _to_job(d: dict, source: str, url: str | None = None) -> Job:
    period = PERIODS.get((d.get("job_salary_period") or "").upper(), 1)
    lo = d.get("job_min_salary")
    hi = d.get("job_max_salary")
    loc = d.get("job_location") or ", ".join(
        x for x in [d.get("job_city"), d.get("job_state"), d.get("job_country")] if x)
    posted = d.get("job_posted_at_datetime_utc") or ""
    return Job(
        title=d.get("job_title", ""),
        company=d.get("employer_name", ""),
        location=loc,
        url=url or d.get("job_apply_link") or d.get("job_google_link", ""),
        source=source,
        job_type=(d.get("job_employment_type") or "").replace("FULLTIME", "Full-time").replace(
            "PARTTIME", "Part-time").replace("CONTRACTOR", "Contract").replace("INTERN", "Internship"),
        remote=bool(d.get("job_is_remote")),
        salary_min=float(lo) * period if lo else None,
        salary_max=float(hi) * period if hi else None,
        currency=d.get("job_salary_currency") or "",
        posted_at=posted[:10] or ts_to_iso(d.get("job_posted_at_timestamp")),
        posted_text=d.get("job_posted_at") or "",
        description=d.get("job_description", ""),
        logo=d.get("employer_logo") or "",
    )


def jobs_from_publisher(p: SearchParams, publisher: str, label: str) -> list[Job]:
    """Listings that are published on one site (e.g. 'indeed'), linking to that site's page."""
    out = []
    for d in fetch_shared(p, via=label):
        options = d.get("apply_options") or []
        link = next((o.get("apply_link") for o in options if publisher in (o.get("publisher") or "").lower()), None)
        if not link and publisher in (d.get("job_publisher") or "").lower():
            link = d.get("job_apply_link")
        if link:
            out.append(_to_job(d, label, link))
    return out[: p.limit]


def google_jobs(p: SearchParams) -> list[Job]:
    if not enabled():
        raise RuntimeError("Add JSEARCH_API_KEY to the backend to enable Google Jobs")
    out = []
    for d in fetch_shared(p)[: p.limit * 2]:
        j = _to_job(d, d.get("job_publisher") or "Google Jobs")
        j.source = j.source.replace(".com", "").strip() or "Google Jobs"
        out.append(j)
    return out
