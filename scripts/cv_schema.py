"""The shape of cv.json, plus helpers that tidy it, protect privacy and check it for invented facts.

Every script loads the CV through load_cv(), so a hand-edited cv.json with slightly
different key names (for example "title" instead of "role") still works.
"""
import json
import pathlib
import re

# Different words people (and AI models) use for the same thing -> the key we use
JOB_KEYS = {
    "role": ["role", "title", "position", "job_title", "jobtitle", "job"],
    "company": ["company", "employer", "organisation", "organization", "org", "company_name"],
    "start": ["start", "start_date", "from", "startdate", "begin"],
    "end": ["end", "end_date", "to", "enddate", "until"],
    "bullets": ["bullets", "responsibilities", "achievements", "highlights", "description", "duties", "points"],
}
EDU_KEYS = {
    "qualification": ["qualification", "degree", "course", "title", "award", "programme", "program"],
    "institution": ["institution", "school", "university", "college", "provider", "organisation", "organization"],
    "year": ["year", "graduation_year", "end", "end_date", "date", "graduated"],
}
PROJECT_KEYS = {
    "name": ["name", "title", "project"],
    "description": ["description", "summary", "details"],
    "tech": ["tech", "technologies", "tools", "stack", "skills"],
    "url": ["url", "link", "website"],
}
PHONE = re.compile(r"(?:\+\d{1,3}[\s.-]?)?(?:\(?\d{2,5}\)?[\s.-]?){2,4}\d{3,4}")


def _pick(item: dict, names: list, default=""):
    lowered = {str(k).lower().replace(" ", "_"): v for k, v in item.items()}
    for name in names:
        if name in lowered and lowered[name] not in (None, ""):
            return lowered[name]
    return default


def _as_list(value, split_commas=False) -> list:
    if value is None or value == "":
        return []
    if isinstance(value, list):
        return [str(v).strip() for v in value if str(v).strip()]
    # A paragraph or a "•"-separated string becomes a list; skill lists also split on commas
    pattern = r"\n|•|·|;\s(?=[A-Z])" + (r"|,|;" if split_commas else "")
    parts = re.split(pattern, str(value))
    return [p.strip(" -*\t") for p in parts if p.strip(" -*\t")]


def _text(value) -> str:
    return " ".join(str(value).split()) if value is not None else ""


def _normalise_list(items, keymap, list_fields=(), comma_fields=()):
    out = []
    for item in items if isinstance(items, list) else []:
        if not isinstance(item, dict):
            continue
        clean = {}
        for key, names in keymap.items():
            value = _pick(item, names)
            clean[key] = (_as_list(value, key in comma_fields) if key in list_fields else _text(value))
        if any(clean.values()):
            out.append(clean)
    return out


def normalise(raw: dict) -> dict:
    """Return a cv dict with exactly the keys the site, chatbot and agent expect."""
    raw = raw if isinstance(raw, dict) else {}
    links = raw.get("links") if isinstance(raw.get("links"), dict) else {}
    links = {str(k): _text(v) for k, v in links.items() if _text(v)}
    cv = {
        "name": _text(_pick(raw, ["name", "full_name"])) or "Your Name",
        "title": _text(_pick(raw, ["title", "headline", "target_role", "role"])),
        "location": _text(_pick(raw, ["location", "city"])),
        "email": _text(_pick(raw, ["email", "email_address"])),
        "links": links,
        "summary": _text(_pick(raw, ["summary", "profile", "about", "personal_statement"])),
        "skills": _as_list(_pick(raw, ["skills", "key_skills", "core_skills"], []), split_commas=True),
        "experience": _normalise_list(_pick(raw, ["experience", "work_experience", "employment", "jobs"], []),
                                      JOB_KEYS, list_fields=("bullets",)),
        "projects": _normalise_list(_pick(raw, ["projects"], []), PROJECT_KEYS, list_fields=("tech",), comma_fields=("tech",)),
        "education": _normalise_list(_pick(raw, ["education", "qualifications"], []), EDU_KEYS),
        "certifications": _as_list(_pick(raw, ["certifications", "certificates", "licences", "licenses"], [])),
    }
    if "_source" in raw:
        cv["_source"] = raw["_source"]
    return remove_private_details(cv)


def remove_private_details(cv: dict) -> dict:
    """The site is public: strip phone numbers from every text field."""
    def scrub(value):
        if isinstance(value, str):
            return PHONE.sub(lambda m: m.group(0) if _looks_like_date_or_year(m.group(0)) else "", value).strip(" ,|·")
        if isinstance(value, list):
            return [scrub(v) for v in value]
        if isinstance(value, dict):
            return {k: (v if k == "_source" else scrub(v)) for k, v in value.items()}
        return value
    return scrub(cv)


def _looks_like_date_or_year(text: str) -> bool:
    digits = re.sub(r"\D", "", text)
    return len(digits) < 9   # real phone numbers have 9+ digits; dates and years don't


def load_cv(path="cv.json") -> dict:
    return normalise(json.loads(pathlib.Path(path).read_text()))


def numbers_in(text) -> set:
    """Numbers in a text, normalised so '40,000' matches '40000' and '15%' matches '15'."""
    return {n.rstrip("%").replace(",", "") for n in re.findall(r"\d[\d,]*(?:\.\d+)?%?", str(text))}


def invented_numbers(text, reference) -> set:
    """Numbers in text that appear nowhere in the reference (a CV dict or the original CV text)."""
    ref = reference if isinstance(reference, str) else json.dumps(reference)
    return numbers_in(text) - numbers_in(ref)


def check_against_source(cv: dict, source_text: str) -> list:
    """Problems where the converted cv.json says something the uploaded CV doesn't."""
    problems = []
    src = " ".join(source_text.lower().split())   # PDFs break lines mid-phrase, so ignore line breaks
    for job in cv["experience"]:
        if job["company"] and " ".join(job["company"].lower().split())[:25] not in src:
            problems.append(f"Company not found in your CV file: {job['company']}")
        for bullet in job["bullets"]:
            for n in sorted(invented_numbers(bullet, source_text)):
                problems.append(f"Number {n} isn't in your CV file: \"{bullet}\"")
    for field in ("summary",):
        for n in sorted(invented_numbers(cv[field], source_text)):
            problems.append(f"Number {n} in the {field} isn't in your CV file")
    if not cv["experience"] and not cv["education"]:
        problems.append("No experience or education was found")
    return problems
