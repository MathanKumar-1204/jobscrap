"""Official company career sites.

Most large employers host careers on an applicant-tracking system with a public JSON API:
  * Workday     (Accenture, NVIDIA, Salesforce, Adobe, Intel, HP, PwC, Mastercard, ...)
  * Greenhouse  (Stripe, Airbnb, ...)
  * Lever       (Palantir, ...)
Add a company by appending one line to COMPANIES.
"""
from .base import Job, SearchParams, relative_to_iso, session, TIMEOUT

COUNTRY_NAMES = {"india": "India", "usa": "United States", "uk": "United Kingdom", "canada": "Canada",
                 "australia": "Australia", "germany": "Germany", "singapore": "Singapore", "uae": "UAE"}

# name -> (ats, config)
COMPANIES: dict[str, tuple[str, dict]] = {
    "Accenture": ("workday", {"tenant": "accenture", "wd": "wd103", "site": "AccentureCareers"}),
    "NVIDIA": ("workday", {"tenant": "nvidia", "wd": "wd5", "site": "NVIDIAExternalCareerSite"}),
    "Salesforce": ("workday", {"tenant": "salesforce", "wd": "wd12", "site": "External_Career_Site"}),
    "Adobe": ("workday", {"tenant": "adobe", "wd": "wd5", "site": "external_experienced"}),
    "Intel": ("workday", {"tenant": "intel", "wd": "wd1", "site": "External"}),
    "HP": ("workday", {"tenant": "hp", "wd": "wd5", "site": "ExternalCareerSite"}),
    "PwC": ("workday", {"tenant": "pwc", "wd": "wd3", "site": "Global_Experienced_Careers"}),
    "Mastercard": ("workday", {"tenant": "mastercard", "wd": "wd1", "site": "CorporateCareers"}),
    "Stripe": ("greenhouse", {"board": "stripe"}),
    "Airbnb": ("greenhouse", {"board": "airbnb"}),
    "Palantir": ("lever", {"board": "palantir"}),
}


def _matches(p: SearchParams, *texts: str) -> bool:
    hay = " ".join(texts).lower()
    words = [w for w in p.role.lower().split() if len(w) > 1]
    return all(w in hay for w in words) if words else True


def _loc_ok(p: SearchParams, location: str) -> bool:
    loc = location.lower()
    want = (p.location or COUNTRY_NAMES.get(p.country, "")).lower()
    if p.work_mode == "remote" and "remote" in loc:
        return True
    if p.country == "usa" and not p.location:
        return any(x in loc for x in ("united states", "usa", "us-", "us,", ", us", "remote in us"))
    return not want or want in loc


def _workday(name: str, cfg: dict, p: SearchParams) -> list[Job]:
    base = f"https://{cfg['tenant']}.{cfg['wd']}.myworkdayjobs.com"
    api = f"{base}/wday/cxs/{cfg['tenant']}/{cfg['site']}/jobs"
    body = {"appliedFacets": {}, "limit": min(p.limit, 20), "offset": 0,
            # Workday's text search matches locations too; fall back to the country when no city is given.
            "searchText": " ".join(x for x in [p.role, p.location or COUNTRY_NAMES.get(p.country, "")] if x)}
    r = session().post(api, json=body, timeout=TIMEOUT)
    r.raise_for_status()
    jobs = []
    for j in r.json().get("jobPostings", []):
        path = j.get("externalPath", "")
        loc = j.get("locationsText") or ""
        if not loc:  # Accenture-style: location lives in the URL path or bullet fields
            bullets = [b for b in j.get("bulletFields", []) if not any(c.isdigit() for c in b)]
            loc = bullets[0] if bullets else path.split("/")[2].replace("---", ", ").replace("-", " ") if path.count("/") >= 2 else ""
        jobs.append(
            Job(
                title=j.get("title", ""),
                company=name,
                location=loc,
                url=f"{base}/en-US/{cfg['site']}{path}",
                source=name,
                source_type="company",
                remote="remote" in (j.get("remoteType", "") + loc).lower(),
                posted_text=j.get("postedOn", ""),
                posted_at=relative_to_iso(j.get("postedOn", "")),
            )
        )
    return jobs


def _greenhouse(name: str, cfg: dict, p: SearchParams) -> list[Job]:
    r = session().get(f"https://boards-api.greenhouse.io/v1/boards/{cfg['board']}/jobs", timeout=TIMEOUT)
    r.raise_for_status()
    jobs = []
    for j in r.json().get("jobs", []):
        loc = (j.get("location") or {}).get("name", "")
        if not (_matches(p, j.get("title", "")) and _loc_ok(p, loc)):
            continue
        jobs.append(Job(title=j.get("title", ""), company=name, location=loc, url=j.get("absolute_url", ""),
                        source=name, source_type="company", remote="remote" in loc.lower(),
                        posted_at=(j.get("updated_at") or "")[:10] or None))
    return jobs[: p.limit]


def _lever(name: str, cfg: dict, p: SearchParams) -> list[Job]:
    r = session().get(f"https://api.lever.co/v0/postings/{cfg['board']}?mode=json", timeout=TIMEOUT)
    r.raise_for_status()
    jobs = []
    for j in r.json():
        cat = j.get("categories") or {}
        loc = cat.get("location", "")
        if not (_matches(p, j.get("text", ""), cat.get("team", "")) and _loc_ok(p, loc)):
            continue
        jobs.append(Job(title=j.get("text", ""), company=name, location=loc, url=j.get("hostedUrl", ""),
                        source=name, source_type="company", job_type=cat.get("commitment", ""),
                        remote=j.get("workplaceType") == "remote" or "remote" in loc.lower(),
                        description=j.get("descriptionPlain", ""),
                        posted_at=None))
    return jobs[: p.limit]


HANDLERS = {"workday": _workday, "greenhouse": _greenhouse, "lever": _lever}


def make_searcher(name: str):
    ats, cfg = COMPANIES[name]

    def run(p: SearchParams) -> list[Job]:
        return HANDLERS[ats](name, cfg, p)

    return run
