"""Load the CSV files and saved readings, check them, and build the SQLite database.

The files under data/ are the record. The database is rebuilt from them on every
run, so it can be deleted at any time.
"""
import csv
import json
import re
import sqlite3
from datetime import date
from pathlib import Path

from . import rules
from .quotes import check_quote

COMPANY_FIELDS = ["company_id", "name", "listed_on", "rhp_url"]
OUTCOME_FIELDS = [
    "company_id", "risk_type", "outcome", "event_date",
    "share_before", "share_after", "revenue_before", "revenue_after",
    "source_title", "source_url", "source_page", "source_quote", "note", "labeller",
]
SCHEMA = """
DROP TABLE IF EXISTS outcomes;
DROP TABLE IF EXISTS risks;
DROP TABLE IF EXISTS companies;
CREATE TABLE companies (
    company_id TEXT PRIMARY KEY, name TEXT NOT NULL, listed_on TEXT NOT NULL,
    rhp_url TEXT);
CREATE TABLE risks (
    company_id TEXT NOT NULL, position INTEGER NOT NULL, number TEXT, start_page INTEGER,
    risk_type TEXT NOT NULL, key_sentence TEXT NOT NULL, stated_page INTEGER,
    page INTEGER, printed_page TEXT, quote_status TEXT NOT NULL,
    PRIMARY KEY (company_id, position));
CREATE TABLE outcomes (
    company_id TEXT NOT NULL REFERENCES companies, risk_type TEXT NOT NULL,
    outcome TEXT NOT NULL, event_date TEXT, figures TEXT, source_title TEXT, source_url TEXT,
    source_page TEXT, source_quote TEXT, note TEXT, labeller TEXT,
    PRIMARY KEY (company_id, risk_type));
"""


class DataError(Exception):
    """One or more problems in the files under data/."""


def read_csv(path, fields):
    path = Path(path)
    if not path.exists():
        return []
    with path.open(newline="", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        missing = [name for name in fields if name not in (reader.fieldnames or [])]
        if missing:
            raise DataError(f"{path} has no column named {', '.join(missing)}.")
        rows = [{k: (v or "").strip() for k, v in row.items() if k} for row in reader]
    return [row for row in rows if any(row.values())]


def write_csv(path, fields, rows):
    with Path(path).open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fields)
        writer.writeheader()
        writer.writerows(rows)


def check_id(company_id):
    if not re.fullmatch(r"[a-z0-9_]+", company_id):
        raise DataError(f"'{company_id}' must use only small letters, digits and underscores.")
    return company_id


def save_json(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=1, ensure_ascii=False), encoding="utf-8")


def load_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def _date(text, where, problems):
    try:
        return date.fromisoformat(text)
    except ValueError:
        problems.append(f"{where}: '{text}' is not a date like 2021-07-29.")


def _number(row, field, where, problems):
    if not row[field]:
        return None
    try:
        return float(row[field].replace(",", ""))
    except ValueError:
        problems.append(f"{where}: {field} '{row[field]}' is not a number.")


def check_outcome(row, listed, problems):
    """Add a message to problems for each way a label breaks the outcome rules."""
    where = f"outcomes.csv, {row['company_id']} / {row['risk_type']}"
    outcome, kind = row["outcome"], row["risk_type"]
    if kind not in rules.RISK_TYPES:
        problems.append(f"{where}: unknown risk type.")
        return
    if outcome not in rules.OUTCOMES:
        problems.append(f"{where}: outcome must be one of {', '.join(rules.OUTCOMES)}.")
        return
    if not row["labeller"]:
        problems.append(f"{where}: labeller is empty.")
    if outcome == "not_found":
        if not row["note"]:
            problems.append(f"{where}: 'not_found' needs a note saying which filings were read.")
    elif not (row["source_title"] and row["source_url"]):
        problems.append(f"{where}: '{outcome}' needs source_title and source_url.")

    names = ["share_before", "share_after", "revenue_before", "revenue_after"]
    n = {name: _number(row, name, where, problems) for name in names}
    from_figures = "not_found"
    if kind == "few_customers":
        from_figures = rules.customer_outcome(*(n[name] for name in names))
        if from_figures == "came_true" and outcome != "came_true":
            problems.append(f"{where}: the figures give 'came_true', not '{outcome}'.")
    if outcome == "came_true":
        if from_figures != "came_true" and not row["source_quote"]:
            problems.append(f"{where}: copy the sentence that reports the event into source_quote.")
        if not row["event_date"]:
            problems.append(f"{where}: 'came_true' needs an event_date.")
        elif listed and (event := _date(row["event_date"], where, problems)):
            if not listed <= event <= rules.window_end(listed):
                problems.append(f"{where}: {event} is outside the {rules.WINDOW_MONTHS} months "
                                f"after listing, which end on {rules.window_end(listed)}.")
    if outcome == "did_not" and from_figures != "did_not" and not row["source_quote"]:
        problems.append(f"{where}: 'did_not' needs figures or a source_quote that shows it. "
                        "If the filings are only silent, use 'not_found'.")


