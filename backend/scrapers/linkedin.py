"""LinkedIn: the public (logged-out) jobs search endpoint, which returns HTML job cards."""
from urllib.parse import urlencode

from bs4 import BeautifulSoup

from .base import Job, SearchParams, parse_salary, session, TIMEOUT

JOB_TYPES = {"fulltime": "F", "parttime": "P", "contract": "C", "internship": "I", "temporary": "T"}
WORK_MODES = {"onsite": "1", "remote": "2", "hybrid": "3"}
EXPERIENCE = {"entry": "1,2", "mid": "3,4", "senior": "4,5,6"}
COUNTRY_NAMES = {"india": "India", "usa": "United States", "uk": "United Kingdom", "canada": "Canada",
                 "australia": "Australia", "germany": "Germany", "singapore": "Singapore", "uae": "United Arab Emirates"}


def search(p: SearchParams) -> list[Job]:
    q = {"keywords": p.query, "location": p.location or COUNTRY_NAMES.get(p.country, ""), "start": 0}
    if p.job_type in JOB_TYPES:
        q["f_JT"] = JOB_TYPES[p.job_type]
    if p.work_mode in WORK_MODES:
        q["f_WT"] = WORK_MODES[p.work_mode]
    if p.experience in EXPERIENCE:
        q["f_E"] = EXPERIENCE[p.experience]
    if p.posted_within:
        q["f_TPR"] = f"r{p.posted_within * 86400}"
    url = "https://www.linkedin.com/jobs-guest/jobs/api/seeMoreJobPostings/search?" + urlencode(q)
    r = session().get(url, timeout=TIMEOUT)
    if r.status_code == 429:
        raise RuntimeError("LinkedIn is rate-limiting requests, try again in a minute")
    r.raise_for_status()
    soup = BeautifulSoup(r.text, "html.parser")
    jobs = []
    for card in soup.select("div.base-card")[: p.limit]:
        def txt(sel):
            el = card.select_one(sel)
            return el.get_text(" ", strip=True) if el else ""

        link = card.select_one("a.base-card__full-link")
        time_el = card.select_one("time")
        salary = txt(".job-search-card__salary-info")
        lo, hi, cur = parse_salary(salary)
        logo = card.select_one("img.artdeco-entity-image")
        loc = txt(".job-search-card__location")
        jobs.append(
            Job(
                title=txt(".base-search-card__title"),
                company=txt(".base-search-card__subtitle"),
                location=loc,
                url=(link["href"].split("?")[0] if link else ""),
                source="LinkedIn",
                remote="remote" in loc.lower() or p.work_mode == "remote",
                salary_text=salary,
                salary_min=lo,
                salary_max=hi,
                currency=cur,
                posted_at=time_el.get("datetime") if time_el else None,
                posted_text=time_el.get_text(strip=True) if time_el else "",
                logo=(logo.get("data-delayed-url") or "") if logo else "",
                job_type=p.job_type,
            )
        )
    return [j for j in jobs if j.url and j.title]
