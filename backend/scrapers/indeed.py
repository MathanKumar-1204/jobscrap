"""Indeed: reads the job-card JSON that Indeed embeds in its search results page."""
import json
import re
from urllib.parse import urlencode

from .base import Job, SearchParams, parse_salary, session, ts_to_iso, TIMEOUT

DOMAINS = {
    "india": "in.indeed.com",
    "usa": "www.indeed.com",
    "uk": "uk.indeed.com",
    "canada": "ca.indeed.com",
    "australia": "au.indeed.com",
    "germany": "de.indeed.com",
    "singapore": "sg.indeed.com",
    "uae": "ae.indeed.com",
}
JOB_TYPES = {"fulltime": "fulltime", "parttime": "parttime", "contract": "contract",
             "internship": "internship", "temporary": "temporary"}
REMOTE_ATTR = "032b3046-06a3-4876-8dfd-474eb5e7ed11"


def _direct(p: SearchParams) -> list[Job]:
    domain = DOMAINS.get(p.country, DOMAINS["india"])
    q = {"q": p.query, "l": p.location}
    if p.job_type in JOB_TYPES:
        q["jt"] = JOB_TYPES[p.job_type]
    if p.posted_within:
        q["fromage"] = str(p.posted_within)
    if p.work_mode == "remote":
        q["sc"] = f"0kf:attr({REMOTE_ATTR});"
    url = f"https://{domain}/jobs?{urlencode(q)}"
    r = session().get(url, timeout=TIMEOUT)
    r.raise_for_status()
    m = re.search(
        r'window\.mosaic\.providerData\["mosaic-provider-jobcards"\]=(\{.*?\});\s*window\.mosaic',
        r.text,
        re.S,
    )
    if not m:
        raise RuntimeError("Indeed blocked the request or changed its page layout")
    results = json.loads(m.group(1))["metaData"]["mosaicProviderJobCardsModel"]["results"]
    jobs = []
    for j in results[: p.limit]:
        sal = j.get("extractedSalary") or {}
        salary_text = (j.get("salarySnippet") or {}).get("text", "") or ""
        lo, hi, cur = parse_salary(salary_text)
        if sal.get("min"):
            mult = {"HOURLY": 2080, "DAILY": 260, "WEEKLY": 52, "MONTHLY": 12}.get(sal.get("type", ""), 1)
            lo, hi = sal["min"] * mult, (sal.get("max") or sal["min"]) * mult
        jobs.append(
            Job(
                title=j.get("title") or j.get("displayTitle", ""),
                company=j.get("company", ""),
                location=j.get("formattedLocation", ""),
                url=f"https://{domain}/viewjob?jk={j.get('jobkey')}",
                source="Indeed",
                job_type=", ".join(j.get("jobTypes") or []),
                remote=bool(j.get("remoteLocation")),
                salary_text=salary_text,
                salary_min=lo,
                salary_max=hi,
                currency=cur or (j.get("salarySnippet") or {}).get("currency", ""),
                posted_at=ts_to_iso(j.get("pubDate")),
                posted_text=j.get("formattedRelativeTime", ""),
                description=j.get("snippet", ""),
            )
        )
    return jobs


def search(p: SearchParams) -> list[Job]:
    """Indeed has no public API, blocks most server traffic and no longer feeds Google for Jobs,
    so the direct page is the only route. It works from some networks (often home connections)."""
    try:
        return _direct(p)
    except Exception as e:
        raise RuntimeError(
            "Indeed blocked this server (bot protection). Indeed has no public API, so its jobs "
            "can't be fetched here; many of the same openings appear via LinkedIn and Google Jobs."
        ) from e