def figures_text(row):
    parts = []
    if row["share_before"] and row["share_after"]:
        parts.append(f"The customer group's revenue share went from {row['share_before']}% "
                     f"to {row['share_after']}%.")
    if row["revenue_before"] and row["revenue_after"]:
        parts.append(f"Total revenue went from ₹{row['revenue_before']} crore "
                     f"to ₹{row['revenue_after']} crore.")
    return " ".join(parts)


def checked_risks(data, company_id):
    """Return the saved risks for one RHP, with the result of each quote check."""
    reading = load_json(Path(data) / "readings" / f"{company_id}.json")
    pages = load_json(Path(data) / "pages" / f"{company_id}.json")
    printed = {p["pdf_page"]: p["printed_page"] for p in pages}
    out = []
    for position, risk in enumerate(reading["risks"]):
        status, page = check_quote(risk["key_sentence"], risk["sentence_page"], pages)
        out.append({
            "company_id": company_id, "position": position, "number": risk["number"],
            "start_page": risk["start_page"], "risk_type": risk["risk_type"],
            "key_sentence": risk["key_sentence"], "stated_page": risk["sentence_page"],
            "page": page, "printed_page": printed.get(page), "quote_status": status,
        })
    return out


def insert(db, table, row):
    names = list(row)
    db.execute(f"INSERT INTO {table} ({', '.join(names)}) "
               f"VALUES ({', '.join('?' * len(names))})", [row[n] for n in names])


def build(data, today=None, path=None):
    """Check every file, rebuild the database and return an open connection."""
    data, today, problems = Path(data), today or date.today(), []
    companies = read_csv(data / "companies.csv", COMPANY_FIELDS)
    outcomes = read_csv(data / "outcomes.csv", OUTCOME_FIELDS)

    listed = {}
    for row in companies:
        where = f"companies.csv, {row['company_id']}"
        check_id(row["company_id"])
        if row["company_id"] in listed:
            problems.append(f"{where}: this company appears twice.")
        day = listed[row["company_id"]] = _date(row["listed_on"], where, problems)
        if day and rules.window_end(day) > today:
            problems.append(f"{where}: it listed less than {rules.WINDOW_MONTHS} months ago, "
                            f"so it cannot be a past company before {rules.window_end(day)}.")
    seen = set()
    for row in outcomes:
        key = (row["company_id"], row["risk_type"])
        if row["company_id"] not in listed:
            problems.append(f"outcomes.csv: {row['company_id']} is not in companies.csv.")
            continue
        if key in seen:
            problems.append(f"outcomes.csv, {key[0]} / {key[1]}: labelled twice.")
        seen.add(key)
        check_outcome(row, listed[row["company_id"]], problems)
    if problems:
        raise DataError("\n".join(problems))

    path = Path(path or data / "risktwin.db")
    # Replace the tables, not the file. Windows cannot delete a file that is still open.
    db = sqlite3.connect(path)
    db.row_factory = sqlite3.Row
    db.executescript(SCHEMA)
    for row in companies:
        insert(db, "companies", {name: row[name] for name in COMPANY_FIELDS})
        if (data / "readings" / f"{row['company_id']}.json").exists():
            for risk in checked_risks(data, row["company_id"]):
                insert(db, "risks", risk)
    for row in outcomes:
        insert(db, "outcomes", {
            **{k: row[k] for k in ("company_id", "risk_type", "outcome", "event_date",
                                   "source_title", "source_url", "source_page",
                                   "source_quote", "note", "labeller")},
            "figures": figures_text(row)})
    db.commit()
    return db
