"""Match a new RHP with past companies and write the report as one HTML file."""
from datetime import date
from pathlib import Path
from urllib.parse import urlparse

from jinja2 import Environment

from . import rules

TEMPLATE = Path(__file__).with_name("report.html")


def safe_url(url):
    return url if urlparse(url or "").scheme in ("http", "https") else None


def count_text(counts):
    text = ", ".join(f"{counts[key]} {label}" for key, label in rules.OUTCOMES.items())
    return text + (f", {counts['unlabelled']} not labelled yet" if counts["unlabelled"] else "")


def compare(db, new_risks, new_id):
    """Return one section per risk type, with past companies and a full count."""
    sections = []
    for kind, info in rules.RISK_TYPES.items():
        mine = [r for r in new_risks if r["risk_type"] == kind]
        past = {}
        for row in db.execute(
            """SELECT c.name, c.listed_on, r.*, o.outcome, o.event_date, o.figures,
                      o.source_title, o.source_url, o.source_page, o.source_quote, o.note
               FROM risks r JOIN companies c USING (company_id)
               LEFT JOIN outcomes o USING (company_id, risk_type)
               WHERE r.risk_type = ? AND r.company_id != ? AND r.quote_status != 'missing'
               ORDER BY c.listed_on, r.position""", (kind, new_id)):
            item = past.setdefault(row["company_id"], {**dict(row), "quotes": []})
            item["quotes"].append(dict(row))
        counts = dict.fromkeys([*rules.OUTCOMES, "unlabelled"], 0)
        for item in past.values():
            counts[item["outcome"] or "unlabelled"] += 1
        sections.append({
            "title": info["title"], "past": list(past.values()), "count": count_text(counts),
            "unlabelled": counts["unlabelled"],
            "new": [r for r in mine if r["quote_status"] != "missing"],
            "dropped": sum(r["quote_status"] == "missing" for r in mine),
        })
    return sections


def render(db, name, new_id, new_risks, fictional=False, complete=True, notes=(), today=None):
    env = Environment(autoescape=True, trim_blocks=True, lstrip_blocks=True)
    env.filters["safe_url"] = safe_url
    read = [r[0] for r in db.execute(
        "SELECT DISTINCT name FROM companies JOIN risks USING (company_id) "
        "WHERE company_id != ? ORDER BY listed_on", (new_id,))]
    return env.from_string(TEMPLATE.read_text(encoding="utf-8")).render(
        name=name, sections=compare(db, new_risks, new_id), companies=read,
        total=len(new_risks), other=sum(r["risk_type"] == "other" for r in new_risks),
        labels={**rules.OUTCOMES, None: "not labelled yet"}, months=rules.WINDOW_MONTHS,
        points=f"{rules.CUSTOMER_SHARE_FALL_POINTS:g}",
        sales=rules.CUSTOMER_SALES_MUST_ALSO_FALL,
        complete=complete, notes=notes, fictional=fictional, today=(today or date.today()).strftime("%d %B %Y").lstrip("0"))
