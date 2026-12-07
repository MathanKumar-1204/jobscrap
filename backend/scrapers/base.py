"""Shared helpers: the normalized Job shape, HTTP session, parsing utilities."""
from __future__ import annotations

import hashlib
import re
from dataclasses import asdict, dataclass, field
from datetime import datetime, timedelta, timezone

import requests

USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/131.0 Safari/537.36"
)
TIMEOUT = 15


def session() -> requests.Session:
    s = requests.Session()
    s.headers.update(
        {
            "User-Agent": USER_AGENT,
            "Accept-Language": "en-US,en;q=0.9",
            "Accept": "text/html,application/json;q=0.9,*/*;q=0.8",
        }
    )
    return s


@dataclass
class SearchParams:
    role: str = ""
    location: str = ""
    country: str = "india"          # drives Indeed / Glassdoor / LinkedIn domains
    job_type: str = ""              # fulltime | parttime | contract | internship | temporary
    work_mode: str = ""             # remote | onsite | hybrid
    min_salary: float | None = None
    salary_only: bool = False
    posted_within: int | None = None  # days
    experience: str = ""            # entry | mid | senior
    company: str = ""
    sources: list[str] = field(default_factory=list)
    limit: int = 25                 # per source

    @property
    def query(self) -> str:
        """Search text sent to boards: role (+ company when given)."""
        return " ".join(p for p in [self.role.strip(), self.company.strip()] if p)


@dataclass
class Job:
    title: str
    company: str
    url: str
    source: str
    source_type: str = "board"      # board | company | remote-board
    location: str = ""
    job_type: str = ""
    remote: bool = False
    salary_text: str = ""
    salary_min: float | None = None
    salary_max: float | None = None
    currency: str = ""
    posted_at: str | None = None    # ISO date
    posted_text: str = ""
    description: str = ""
    logo: str = ""
    tags: list[str] = field(default_factory=list)
    found_in: list[str] = field(default_factory=list)  # source ids that returned this opening
    id: str = ""

    def __post_init__(self):
        self.title = clean(self.title)
        self.company = clean(self.company)
        self.location = clean(self.location)
        self.description = strip_html(self.description)[:400]
        if not self.id:
            self.id = hashlib.md5(f"{self.source}|{self.url}".encode()).hexdigest()[:16]

    def to_dict(self) -> dict:
        return asdict(self)


def clean(text) -> str:
    return re.sub(r"\s+", " ", str(text or "")).strip()


def strip_html(text) -> str:
    return clean(re.sub(r"<[^>]+>", " ", str(text or "")))


_NUM = r"(\d+(?:[.,]\d+)*)\s*([kKlL]|lakhs?|lpa|cr)?"


def parse_salary(text: str) -> tuple[float | None, float | None, str]:
    """Best-effort: '₹3,00,000 - ₹5,00,000 a year' / '$120K–$150K' / '12 LPA' -> (min, max, currency), yearly."""
    if not text:
        return None, None, ""
    t = text.replace("–", "-").replace("—", "-")
    currency = ""
    for sym, code in (("₹", "INR"), ("$", "USD"), ("£", "GBP"), ("€", "EUR"), ("INR", "INR"), ("USD", "USD")):
        if sym in t:
            currency = code
            break
    if re.search(r"lpa|lakh", t, re.I):
        currency = currency or "INR"
    nums = []
    for n, suffix in re.findall(_NUM, t):
        try:
            v = float(n.replace(",", ""))
        except ValueError:
            continue
        s = (suffix or "").lower()
        if s == "k":
            v *= 1_000
        elif s in ("l", "lakh", "lakhs", "lpa"):
            v *= 100_000
        elif s == "cr":
            v *= 10_000_000
        nums.append(v)
    nums = [n for n in nums if n >= 1]
    if not nums:
        return None, None, currency
    lo, hi = nums[0], nums[1] if len(nums) > 1 else nums[0]
    low_t = t.lower()
    mult = 1
    if "hour" in low_t or "/hr" in low_t:
        mult = 2080
    elif "month" in low_t or "/mo" in low_t:
        mult = 12
    elif "week" in low_t:
        mult = 52
    elif "day" in low_t:
        mult = 260
    return lo * mult, hi * mult, currency


def relative_to_iso(text: str) -> str | None:
    """'3 days ago', 'Posted 30+ Days Ago', 'Today', 'Just posted', '24h' -> ISO date."""
    if not text:
        return None
    t = text.lower()
    now = datetime.now(timezone.utc)
    if any(w in t for w in ("today", "just", "hour", "minute", "now")):
        return now.date().isoformat()
    if "yesterday" in t:
        return (now - timedelta(days=1)).date().isoformat()
    m = re.search(r"(\d+)\s*\+?\s*(d|day|w|week|mo|month)", t)
    if m:
        n = int(m.group(1))
        unit = m.group(2)
        days = n * (30 if unit.startswith("mo") else 7 if unit.startswith("w") else 1)
        return (now - timedelta(days=days)).date().isoformat()
    return None


def ts_to_iso(value) -> str | None:
    try:
        v = float(value)
        if v > 1e12:
            v /= 1000
        return datetime.fromtimestamp(v, tz=timezone.utc).date().isoformat()
    except (TypeError, ValueError):
        return None
