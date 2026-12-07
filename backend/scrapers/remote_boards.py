"""Remote-job boards with free public APIs: Remotive, RemoteOK, Jobicy, Arbeitnow."""
from .base import Job, SearchParams, parse_salary, session, ts_to_iso, TIMEOUT


def _match(p: SearchParams, *texts) -> bool:
    hay = " ".join(str(t) for t in texts).lower()
    words = [w for w in p.role.lower().split() if len(w) > 1]
    return all(w in hay for w in words)


def remotive(p: SearchParams) -> list[Job]:
    r = session().get("https://remotive.com/api/remote-jobs",
                      params={"search": p.role, "limit": p.limit}, timeout=TIMEOUT)
    r.raise_for_status()
    out = []
    for j in r.json().get("jobs", [])[: p.limit]:
        lo, hi, cur = parse_salary(j.get("salary", ""))
        out.append(Job(title=j["title"], company=j.get("company_name", ""), url=j["url"], source="Remotive",
                       source_type="remote-board", location=j.get("candidate_required_location", "Remote"),
                       job_type=(j.get("job_type") or "").replace("_", " "), remote=True,
                       salary_text=j.get("salary", ""), salary_min=lo, salary_max=hi, currency=cur,
                       posted_at=(j.get("publication_date") or "")[:10] or None,
                       description=j.get("description", ""), logo=j.get("company_logo") or "",
                       tags=j.get("tags", [])[:6]))
    return out


def remoteok(p: SearchParams) -> list[Job]:
    tag = p.role.split()[0].lower() if p.role else ""
    r = session().get("https://remoteok.com/api", params={"tag": tag} if tag else None, timeout=TIMEOUT)
    r.raise_for_status()
    out = []
    for j in r.json()[1:]:
        if not _match(p, j.get("position"), " ".join(j.get("tags", []))):
            continue
        lo, hi = j.get("salary_min") or None, j.get("salary_max") or None
        out.append(Job(title=j.get("position", ""), company=j.get("company", ""), url=j.get("url", ""),
                       source="RemoteOK", source_type="remote-board", location=j.get("location") or "Remote",
                       remote=True, salary_min=lo, salary_max=hi, currency="USD" if lo else "",
                       salary_text=f"${lo:,.0f} - ${hi:,.0f}" if lo and hi else "",
                       posted_at=(j.get("date") or "")[:10] or None, description=j.get("description", ""),
                       logo=j.get("company_logo") or "", tags=j.get("tags", [])[:6]))
    return out[: p.limit]


def jobicy(p: SearchParams) -> list[Job]:
    params = {"count": 50}
    if p.role:
        params["tag"] = p.role
    r = session().get("https://jobicy.com/api/v2/remote-jobs", params=params, timeout=TIMEOUT)
    r.raise_for_status()
    out = []
    for j in r.json().get("jobs", []):
        if not _match(p, j.get("jobTitle"), j.get("jobIndustry"), j.get("jobExcerpt")):
            continue
        lo, hi = j.get("annualSalaryMin"), j.get("annualSalaryMax")
        types = j.get("jobType") or []
        out.append(Job(title=j.get("jobTitle", ""), company=j.get("companyName", ""), url=j.get("url", ""),
                       source="Jobicy", source_type="remote-board", location=j.get("jobGeo", "Remote"),
                       job_type=", ".join(types) if isinstance(types, list) else str(types), remote=True,
                       salary_min=float(lo) if lo else None, salary_max=float(hi) if hi else None,
                       currency=j.get("salaryCurrency", "") if lo else "",
                       posted_at=(j.get("pubDate") or "")[:10] or None, description=j.get("jobExcerpt", ""),
                       logo=j.get("companyLogo") or ""))
    return out[: p.limit]


def arbeitnow(p: SearchParams) -> list[Job]:
    r = session().get("https://www.arbeitnow.com/api/job-board-api", timeout=TIMEOUT)
    r.raise_for_status()
    out = []
    for j in r.json().get("data", []):
        if not _match(p, j.get("title"), " ".join(j.get("tags", []))):
            continue
        if p.location and p.location.lower() not in (j.get("location") or "").lower() and not j.get("remote"):
            continue
        out.append(Job(title=j.get("title", ""), company=j.get("company_name", ""), url=j.get("url", ""),
                       source="Arbeitnow", source_type="remote-board", location=j.get("location", ""),
                       job_type=", ".join(j.get("job_types", [])), remote=bool(j.get("remote")),
                       posted_at=ts_to_iso(j.get("created_at")), description=j.get("description", ""),
                       tags=j.get("tags", [])[:6]))
    return out[: p.limit]
