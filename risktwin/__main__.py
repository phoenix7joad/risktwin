"""Command line for RiskTwin. Run `python -m risktwin --help`."""
import argparse
import sys
from pathlib import Path

import anthropic

from . import evaluate, pdf, reader, report, rules, store


def page_range(text):
    try:
        first, last = (int(part) for part in text.split("-"))
    except ValueError:
        raise argparse.ArgumentTypeError("write the pages like 34-88") from None
    if not 1 <= first <= last:
        raise argparse.ArgumentTypeError("the first page must come before the last")
    return first, last


def read_rhp(args, company_id):
    """Extract and sort one RHP, unless a saved reading exists."""
    reading_path = args.data / "readings" / f"{company_id}.json"
    pages_path = args.data / "pages" / f"{company_id}.json"
    if reading_path.exists() and pages_path.exists() and not args.again:
        print(f"Using the saved reading of {company_id}. Add --again to read the RHP again.")
    else:
        pages = pdf.extract_risk_section(args.pdf, *(args.pages or (None, None)))
        print(f"Risk Factors section: PDF pages {pages[0]['pdf_page']} to "
              f"{pages[-1]['pdf_page']}. Asking Claude to sort the risks.")
        reading = reader.read_risks(pages)
        store.save_json(pages_path, pages)
        store.save_json(reading_path, reading)
    risks = store.checked_risks(args.data, company_id)
    missing = [r for r in risks if r["quote_status"] == "missing"]
    moved = [r for r in risks if r["quote_status"] == "moved"]
    print(f"{len(risks)} risks read. {len(risks) - len(missing) - len(moved)} quotes are on the "
          f"stated page, {len(moved)} were on another page and {len(missing)} were not found.")
    for risk in missing:
        print(f"  Not found: risk {risk['number'] or '?'} ({risk['risk_type']}), "
              f"stated page {risk['stated_page']}")
    return risks


def cmd_read(args):
    for risk in read_rhp(args, store.check_id(args.company)):
        if risk["risk_type"] != "other":
            print(f"  {rules.RISK_TYPES[risk['risk_type']]['title']}, page {risk['page']}: "
                  f"{risk['key_sentence']}")


def cmd_report(args):
    company_id = store.check_id(args.id)
    db = store.build(args.data)
    if db.execute("SELECT 1 FROM companies WHERE company_id = ?", (company_id,)).fetchone():
        raise store.DataError(f"{company_id} is already a past company. Choose another --id.")
    risks = read_rhp(args, company_id)
    out = args.out or Path("reports") / f"{company_id}.html"
    out.parent.mkdir(parents=True, exist_ok=True)
    ids = [company_id, *(r[0] for r in db.execute("SELECT DISTINCT company_id FROM risks"))]
    readings = [store.load_json(args.data / "readings" / f"{cid}.json") for cid in ids]
    notes = list(dict.fromkeys(r["note"] for r in readings if r.get("note")))
    out.write_text(report.render(db, args.name, company_id, risks, args.fictional,
                                 readings[0]["complete"], notes), encoding="utf-8")
    print(f"Report written to {out}")


def cmd_status(args):
    db = store.build(args.data)
    print("The data files pass all checks.")
    for c in db.execute("SELECT * FROM companies ORDER BY listed_on"):
        cid = c["company_id"]
        kinds = [r[0] for r in db.execute(
            "SELECT DISTINCT risk_type FROM risks WHERE company_id = ? "
            "AND risk_type != 'other' AND quote_status != 'missing'", (cid,))]
        done = [r[0] for r in db.execute(
            "SELECT risk_type FROM outcomes WHERE company_id = ?", (cid,))]
        read = (args.data / "readings" / f"{cid}.json").exists()
        print(f"{c['name']}: RHP {'read' if read else 'not read'}; "
              f"discloses {', '.join(kinds) or 'none'}; "
              f"still to label: {', '.join(k for k in kinds if k not in done) or 'none'}")


def share(part, whole):
    return f"{part} of {whole}" + (f" ({100 * part / whole:.0f}%)" if whole else "")


