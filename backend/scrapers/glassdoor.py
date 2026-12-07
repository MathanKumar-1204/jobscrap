"""Glassdoor: parses job cards from the server-rendered search results page."""
import re

from bs4 import BeautifulSoup

from . import jsearch
from .base import Job, SearchParams, parse_salary, relative_to_iso, session, TIMEOUT

DOMAINS = {
    "india": "www.glassdoor.co.in",
    "usa": "www.glassdoor.com",
    "uk": "www.glassdoor.co.uk",
    "canada": "www.glassdoor.ca",
    "australia": "www.glassdoor.com.au",
    "germany": "www.glassdoor.de",
    "singapore": "www.glassdoor.sg",
    "uae": "www.glassdoor.com",
}


def _slug(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")


def _direct(p: SearchParams) -> list[Job]:
    domain = DOMAINS.get(p.country, DOMAINS["india"])
    kw = _slug(p.query) or "jobs"
    loc = _slug(p.location)
    # Glassdoor's SEO URLs encode the character ranges of the location and keyword parts.
    if loc:
        path = f"{loc}-{kw}-jobs-SRCH_IL.0,{len(loc)}_KO{len(loc) + 1},{len(loc) + 1 + len(kw)}.htm"
    else:
        path = f"{kw}-jobs-SRCH_KO0,{len(kw)}.htm"
    params = {}
    if p.posted_within:
        params["fromAge"] = p.posted_within
    if p.work_mode == "remote":
        params["remoteWorkType"] = 1
    r = session().get(f"https://{domain}/Job/{path}", params=params, timeout=TIMEOUT)
    if r.status_code == 403:
        raise RuntimeError("Glassdoor blocked the request (bot protection)")
    r.raise_for_status()
    soup = BeautifulSoup(r.text, "html.parser")
    jobs = []
    for li in soup.select("li[data-jobid]")[: p.limit]:
        title = li.select_one('[data-test="job-title"]')
        if not title:
            continue
        emp = li.select_one('[class*="EmployerProfile_compactEmployerName"]')
        loc_el = li.select_one('[data-test="emp-location"]')
        sal_el = li.select_one('[data-test="detailSalary"]')
        age_el = li.select_one('[data-test="job-age"]')
        desc_el = li.select_one('[data-test="descSnippet"]')
        logo = li.select_one("img")
        salary = sal_el.get_text(" ", strip=True) if sal_el else ""
        lo, hi, cur = parse_salary(salary)
        age = age_el.get_text(strip=True) if age_el else ""
        location = loc_el.get_text(" ", strip=True) if loc_el else ""
        jobs.append(
            Job(
                title=title.get_text(" ", strip=True),
                company=emp.get_text(" ", strip=True) if emp else "",
                location=location,
                url=title.get("href", ""),
                source="Glassdoor",
                remote="remote" in location.lower(),
                salary_text=salary,
                salary_min=lo,
                salary_max=hi,
                currency=cur,
                posted_text=age,
                posted_at=relative_to_iso(age + (" days" if age.endswith("d") else "")),
                description=desc_el.get_text(" ", strip=True) if desc_el else "",
                logo=logo.get("src", "") if logo else "",
            )
        )
    return jobs


def search(p: SearchParams) -> list[Job]:
    """Try Glassdoor directly; it often blocks servers, so fall back to its listings via JSearch."""
    if jsearch.enabled():  # the reliable route; the direct page is nearly always blocked
        return jsearch.jobs_from_publisher(p, "glassdoor", "Glassdoor")
    try:
        return _direct(p)
    except Exception as direct_error:
        if not jsearch.enabled():
            raise RuntimeError(
                "Glassdoor blocks direct requests from servers. Add JSEARCH_API_KEY to the backend "
                "to get Glassdoor jobs through Google for Jobs."
            ) from direct_error
        return jsearch.jobs_from_publisher(p, "glassdoor", "Glassdoor")
