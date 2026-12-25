"""Measure Claude's sorting on unseen RHPs, and agreement between two labellers."""
import random
from pathlib import Path

from .rules import RISK_TYPES
from .store import DataError, checked_risks, load_json, read_csv

GOLD_FIELDS = ["number", "start_page", "risk_type"]
SECOND_FIELDS = ["company_id", "risk_type", "outcome", "labeller"]


def compare(gold, found):
    """Match risks by printed number and start page (one page of difference allowed)."""
    gold = [g for g in gold if g["risk_type"] in RISK_TYPES]
    found = [f for f in found if f["risk_type"] in RISK_TYPES]
    left, missed = list(found), []
    for g in gold:
        match = next((f for f in left if f["risk_type"] == g["risk_type"]
                      and f["number"].strip(". ") == g["number"].strip(". ")
                      and abs(int(f["start_page"]) - int(g["start_page"])) <= 1), None)
        if match:
            left.remove(match)
        else:
            missed.append(g)
    return {"gold": len(gold), "claude": len(found), "correct": len(gold) - len(missed),
            "missed": missed, "wrong": left}


def evaluate(data):
    """Score every RHP that has a hand-labelled file in data/gold."""
    data = Path(data)
    total = {"gold": 0, "claude": 0, "correct": 0, "quotes": 0, "quotes_ok": 0,
             "missed": [], "wrong": [], "bad_quotes": [], "companies": []}
    for gold_path in sorted((data / "gold").glob("*.csv")):
        cid = gold_path.stem
        reading_path = data / "readings" / f"{cid}.json"
        if not reading_path.exists():
            raise DataError(f"{gold_path} exists but {cid} has not been read yet. "
                            "Use the read command first.")
        if not load_json(reading_path)["complete"]:
            raise DataError(f"The reading of {cid} was not made by the read command, "
                            "so it cannot be scored.")
        found = checked_risks(data, cid)
        result = compare(read_csv(gold_path, GOLD_FIELDS), found)
        for key in ("gold", "claude", "correct"):
            total[key] += result[key]
        for key in ("missed", "wrong"):
            total[key] += [{**r, "company_id": cid} for r in result[key]]
        # The target is about the page Claude stated, so 'moved' counts as a failure here.
        bad = [r for r in found if r["quote_status"] not in ("ok", "two_pages")]
        total["quotes"] += len(found)
        total["quotes_ok"] += len(found) - len(bad)
        total["bad_quotes"] += bad
        total["companies"].append(cid)
    if not total["companies"]:
        raise DataError("There are no hand-labelled files in data/gold.")
    return total


def blind_sample(outcomes, size, seed):
    """Pick labels for the second person and leave out the first person's answers."""
    chosen = random.Random(seed).sample(outcomes, min(size, len(outcomes)))
    chosen.sort(key=lambda r: (r["company_id"], r["risk_type"]))
    return [{"company_id": r["company_id"], "risk_type": r["risk_type"],
             "outcome": "", "labeller": ""} for r in chosen]


def agreement(first, second):
    """Return (number compared, disagreements) for the rows the second person filled in."""
    answers = {(r["company_id"], r["risk_type"]): r for r in first}
    compared, differ = 0, []
    for row in second:
        if not row["outcome"]:
            continue
        original = answers.get((row["company_id"], row["risk_type"]))
        if original is None:
            raise DataError(f"{row['company_id']} / {row['risk_type']} has no first label.")
        if row["labeller"].lower() == original["labeller"].lower():
            raise DataError(f"{row['company_id']} / {row['risk_type']}: the second labeller "
                            "must be a different person, and their name must be filled in.")
        compared += 1
        if row["outcome"] != original["outcome"]:
            differ.append({**row, "first": original["outcome"]})
    return compared, differ
