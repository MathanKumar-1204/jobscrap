"""Runs every selected source in parallel, then filters, de-duplicates and sorts the results."""
from __future__ import annotations

import time
from concurrent.futures import ThreadPoolExecutor, wait
from datetime import date, timedelta

from . import glassdoor, indeed, jsearch, linkedin, remote_boards
from .base import Job, SearchParams
from .company_sites import COMPANIES, make_searcher

# id -> (label, kind, function)
SOURCES: dict[str, tuple[str, str, callable]] = {
    "indeed": ("Indeed", "board", indeed.search),
    "linkedin": ("LinkedIn", "board", linkedin.search),
    "glassdoor": ("Glassdoor", "board", glassdoor.search),
    "googlejobs": ("Google Jobs (Naukri, foundit…)", "board", jsearch.google_jobs),
    "remotive": ("Remotive", "remote-board", remote_boards.remotive),
    "remoteok": ("RemoteOK", "remote-board", remote_boards.remoteok),
    "jobicy": ("Jobicy", "remote-board", remote_boards.jobicy),
    "arbeitnow": ("Arbeitnow", "remote-board", remote_boards.arbeitnow),
}
for _name in COMPANIES:
    SOURCES[_name.lower()] = (_name, "company", make_searcher(_name))

DEFAULT_SOURCES = ["linkedin", "glassdoor", "remotive", "accenture", "nvidia",
                   "salesforce", "adobe", "intel"]
SOURCE_DEADLINE = 25  # seconds; slow sources are reported as timed out

_EXPERIENCE_WORDS = {
    "entry": ["intern", "junior", "jr", "graduate", "fresher", "entry", "trainee", "associate"],
    "senior": ["senior", "sr", "lead", "principal", "staff", "manager", "head", "architect", "director"],
}
_TYPE_WORDS = {
    "fulltime": ["full", "permanent"],
    "parttime": ["part"],
    "contract": ["contract", "freelance"],
    "internship": ["intern"],
    "temporary": ["temp"],
}


NEEDS_KEY = {"googlejobs"}


def list_sources() -> list[dict]:
    has_key = jsearch.enabled()
    out = []
    for k, v in SOURCES.items():
        available = has_key or k not in NEEDS_KEY
        if available:
            out.append({"id": k, "label": v[0], "kind": v[1],
                        "default": k in DEFAULT_SOURCES or (k in NEEDS_KEY and has_key)})
    return out


def _keep(job: Job, p: SearchParams) -> bool:
    title = job.title.lower()
    if p.company and p.company.lower() not in job.company.lower():
        return False
    if p.work_mode == "remote" and not job.remote and "remote" not in job.location.lower():
        return False
    if p.work_mode == "onsite" and job.remote:
        return False
    if p.work_mode == "hybrid" and "hybrid" not in (job.location + job.title + job.description).lower() \
            and job.source not in ("LinkedIn",):
        return False
    if p.job_type and job.job_type:
        words = _TYPE_WORDS.get(p.job_type, [])
        if words and not any(w in job.job_type.lower() for w in words):
            return False
    if p.experience in _EXPERIENCE_WORDS:
        tokens = set(title.replace(",", " ").replace("-", " ").replace(".", " ").split())
        if p.experience == "entry" and tokens & set(_EXPERIENCE_WORDS["senior"]):
            return False
        if p.experience == "senior" and tokens & set(_EXPERIENCE_WORDS["entry"]):
            return False
    if p.salary_only and not (job.salary_min or job.salary_max):
        return False
    if p.min_salary and (job.salary_max or job.salary_min):
        if (job.salary_max or job.salary_min) < p.min_salary:
            return False
    if p.posted_within and job.posted_at:
        try:
            if date.fromisoformat(job.posted_at[:10]) < date.today() - timedelta(days=p.posted_within + 1):
                return False
        except ValueError:
            pass
    return True


def run_search(p: SearchParams) -> dict:
    ids = [s for s in (p.sources or DEFAULT_SOURCES) if s in SOURCES]
    started = time.time()
    status: dict[str, dict] = {}
    jobs: list[Job] = []

    pool = ThreadPoolExecutor(max_workers=max(1, len(ids)))
    futures = {pool.submit(SOURCES[i][2], p): i for i in ids}
    done, pending = wait(futures, timeout=SOURCE_DEADLINE)
    for f in done:
        sid = futures[f]
        try:
            found = f.result()
            kept = [j for j in found if _keep(j, p)]
            for j in kept:
                j.found_in = [sid]
            jobs.extend(kept)
            status[sid] = {"ok": True, "found": len(found), "kept": len(kept)}
        except Exception as e:  # one broken source must never break the whole search
            msg = str(e)[:240]
            status[sid] = {"ok": False, "error": msg, "setup": "JSEARCH_API_KEY" in msg,
                           "blocked": "blocked this server" in msg}
    for f in pending:
        status[futures[f]] = {"ok": False, "error": "timed out"}
    pool.shutdown(wait=False, cancel_futures=True)

    # De-duplicate the same role posted on several boards; prefer the entry with more data.
    # Postings from the same source are never merged (companies reuse titles for separate openings).
    def score(j: Job) -> int:
        return bool(j.salary_min) + bool(j.posted_at) + bool(j.description) + 2 * (j.source_type == "company")

    def merge_into(winner: Job, other: Job):
        winner.found_in = winner.found_in + [s for s in other.found_in if s not in winner.found_in]

    best: dict[tuple, Job] = {}
    by_url: dict[str, Job] = {}
    for j in jobs:
        if j.url in by_url:
            merge_into(by_url[j.url], j)
            continue
        by_url[j.url] = j
        key = (j.title.lower(), j.company.lower(), j.location.lower()[:20])
        cur = best.get(key)
        if cur and cur.source == j.source:
            best[key + (j.url,)] = j
        elif not cur:
            best[key] = j
        elif score(j) > score(cur):
            merge_into(j, cur)
            best[key] = j
        else:
            merge_into(cur, j)
    words = [w for w in p.role.lower().split() if len(w) > 1]

    def relevance(j: Job) -> int:
        return sum(w in j.title.lower() for w in words)

    unique = sorted(best.values(), key=lambda j: (relevance(j), j.posted_at or "0000"), reverse=True)
    # Chip counts = openings shown for that source after de-duplication (matches the source filter).
    for sid, st in status.items():
        if st.get("ok"):
            st["kept"] = sum(sid in j.found_in for j in unique)

    return {
        "count": len(unique),
        "jobs": [j.to_dict() for j in unique],
        "sources": {sid: {"label": SOURCES[sid][0], **st} for sid, st in status.items()},
        "took_ms": int((time.time() - started) * 1000),
    }