def cmd_evaluate(args):
    t = evaluate.evaluate(args.data)
    checks = [("Risks found", t["correct"], t["gold"], 90),
              ("Sorted risks that are correct", t["correct"], t["claude"], 85),
              ("Quotes on the stated page", t["quotes_ok"], t["quotes"], 100)]
    print(f"Test RHPs: {', '.join(t['companies'])}")
    for label, part, whole, target in checks:
        result = "no cases" if not whole else "met" if 100 * part >= target * whole else "missed"
        print(f"{label}: {share(part, whole)}. Target {target}%, {result}.")
    for title, rows in (("Missed", t["missed"]), ("Wrong", t["wrong"]),
                        ("Quote not on stated page", t["bad_quotes"])):
        for r in rows:
            print(f"  {title}: {r['company_id']} risk {r['number']}, "
                  f"page {r['start_page']}, {r['risk_type']}")


def cmd_sample(args):
    if args.out.exists():
        raise store.DataError(f"{args.out} already exists. Move it first so no labels are lost.")
    rows = evaluate.blind_sample(
        store.read_csv(args.data / "outcomes.csv", store.OUTCOME_FIELDS), args.size, args.seed)
    if not rows:
        raise store.DataError("There are no outcomes to sample yet.")
    store.write_csv(args.out, evaluate.SECOND_FIELDS, rows)
    print(f"{len(rows)} rows written to {args.out}. Send only this file to the second person.")


def cmd_agreement(args):
    compared, differ = evaluate.agreement(
        store.read_csv(args.data / "outcomes.csv", store.OUTCOME_FIELDS),
        store.read_csv(args.second, evaluate.SECOND_FIELDS))
    print(f"The two people agree on {share(compared - len(differ), compared)}.")
    for r in differ:
        print(f"  {r['company_id']} / {r['risk_type']}: first {r['first']}, second {r['outcome']}")


def main(argv=None):
    parser = argparse.ArgumentParser(prog="risktwin", description=__doc__)
    parser.add_argument("--data", type=Path, default=Path("data"), help="data folder")
    commands = parser.add_subparsers(required=True, metavar="command")

    def command(name, function, text):
        sub = commands.add_parser(name, help=text, description=text)
        sub.set_defaults(run=function)
        return sub

    def pdf_options(sub):
        sub.add_argument("pdf", type=Path)
        sub.add_argument("--pages", type=page_range, help="PDF pages of the section, like 34-88")
        sub.add_argument("--again", action="store_true", help="ignore the saved reading")

    sub = command("read", cmd_read, "read the RHP of a past company or a test company")
    pdf_options(sub)
    sub.add_argument("--company", required=True, help="company_id, like acme_chem")
    sub = command("report", cmd_report, "write the report on a new RHP")
    pdf_options(sub)
    sub.add_argument("--name", required=True, help="company name shown in the report")
    sub.add_argument("--id", required=True, help="short id for file names, like acme_chem")
    sub.add_argument("--out", type=Path)
    sub.add_argument("--fictional", action="store_true", help="mark the report as invented")
    command("status", cmd_status, "check the data files and list what is left to label")
    command("evaluate", cmd_evaluate, "score Claude on the RHPs in data/gold")
    sub = command("sample", cmd_sample, "make a blank sheet for the second labeller")
    sub.add_argument("--size", type=int, default=8)
    sub.add_argument("--seed", type=int, default=1)
    sub.add_argument("--out", type=Path, default=Path("second_labels.csv"))
    sub = command("agreement", cmd_agreement, "compare the two people's labels")
    sub.add_argument("second", type=Path)

    args = parser.parse_args(argv)
    try:
        args.run(args)
    except (store.DataError, pdf.SectionNotFound, reader.ReadingFailed, FileNotFoundError) as e:
        sys.exit(f"Error: {e}")
    except anthropic.AuthenticationError:
        sys.exit("Error: the Claude API rejected the key. Check ANTHROPIC_API_KEY.")
    except anthropic.RateLimitError:
        sys.exit("Error: the Claude API rate limit was reached. Wait a minute and try again.")
    except anthropic.APIStatusError as e:
        sys.exit(f"Error: the Claude API returned {e.status_code}: {e.message}")
    except anthropic.APIConnectionError:
        sys.exit("Error: could not reach the Claude API. Check the internet connection.")
    except anthropic.AnthropicError as e:
        sys.exit(f"Error: {e}")


if __name__ == "__main__":
    main()
