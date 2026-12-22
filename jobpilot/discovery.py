from __future__ import annotations

import email.utils
import hashlib
import html
import json
import re
import time
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from datetime import date, datetime, timezone
from html.parser import HTMLParser
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
SETTINGS_PATH = ROOT / "config" / "settings.json"
EMPLOYERS_PATH = ROOT / "config" / "employers.json"
SITE_DATA = ROOT / "site" / "data"


class _HTMLText(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.parts: list[str] = []

    def handle_data(self, data: str) -> None:
        if data.strip():
            self.parts.append(data.strip())


def strip_html(value: Any) -> str:
    if value is None:
        return ""
    parser = _HTMLText()
    try:
        parser.feed(str(value))
        text = " ".join(parser.parts)
    except Exception:
        text = re.sub(r"<[^>]+>", " ", str(value))
    return re.sub(r"\s+", " ", html.unescape(text)).strip()


def _retry_after_seconds(error: urllib.error.HTTPError, attempt: int) -> float:
    header = error.headers.get("Retry-After") if error.headers else None
    if header:
        try:
            return max(1.0, min(60.0, float(header)))
        except ValueError:
            try:
                retry_at = email.utils.parsedate_to_datetime(header)
                if retry_at.tzinfo is None:
                    retry_at = retry_at.replace(tzinfo=timezone.utc)
                return max(1.0, min(60.0, (retry_at - datetime.now(timezone.utc)).total_seconds()))
            except Exception:
                pass
    return min(30.0, 2.0 ** (attempt + 1))


def _fetch_bytes(url: str, timeout: int, user_agent: str, accept: str) -> bytes:
    request = urllib.request.Request(url, headers={"User-Agent": user_agent, "Accept": accept})
    for attempt in range(3):
        try:
            with urllib.request.urlopen(request, timeout=timeout) as response:
                if response.status != 200:
                    raise RuntimeError(f"HTTP {response.status}")
                return response.read()
        except urllib.error.HTTPError as exc:
            if exc.code == 429 and attempt < 2:
                time.sleep(_retry_after_seconds(exc, attempt))
                continue
            raise
    raise RuntimeError("Request failed after retry attempts")


def fetch_json(url: str, timeout: int, user_agent: str) -> Any:
    payload = _fetch_bytes(url, timeout, user_agent, "application/json")
    return json.loads(payload.decode("utf-8", errors="replace"))


def fetch_text(url: str, timeout: int, user_agent: str) -> str:
    payload = _fetch_bytes(url, timeout, user_agent, "application/rss+xml, application/xml, text/xml, */*")
    return payload.decode("utf-8", errors="replace")


def infer_remote_status(location: Any, description: Any = "") -> str:
    loc = _as_text(location).lower()
    desc = strip_html(description).lower()
    combined = f"{loc} {desc[:1800]}"
    if re.search(r"\b(hybrid|on[- ]?site|onsite|in[- ]office)\b", loc):
        return "no"
    if re.search(r"\b(remote|work from anywhere)\b", loc):
        return "yes"
    if re.search(r"\b(fully remote|100% remote|remote position|remote role|work remotely)\b", desc):
        return "yes"
    if re.search(r"\b(hybrid|on[- ]?site|onsite)\b", combined):
        return "no"
    return "unknown"


def to_iso(value: Any) -> str | None:
    if value in (None, "", 0):
        return None
    try:
        if isinstance(value, (int, float)) or (isinstance(value, str) and value.isdigit() and len(value) >= 10):
            n = float(value)
            if n > 10_000_000_000:
                n /= 1000
            return datetime.fromtimestamp(n, tz=timezone.utc).isoformat()
        parsed = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
        if parsed.tzinfo is None:
            parsed = parsed.replace(tzinfo=timezone.utc)
        return parsed.astimezone(timezone.utc).isoformat()
    except (ValueError, TypeError, OverflowError):
        try:
            parsed = email.utils.parsedate_to_datetime(str(value))
            if parsed.tzinfo is None:
                parsed = parsed.replace(tzinfo=timezone.utc)
            return parsed.astimezone(timezone.utc).isoformat()
        except Exception:
            return None


def _as_text(value: Any) -> str:
    if isinstance(value, list):
        return ", ".join(_as_text(x) for x in value if x not in (None, ""))
    if isinstance(value, dict):
        return " ".join(f"{k}: {_as_text(v)}" for k, v in value.items() if v not in (None, ""))
    return str(value or "").strip()


def _job_id(source: str, url: str, title: str, company: str) -> str:
    seed = f"{source}|{url or ''}|{title}|{company}".lower()
    return hashlib.sha256(seed.encode("utf-8")).hexdigest()[:16]


def normalize_job(*, source: str, title: Any, company: Any, location: Any = "", description: Any = "",
                  url: Any = "", apply_url: Any = "", posted_at: Any = None, employment_type: Any = "",
                  remote_status: str = "unknown", remote_scope: Any = "", salary: Any = "", seniority: Any = "",
                  tags: Any = None, source_credit_url: Any = "") -> dict[str, Any] | None:
    title_s = strip_html(title)
    company_s = strip_html(company) or "Company not listed"
    description_s = strip_html(description)
    url_s = str(url or "").strip()
    apply_s = str(apply_url or url_s).strip()
    if not title_s or not url_s.startswith("https://"):
        return None
    if not apply_s.startswith("https://"):
        apply_s = url_s
    posted_iso = to_iso(posted_at)
    tag_list: list[str]
    if isinstance(tags, list):
        tag_list = [strip_html(x) for x in tags if strip_html(x)]
    else:
        tag_list = [strip_html(tags)] if strip_html(tags) else []
    return {
        "id": _job_id(source, url_s, title_s, company_s),
        "title": title_s[:180],
        "company": company_s[:120],
        "location": strip_html(location)[:180] or "Not stated",
        "description": description_s[:3500],
        "url": url_s,
        "apply_url": apply_s,
        "posted_at": posted_iso,
        "employment_type": strip_html(employment_type)[:100],
        "remote_status": remote_status,
        "remote_scope": strip_html(remote_scope)[:180],
        "salary_text": strip_html(salary)[:180],
        "seniority": strip_html(seniority)[:120],
        "tags": tag_list[:20],
        "source": source,
        "source_credit_url": str(source_credit_url or "").strip(),
    }


def parse_remoteok(payload: Any) -> list[dict[str, Any]]:
    out = []
    if not isinstance(payload, list):
        return out
    for row in payload:
        if not isinstance(row, dict) or not row.get("id") or not row.get("position"):
            continue
        url = row.get("url") or ""
        job = normalize_job(
            source="Remote OK", title=row.get("position"), company=row.get("company"),
            location=row.get("location") or "Remote", description=row.get("description"),
            url=url, apply_url=url, posted_at=row.get("epoch") or row.get("date"),
            employment_type=row.get("job_type") or "", remote_status="yes",
            remote_scope=row.get("location") or "Remote scope not stated",
            salary=" ".join(str(row.get(k, "")) for k in ("salary_min", "salary_max") if row.get(k)),
            tags=row.get("tags") or [], source_credit_url="https://remoteok.com/",
        )
        if job:
            out.append(job)
    return out


def parse_arbeitnow(payload: Any) -> list[dict[str, Any]]:
    out = []
    rows = payload.get("data", []) if isinstance(payload, dict) else []
    for row in rows if isinstance(rows, list) else []:
        if not isinstance(row, dict):
            continue
        remote = row.get("remote") is True
        url = row.get("url") or ""
        job = normalize_job(
            source="Arbeitnow", title=row.get("title"), company=row.get("company_name"),
            location=row.get("location"), description=row.get("description"), url=url, apply_url=url,
            posted_at=row.get("created_at"), employment_type=row.get("job_types") or "",
            remote_status="yes" if remote else "no", remote_scope=row.get("location") or "",
            salary=row.get("salary") or "", tags=row.get("tags") or [],
            source_credit_url="https://www.arbeitnow.com/",
        )
        if job:
            out.append(job)
    return out


def _salary_from_fields(currency: Any, low: Any, high: Any, period: Any) -> str:
    currency_s = str(currency or "").strip().upper()
    period_s = str(period or "").strip().lower()
    if low in (None, "") and high in (None, ""):
        return ""
    if low in (None, ""):
        amount = str(high)
    elif high in (None, "") or str(low) == str(high):
        amount = str(low)
    else:
        amount = f"{low} - {high}"
    if period_s in ("annual", "year", "yearly", "per year"):
        period_s = "per year"
    elif period_s in ("monthly", "month", "per month"):
        period_s = "per month"
    elif period_s:
        period_s = f"per {period_s}"
    return " ".join(x for x in (currency_s, amount, period_s) if x)


def _is_expired(expiry: Any) -> bool:
    expiry_iso = to_iso(expiry)
    if not expiry_iso:
        return False
    try:
        return datetime.fromisoformat(expiry_iso.replace("Z", "+00:00")) < datetime.now(timezone.utc)
    except ValueError:
        return False


def _himalayas_india_timezone_allowed(offsets: Any) -> bool:
    if not isinstance(offsets, list) or not offsets:
        return True  # An empty restriction list means every timezone is allowed.
    for offset in offsets:
        raw = str(offset).strip().lower().replace("utc", "").replace(" ", "")
        if raw in {"5.5", "+5.5", "05:30", "+05:30", "5:30", "+5:30"}:
            return True
        try:
            if abs(float(raw) - 5.5) < 0.001:
                return True
        except ValueError:
            pass
    return False


def parse_himalayas(payload: Any) -> list[dict[str, Any]]:
    out = []
    rows = payload.get("jobs", []) if isinstance(payload, dict) else []
    for row in rows if isinstance(rows, list) else []:
        if not isinstance(row, dict) or _is_expired(row.get("expiryDate")):
            continue
        locations = row.get("locationRestrictions") or row.get("locations") or []
        timezones = row.get("timezoneRestrictions") or []
        apply_url = row.get("applicationLink") or ""
        if not str(apply_url).startswith("https://"):
            # Himalayas requires its published applicationLink for every Apply action.
            continue
        source_url = row.get("url") or row.get("jobUrl") or ""
        if source_url.startswith("/"):
            source_url = "https://himalayas.app" + source_url
        if not str(source_url).startswith("https://"):
            company_slug = str(row.get("companySlug") or "").strip()
            job_slug = str(row.get("guid") or row.get("slug") or "").strip()
            if company_slug and job_slug:
                source_url = (
                    "https://himalayas.app/companies/"
                    + urllib.parse.quote(company_slug, safe="")
                    + "/jobs/"
                    + urllib.parse.quote(job_slug, safe="")
                )
        if not source_url.startswith("https://"):
            continue
        location_scope = _as_text(locations)
        if location_scope and not re.search(r"\b(worldwide|anywhere|global|any country|asia pacific|apac)\b", location_scope, re.I):
            location_scope += " only"
        if not locations and not timezones:
            location_scope = "Worldwide; no country or timezone restriction"
        elif not _himalayas_india_timezone_allowed(timezones):
            location_scope = (location_scope + "; " if location_scope else "") + "India not eligible: timezone restrictions exclude UTC+05:30"
        elif timezones and not locations:
            location_scope = "Worldwide; timezone restrictions include India UTC+05:30"
        employment = row.get("employmentType") or row.get("employment_type") or ""
        salary = row.get("salary") or row.get("salaryRange") or row.get("compensation") or ""
        if not salary:
            salary = _salary_from_fields(
                row.get("currency"), row.get("minSalary"), row.get("maxSalary"),
                row.get("salaryPeriod") or "annual",
            )
        elif isinstance(salary, dict):
            salary = _as_text(salary)
        job = normalize_job(
            source="Himalayas", title=row.get("title"), company=row.get("companyName") or row.get("company"),
            location=_as_text(locations) or "Remote", description=row.get("description") or row.get("excerpt"),
            url=source_url, apply_url=apply_url,
            posted_at=row.get("pubDate") or row.get("publishedAt") or row.get("published_at"),
            employment_type=employment, remote_status="yes" if row.get("isRemote", True) is not False else "no",
            remote_scope=location_scope,
            salary=salary, seniority=row.get("seniority") or row.get("levels") or "",
            tags=row.get("categories") or row.get("category") or [],
            source_credit_url="https://himalayas.app/",
        )
        if job:
            out.append(job)
    return out


def parse_jobicy(payload: Any) -> list[dict[str, Any]]:
    out = []
    rows = payload.get("jobs", []) if isinstance(payload, dict) else []
    for row in rows if isinstance(rows, list) else []:
        if not isinstance(row, dict) or _is_expired(row.get("expiryDate")):
            continue
        url = row.get("url") or ""
        salary = _salary_from_fields(
            row.get("salaryCurrency"), row.get("salaryMin"), row.get("salaryMax"), row.get("salaryPeriod"),
        )
        geo = _as_text(row.get("jobGeo") or "")
        scope = geo if not geo or re.search(r"\b(worldwide|anywhere|global|any country|asia pacific|apac)\b", geo, re.I) else geo + " only"
        job = normalize_job(
            source="Jobicy", title=row.get("jobTitle"), company=row.get("companyName"),
            location=geo or "Remote", description=row.get("jobDescription") or row.get("jobExcerpt"),
            url=url, apply_url=url, posted_at=row.get("pubDate"), employment_type=row.get("jobType") or "",
            remote_status="yes", remote_scope=scope,
            salary=salary, seniority=row.get("jobLevel") or "", tags=row.get("jobIndustry") or [],
            source_credit_url="https://jobicy.com/",
        )
        if job:
            out.append(job)
    return out


def parse_wwr(xml_text: str) -> list[dict[str, Any]]:
    out = []
    try:
        root = ET.fromstring(xml_text)
    except ET.ParseError:
        return out
    for item in root.findall(".//item"):
        title = item.findtext("title") or ""
        # WWR titles commonly contain "Company: Role".
        company, role = "Company not listed", title
        if ":" in title:
            company, role = [x.strip() for x in title.split(":", 1)]
        link = item.findtext("link") or ""
        desc = item.findtext("description") or ""
        categories = [x.text or "" for x in item.findall("category")]
        job = normalize_job(
            source="We Work Remotely", title=role, company=company, location="Remote; geographic scope to verify",
            description=desc, url=link, apply_url=link, posted_at=item.findtext("pubDate"),
            employment_type="", remote_status="yes", remote_scope="Geographic eligibility must be checked on original listing",
            tags=categories, source_credit_url="https://weworkremotely.com/",
        )
        if job:
            out.append(job)
    return out


def parse_greenhouse(payload: Any, board: str) -> list[dict[str, Any]]:
    out = []
    for row in payload.get("jobs", []) if isinstance(payload, dict) else []:
        location = (row.get("location") or {}).get("name", "") if isinstance(row.get("location"), dict) else row.get("location", "")
        url = row.get("absolute_url") or ""
        description = row.get("content") or ""
        job = normalize_job(source=f"Greenhouse · {board}", title=row.get("title"), company=board,
                            location=location, description=description, url=url, apply_url=url,
                            posted_at=row.get("updated_at"), remote_status=infer_remote_status(location, description), remote_scope=location,
                            tags=[d.get("name", "") for d in row.get("departments", []) if isinstance(d, dict)],
                            source_credit_url="https://www.greenhouse.com/")
        if job:
            out.append(job)
    return out


def parse_lever(payload: Any, board: str) -> list[dict[str, Any]]:
    out = []
    for row in payload if isinstance(payload, list) else []:
        categories = row.get("categories") or {}
        location = categories.get("location") or ""
        url = row.get("hostedUrl") or ""
        description = row.get("descriptionPlain") or row.get("description") or ""
        job = normalize_job(source=f"Lever · {board}", title=row.get("text"), company=board,
                            location=location, description=description,
                            url=url, apply_url=row.get("applyUrl") or url, posted_at=row.get("createdAt"),
                            employment_type=categories.get("commitment") or "", remote_status=infer_remote_status(location, description),
                            remote_scope=location, tags=categories.get("team") or "",
                            source_credit_url="https://www.lever.co/")
        if job:
            out.append(job)
    return out


def parse_ashby(payload: Any, board: str) -> list[dict[str, Any]]:
    out = []
    for row in payload.get("jobs", []) if isinstance(payload, dict) else []:
        workplace = row.get("workplaceType") or ""
        remote_flag = "yes" if str(workplace).lower() == "remote" or row.get("isRemote") is True else "no" if str(workplace).lower() in ("onsite", "on-site", "hybrid") else "unknown"
        url = row.get("jobUrl") or ""
        job = normalize_job(source=f"Ashby · {board}", title=row.get("title"), company=board,
                            location=row.get("location") or workplace, description=row.get("descriptionHtml") or row.get("description"),
                            url=url, apply_url=row.get("applyUrl") or url, posted_at=row.get("publishedAt"),
                            employment_type=row.get("employmentType") or "", remote_status=remote_flag,
                            remote_scope=row.get("location") or "", salary=row.get("compensation") or "",
                            tags=[row.get("department", ""), row.get("team", "")],
                            source_credit_url="https://www.ashbyhq.com/")
        if job:
            out.append(job)
    return out


def _contains(text: str, phrases: list[str]) -> list[str]:
    found = []
    for phrase in phrases:
        p = phrase.lower().strip()
        if not p:
            continue
        # Match phrases as words; accept hyphens/underscores where boards vary formatting.
        pieces = [re.escape(x) for x in p.split()]
        pattern = r"(?<![a-z0-9])" + r"[\s\-_]+".join(pieces) + r"(?![a-z0-9])"
        if re.search(pattern, text.lower()) and p not in found:
            found.append(p)
    return found


def salary_monthly_inr(salary: str) -> tuple[float | None, str]:
    """Return a monthly INR estimate only when the source clearly identifies INR and pay period."""
    text = (salary or "").lower().replace(",", "")
    if not text:
        return None, "undisclosed"
    inr = "₹" in text or "inr" in text or "rs." in text or "rs " in text or "lpa" in text or "lakh" in text
    if not inr:
        return None, "non-INR or ambiguous"
    lpa_range = re.search(r"(\d+(?:\.\d+)?)\s*(?:-|to)\s*(\d+(?:\.\d+)?)\s*(?:lpa|lakhs?\s*(?:per\s*annum|p\.a\.)?)", text)
    lpa_single = re.search(r"(\d+(?:\.\d+)?)\s*(?:lpa|lakhs?\s*(?:per\s*annum|p\.a\.)?)", text)
    if lpa_range or lpa_single:
        low_value = float((lpa_range or lpa_single).group(1))
        low = low_value * 100000 / 12
        return low, "INR monthly equivalent (LPA lower bound)"
    matches = re.findall(r"(\d+(?:\.\d+)?)\s*(k|thousand|m|million)?", text)
    if not matches:
        return None, "ambiguous INR"
    vals = []
    for number, suffix in matches[:2]:
        multiplier = 1000 if suffix in ("k", "thousand") else 1_000_000 if suffix in ("m", "million") else 1
        vals.append(float(number) * multiplier)
    if "per month" in text or "/month" in text or "monthly" in text or "per month" in text or "pm" in text:
        return min(vals), "INR per month"
    if "per annum" in text or "per year" in text or "/year" in text or "annual" in text or "p.a." in text or "yearly" in text:
        return min(vals) / 12, "INR annual converted to monthly"
    return None, "INR period unclear"


def _geo_status(location_scope: str, description: str = "") -> tuple[str, str]:
    loc = (location_scope or "").lower()
    desc = (description or "").lower()
    scope = f"{loc} {desc}"
    # Explicit exclusion of India takes precedence over a generic mention of India elsewhere.
    if re.search(r"(?:cannot|can't|unable to|do not|don't)\s+(?:hire|employ|accept|support).{0,60}\bindia\b|\bindia\b.{0,50}(?:not eligible|not supported|cannot apply|not available)", scope):
        return "no", "listing indicates applicants working from India are not eligible"
    if not re.search(r"\b(india)\b", loc) and not re.search(r"\b(worldwide|anywhere|global|any country|asia pacific|apac)\b", loc):
        explicit_regions = [
            "united states", "usa", "us", "canada", "united kingdom", "great britain", "uk",
            "europe", "european union", "eu", "australia", "new zealand", "germany",
            "france", "spain", "netherlands", "poland", "singapore", "japan",
        ]
        if any(re.search(rf"\b{re.escape(region)}\b", loc) for region in explicit_regions):
            return "no", "remote location scope names a country/region other than India"
    restricted = [
        (r"\b(us|usa|united states|u\.s\.) only\b|only.{0,25}\b(united states|usa|us)\b|remote.{0,30}\b(united states|usa|us)\b", "restricted to the United States"),
        (r"\b(uk|united kingdom|great britain) only\b|only.{0,25}\b(uk|united kingdom)\b|remote.{0,30}\b(uk|united kingdom)\b", "restricted to the United Kingdom"),
        (r"\b(eu|european union|europe) only\b|only.{0,25}\b(eu|europe)\b|remote.{0,30}\b(eu|europe)\b", "restricted to Europe / EU"),
        (r"\b(canada|australia|germany|france|spain|netherlands|poland) only\b", "restricted to another country"),
        (r"must be (based|located|resident) in (the )?(us|usa|united states|uk|united kingdom|canada|europe)", "country-specific work location"),
    ]
    for pattern, reason in restricted:
        if re.search(pattern, loc) or re.search(pattern, desc):
            return "no", reason
    # India is only considered positive when the location/scope says India, or the posting
    # explicitly states that people may work from India. A passing mention of the country
    # (for example, an office location) is not treated as eligibility.
    if re.search(r"\bindia\b", loc) or re.search(r"\b(worldwide|anywhere|global|any country|asia pacific|apac)\b", loc):
        return "yes", "India / worldwide / APAC scope indicated"
    if re.search(r"(work from|working from|eligible to work from|open to applicants in|accept applicants in).{0,35}\bindia\b", desc):
        return "yes", "listing explicitly mentions applicants working from India"
    if re.search(r"\b(worldwide|anywhere|global|any country|asia pacific|apac)\b", desc):
        return "yes", "worldwide / APAC scope indicated"
    return "unknown", "country eligibility is not established by the feed"


def screen_job(job: dict[str, Any], settings: dict[str, Any], today: date | None = None) -> dict[str, Any]:
    today = today or datetime.now(timezone.utc).date()
    prefs = settings["candidate_preferences"]
    text = " ".join([job.get("title", ""), job.get("company", ""), job.get("location", ""),
                     job.get("description", ""), job.get("employment_type", ""), job.get("seniority", ""),
                     " ".join(job.get("tags", [])), job.get("remote_scope", "")]).lower()
    flags: list[str] = []
    reasons: list[str] = []
    hard: list[str] = []

    excluded = _contains(text, settings.get("excluded_phrases", []))
    if excluded:
        hard.extend([f"Excluded content: {x}" for x in excluded[:4]])

    title = job.get("title", "").lower()
    if _contains(title, ["sales"]):
        hard.append("Sales role is outside the candidate's target")
    senior_titles = _contains(title, settings.get("senior_titles", []))
    if senior_titles:
        hard.append("Senior / leadership title: " + ", ".join(senior_titles))
    years: list[int] = []
    experience_patterns = [
        (r"\b(\d+)\s*(?:-|to)\s*(\d+)\s*years?\s+(?:of\s+)?experience", 2),
        (r"\b(\d+)\s*\+?\s*years?\s+(?:of\s+)?experience", 1),
        (r"(?:minimum|min\.?|at least)\s+(?:of\s+)?(\d+)\s*years?", 1),
        (r"experience\s+(?:of\s+)?(\d+)\s*\+?\s*years?", 1),
        (r"\b(\d+)\s*\+?\s*years?\s+minimum", 1),
    ]
    for pattern, group in experience_patterns:
        for match in re.finditer(pattern, text):
            if match.group(group).isdigit():
                years.append(int(match.group(group)))
    if years and max(years) > int(prefs["max_experience_years"]):
        hard.append(f"Experience requirement exceeds {prefs['max_experience_years']} years")

    degree_requirement_text = re.sub(r"\bnot\s+(?:required|mandatory|essential)\b|\bnot\s+a\s+requirement\b", "", text)
    degree_patterns = [
        r"bachelor'?s?\s+degree\b.{0,120}\b(required|mandatory|essential)\b",
        r"must have.{0,60}\b(degree|graduate|graduated)\b",
        r"\b(b\.?tech|b\.?e\.?|bachelor of engineering)\b.{0,100}\b(required|mandatory|essential)\b",
        r"\bgraduation\b.{0,60}\b(required|mandatory|essential)\b",
        r"degree is (?:a )?requirement",
        r"minimum qualification.{0,80}degree",
    ]
    if any(re.search(p, degree_requirement_text) for p in degree_patterns):
        hard.append("Listing appears to require an awarded bachelor's degree")

    if job.get("remote_status") == "no":
        hard.append("Not a fully remote role")
    elif job.get("remote_status") == "unknown":
        flags.append("Remote status needs manual confirmation")

    geo_reference = f"{job.get('location', '')} {job.get('remote_scope', '')}"
    geo_status, geo_reason = _geo_status(geo_reference, job.get("description", ""))
    if geo_status == "no":
        hard.append("Not India-eligible based on stated location restriction")
    elif geo_status == "unknown":
        flags.append("Must confirm the employer accepts applicants working from India")

    emp = (job.get("employment_type", "") + " " + job.get("title", "")).lower()
    if any(x in emp for x in ("contract", "part-time", "part time", "freelance", "temporary")):
        hard.append("Employment type is outside the full-time / paid-internship target")
    elif "intern" in emp or "trainee" in emp:
        if any(x in text for x in ("unpaid", "without pay", "volunteer")):
            hard.append("Internship is stated to be unpaid")
        elif not any(x in text for x in ("paid internship", "paid intern", "stipend", "salary", "compensation", "₹", "inr")):
            flags.append("Internship pay / stipend is not confirmed")
        else:
            reasons.append("Internship / trainee role")
    elif any(x in emp for x in ("full-time", "full time", "fulltime")):
        reasons.append("Full-time role")
    else:
        flags.append("Full-time status is not explicit")

    monthly, salary_basis = salary_monthly_inr(job.get("salary_text", ""))
    if monthly is not None and monthly < float(prefs["minimum_monthly_inr"]):
        hard.append(f"Disclosed INR salary is below ₹{int(prefs['minimum_monthly_inr']):,}/month")
    elif monthly is None:
        flags.append("Salary is undisclosed or needs currency / pay-period verification")
    else:
        reasons.append(f"Disclosed salary meets the ₹{int(prefs['minimum_monthly_inr']):,}/month floor")

    role_hits = _contains(text, settings.get("target_role_keywords", []))
    skill_hits = _contains(text, settings.get("skill_keywords", []))
    if not role_hits:
        flags.append("Role relevance is weak or not explicit")
    if not skill_hits:
        flags.append("No configured technical-skill keyword matched")

    seniority_text = (job.get("seniority", "") + " " + title + " " + text[:1200]).lower()
    junior_signals = ("entry-level", "entry level", "junior", "graduate", "fresher", "trainee", "intern", "early career", "0-2 years", "1-2 years", "0 to 2 years", "1 to 3 years")
    junior = any(x in seniority_text for x in junior_signals) or (bool(years) and max(years) <= int(prefs["max_experience_years"]))
    if not junior:
        flags.append("Fresher / junior eligibility is not explicit")
    else:
        reasons.append("Fresher / junior / trainee signal found")

    posted_age = None
    if job.get("posted_at"):
        try:
            posted_age = max(0, (today - datetime.fromisoformat(job["posted_at"].replace("Z", "+00:00")).date()).days)
            if posted_age > int(prefs["max_job_age_days"]):
                flags.append(f"Listing is {posted_age} days old; verify it is still open")
        except Exception:
            flags.append("Posting date could not be verified")
    else:
        flags.append("Posting date is missing")

    score = 0
    score += min(35, len(skill_hits) * 7)
    score += min(25, len(role_hits) * 8)
    score += 10 if junior else 0
    score += 15 if job.get("remote_status") == "yes" else 0
    score += 10 if geo_status == "yes" else 0
    score += 5 if ("full-time" in emp or "full time" in emp or "intern" in emp or "trainee" in emp) else 0
    score = min(100, score)

    if hard:
        eligibility = "excluded"
    elif flags:
        eligibility = "review"
    elif score >= 45:
        eligibility = "strong_match"
    else:
        eligibility = "low_fit"

    if not reasons and not hard:
        reasons.append("Potential match; review the original posting before applying")
    job.update({
        "score": score,
        "eligibility": eligibility,
        "reasons": reasons[:8],
        "flags": flags[:10],
        "exclusions": hard[:8],
        "role_hits": role_hits[:8],
        "skill_hits": skill_hits[:10],
        "remote_scope_status": geo_status,
        "remote_scope_reason": geo_reason,
        "salary_monthly_inr_estimate": round(monthly, 2) if monthly is not None else None,
        "salary_basis": salary_basis,
        "posted_age_days": posted_age,
        "screened_at": datetime.now(timezone.utc).isoformat(),
    })
    return job


def deduplicate(jobs: list[dict[str, Any]]) -> list[dict[str, Any]]:
    seen: set[str] = set()
    out = []
    for job in jobs:
        url = (job.get("url") or "").split("?")[0].rstrip("/").lower()
        key = url or job.get("id", "")
        if not key or key in seen:
            continue
        seen.add(key)
        out.append(job)
    return out


def load_settings() -> dict[str, Any]:
    return json.loads(SETTINGS_PATH.read_text(encoding="utf-8"))


def discover(settings: dict[str, Any]) -> tuple[list[dict[str, Any]], list[dict[str, str]]]:
    timeout = int(settings.get("request_timeout_seconds", 25))
    ua = settings.get("user_agent", "JobPilot/6.0")
    raw: list[dict[str, Any]] = []
    errors: list[dict[str, str]] = []

    def run_source(name: str, fn) -> None:
        try:
            batch = fn()
            raw.extend(batch)
            print(f"[OK] {name}: {len(batch)} raw listings")
        except Exception as exc:
            msg = f"{type(exc).__name__}: {exc}"[:240]
            errors.append({"source": name, "error": msg})
            print(f"[WARN] {name}: {msg}")

    run_source("Remote OK", lambda: parse_remoteok(fetch_json("https://remoteok.com/api", timeout, ua)))
    run_source("Arbeitnow", lambda: _fetch_arbeitnow(settings, timeout, ua))
    run_source("Himalayas", lambda: _fetch_himalayas(settings, timeout, ua))
    run_source("Jobicy", lambda: _fetch_jobicy(settings, timeout, ua))
    run_source("We Work Remotely", lambda: parse_wwr(fetch_text("https://weworkremotely.com/remote-jobs.rss", timeout, ua)))
    run_source("Employer ATS boards", lambda: _fetch_employers(timeout, ua))

    unique = deduplicate(raw)
    screened = [screen_job(job, settings) for job in unique]
    screened = [j for j in screened if j["eligibility"] != "excluded"]
    # Keep only jobs with a target-role signal, or uncertain jobs whose title could reasonably need review.
    filtered = [j for j in screened if j["role_hits"] or (j["eligibility"] == "review" and j["score"] >= 15)]
    filtered.sort(key=lambda j: (j["eligibility"] == "strong_match", j["score"], -(j["posted_age_days"] if j["posted_age_days"] is not None else 9999)), reverse=True)
    return filtered[:int(settings.get("max_results", 350))], errors


def _fetch_arbeitnow(settings: dict[str, Any], timeout: int, ua: str) -> list[dict[str, Any]]:
    out = []
    for page in range(1, int(settings.get("arbeitnow_pages", 2)) + 1):
        url = "https://www.arbeitnow.com/api/job-board-api" + (f"?page={page}" if page > 1 else "")
        payload = fetch_json(url, timeout, ua)
        batch = parse_arbeitnow(payload)
        out.extend(batch)
        if not (payload.get("links") or {}).get("next"):
            break
        time.sleep(0.5)
    return out


def _fetch_himalayas(settings: dict[str, Any], timeout: int, ua: str) -> list[dict[str, Any]]:
    out = []
    cursor = None
    for _ in range(int(settings.get("himalayas_pages", 6))):
        params = {"limit": "20"}
        if cursor:
            params["cursor"] = cursor
        url = "https://himalayas.app/jobs/api?" + urllib.parse.urlencode(params)
        payload = fetch_json(url, timeout, ua)
        batch = parse_himalayas(payload)
        out.extend(batch)
        cursor = payload.get("nextCursor") if isinstance(payload, dict) else None
        if not cursor:
            break
        time.sleep(1.1)
    return out


def _fetch_jobicy(settings: dict[str, Any], timeout: int, ua: str) -> list[dict[str, Any]]:
    out = []
    cursor = None
    for page in range(int(settings.get("jobicy_pages", 1))):
        params = {"count": "100"}
        if cursor:
            params["cursor"] = cursor
        payload = fetch_json("https://jobicy.com/api/jobs?" + urllib.parse.urlencode(params), timeout, ua)
        if isinstance(payload, dict) and payload.get("success") is False:
            raise RuntimeError(str(payload.get("error") or "Jobicy API reported failure"))
        out.extend(parse_jobicy(payload))
        cursor = payload.get("nextCursor") if isinstance(payload, dict) else None
        if not cursor:
            break
        # Jobicy recommends spacing cursor requests and respecting Retry-After on 429.
        time.sleep(1.1)
    return out


def _fetch_employers(timeout: int, ua: str) -> list[dict[str, Any]]:
    try:
        boards = json.loads(EMPLOYERS_PATH.read_text(encoding="utf-8"))
    except Exception:
        boards = {"greenhouse": [], "lever": [], "ashby": []}
    out = []
    for board in boards.get("greenhouse", []):
        slug = str(board.get("slug", "")).strip()
        label = str(board.get("company", slug)).strip()
        if slug:
            payload = fetch_json(f"https://boards-api.greenhouse.io/v1/boards/{urllib.parse.quote(slug)}/jobs?content=true", timeout, ua)
            for job in parse_greenhouse(payload, label):
                if job["company"] == slug:
                    job["company"] = label
                out.append(job)
    for board in boards.get("lever", []):
        slug = str(board.get("slug", "")).strip()
        label = str(board.get("company", slug)).strip()
        if slug:
            payload = fetch_json(f"https://api.lever.co/v0/postings/{urllib.parse.quote(slug)}?mode=json", timeout, ua)
            for job in parse_lever(payload, label):
                if job["company"] == slug:
                    job["company"] = label
                out.append(job)
    for board in boards.get("ashby", []):
        slug = str(board.get("slug", "")).strip()
        label = str(board.get("company", slug)).strip()
        if slug:
            payload = fetch_json(f"https://api.ashbyhq.com/posting-api/job-board/{urllib.parse.quote(slug)}", timeout, ua)
            for job in parse_ashby(payload, label):
                if job["company"] == slug:
                    job["company"] = label
                out.append(job)
    return out


def write_outputs(jobs: list[dict[str, Any]], errors: list[dict[str, str]]) -> None:
    SITE_DATA.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(timezone.utc).isoformat()
    meta = {
        "version": "6.0.0",
        "generated_at": stamp,
        "total_jobs": len(jobs),
        "strong_matches": sum(1 for j in jobs if j["eligibility"] == "strong_match"),
        "needs_review": sum(1 for j in jobs if j["eligibility"] == "review"),
        "sources": sorted({j["source"] for j in jobs}),
        "source_errors": errors,
        "notice": "Feed aggregation is best-effort. Always verify current status, India work eligibility, pay, and requirements on the source listing.",
    }
    (SITE_DATA / "jobs.json").write_text(json.dumps(jobs, ensure_ascii=False, indent=2), encoding="utf-8")
    (SITE_DATA / "run.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")


def main() -> None:
    import argparse
    parser = argparse.ArgumentParser(description="Discover and screen public remote job listings")
    parser.add_argument("--dry-run", action="store_true", help="Run parsers and screening on no network; use tests for fixtures")
    args = parser.parse_args()
    settings = load_settings()
    if args.dry_run:
        print("Configuration loaded. Network discovery skipped.")
        return
    jobs, errors = discover(settings)
    # Do not replace a previously published feed if every broad source failed.
    if len(errors) >= 5 and not jobs:
        raise RuntimeError("All broad job feeds failed; preserving the previous published dashboard data.")
    write_outputs(jobs, errors)
    print(f"Published {len(jobs)} jobs; {sum(j['eligibility'] == 'strong_match' for j in jobs)} strong matches; {len(errors)} source errors.")


if __name__ == "__main__":
    main()
