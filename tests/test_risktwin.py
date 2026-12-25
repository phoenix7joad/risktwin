import json
import sys
from datetime import date
from pathlib import Path
from types import SimpleNamespace

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "demo")]
import make_demo  # noqa: E402
from risktwin import evaluate, pdf, reader, report, rules, store  # noqa: E402
from risktwin.__main__ import main  # noqa: E402
from risktwin.quotes import check_quote  # noqa: E402

PAGES = [
    {"pdf_page": 30, "printed_page": "24", "text":
     "Our top five customers contri-\nbuted 61.2% of our revenue, and the loss of\nany “key” customer"},
    {"pdf_page": 31, "printed_page": "25", "text":
     "may reduce our sales. We operate one well-known plant in Gujarat and nowhere else."},
]


@pytest.fixture
def demo(tmp_path, monkeypatch):
    monkeypatch.setattr(make_demo, "HERE", tmp_path)
    monkeypatch.setattr(make_demo, "DATA", tmp_path / "data")
    make_demo.run()
    return tmp_path


def edit(path, fields, change):
    rows = store.read_csv(path, fields)
    change(rows)
    store.write_csv(path, fields, rows)


# Quotes

@pytest.mark.parametrize("quote, page, expected", [
    ("Our top five customers contributed 61.2% of our revenue", 30, ("ok", 30)),
    ("We operate one well-known plant in Gujarat", 31, ("ok", 31)),
    ('the loss of any "key" customer may reduce our sales.', 30, ("two_pages", 30)),
    ("We operate one well-known plant in Gujarat", 30, ("moved", 31)),
    ("We operate one well-known plant in Gujarat", 99, ("moved", 31)),
    ("Our top five customers contributed 612% of our revenue", 30, ("missing", None)),
    ("Our top ten customers contributed 61.2% of our revenue", 30, ("missing", None)),
    ("customers", 30, ("missing", None)),
    ("", 30, ("missing", None)),
])
def test_check_quote(quote, page, expected):
    assert check_quote(quote, page, PAGES) == expected


# Rules

def test_window():
    assert rules.window_end(date(2021, 7, 29)) == date(2023, 7, 29)
    assert rules.window_end(date(2024, 2, 29)) == date(2026, 2, 28)


@pytest.mark.parametrize("figures, expected", [
    ((60, 50, 100, 100), "came_true"),
    ((60, 50.1, 100, 100), "did_not"),
    ((60, 45, 100, 200), "did_not"),       # the share fell but sales to the group rose
    ((60, 45, None, None), "not_found"),
    ((60, None, 100, 100), "not_found"),
    ((54.8, 44.8, 100, 100), "came_true"),  # exactly 10 points
])
def test_customer_rule(figures, expected):
    assert rules.customer_outcome(*figures) == expected


# PDF

def test_section_starts_after_contents_and_stops_before_next_section(demo):
    pages = store.load_json(demo / "data/pages/sample_a.json")
    assert [p["pdf_page"] for p in pages] == [3, 4]
    assert pages[0]["printed_page"] == "3"
    text = " ".join(p["text"] for p in pages)
    assert text.startswith("SECTION II: RISK FACTORS") and "INTRODUCTION" not in text


def test_section_headings():
    assert pdf.start_line(["SECTION II - RISK FACTORS"]) == 0
    assert pdf.start_line(["SECTION II", "RISK FACTORS"]) == 0
    assert pdf.start_line(["see the section titled", "Risk Factors"]) is None
    assert pdf.end_line(["text", "SECTION III – INTRODUCTION"]) == 1
    assert pdf.end_line(["Section 8 of the Companies Act applies"]) is None


def test_missing_heading_and_manual_pages(demo, monkeypatch):
    path = demo / "pdfs/sample_a.pdf"
    assert len(pdf.extract_risk_section(path, 3, 3)) == 1
    monkeypatch.setattr(pdf, "start_line", lambda lines: None)
    with pytest.raises(pdf.SectionNotFound):
        pdf.extract_risk_section(path)


# Data checks

def problems(data):
    with pytest.raises(store.DataError) as error:
        store.build(data)
    return str(error.value)


def test_new_company_is_rejected_until_outcomes_can_be_known(demo):
    edit(demo / "data/companies.csv", store.COMPANY_FIELDS,
         lambda rows: rows[0].update(listed_on="2025-01-01"))
    with pytest.raises(store.DataError, match="2027-01-01"):
        store.build(demo / "data", today=date(2026, 12, 26))


@pytest.mark.parametrize("row, change, message", [
    (0, {"event_date": "2023-03-26"}, "outside the 24 months"),
    (0, {"outcome": "did_not"}, "figures give 'came_true'"),
    (1, {"source_url": ""}, "needs source_title and source_url"),
    (1, {"source_quote": ""}, "copy the sentence"),
    (3, {"event_date": ""}, "needs an event_date"),
    (4, {"note": ""}, "needs a note"),
    (6, {"source_quote": ""}, "needs figures or a source_quote"),
    (2, {"labeller": ""}, "labeller is empty"),
    (2, {"outcome": "maybe"}, "outcome must be one of"),
    (2, {"share_after": "x"}, "not a number"),
])
def test_bad_labels_are_rejected(demo, row, change, message):
    edit(demo / "data/outcomes.csv", store.OUTCOME_FIELDS, lambda rows: rows[row].update(change))
    assert message in problems(demo / "data")


# Report

def test_report_counts_every_past_company(demo):
    html = (demo / "sample_report.html").read_text(encoding="utf-8")
    assert "2 came true, 2 did not, 2 not found" in html   # customers
    assert "1 came true, 1 did not, 2 not found" in html   # plant
    assert "2 came true, 1 did not, 0 not found" in html   # imports
    assert "Every company, quote and outcome in this report is invented" in html
    assert "PDF page 3 (printed page 3)" in html


def test_unlabelled_and_altered_quotes_are_visible(demo):
    data = demo / "data"
    edit(data / "outcomes.csv", store.OUTCOME_FIELDS, lambda rows: rows.pop(0))
    path = data / "readings/sample_new.json"
    reading = json.loads(path.read_text(encoding="utf-8"))
    reading["risks"][0]["key_sentence"] = reading["risks"][0]["key_sentence"].replace("63.7", "93.7")
    path.write_text(json.dumps(reading), encoding="utf-8")
    db = store.build(data)
    first = report.compare(db, store.checked_risks(data, "sample_new"), "sample_new")[0]
    assert first["count"] == "1 came true, 2 did not, 2 not found, 1 not labelled yet"
    assert first["new"] == [] and first["dropped"] == 1


def test_report_escapes_text_and_drops_unsafe_links(demo):
    edit(demo / "data/outcomes.csv", store.OUTCOME_FIELDS, lambda rows: rows[0].update(
        source_url="javascript:alert(1)", note="<script>x</script>"))
    db = store.build(demo / "data")
    html = report.render(db, "New", "sample_new", store.checked_risks(demo / "data", "sample_new"))
    assert "javascript:" not in html and "<script>" not in html


# Evaluation and second labels

def test_evaluate(demo):
    data = demo / "data"
    with pytest.raises(store.DataError, match="no hand-labelled files"):
        evaluate.evaluate(data)
    (data / "gold").mkdir()
    store.write_csv(data / "gold/sample_a.csv", evaluate.GOLD_FIELDS, [
        {"number": "1", "start_page": 3, "risk_type": "few_customers"},
        {"number": "3", "start_page": 4, "risk_type": "imported_materials"}])
    t = evaluate.evaluate(data)
    assert (t["gold"], t["claude"], t["correct"], t["quotes"], t["quotes_ok"]) == (2, 2, 1, 3, 3)
    assert t["missed"][0]["number"] == "3" and t["wrong"][0]["risk_type"] == "one_plant"


def test_second_labels(demo):
    first = store.read_csv(demo / "data/outcomes.csv", store.OUTCOME_FIELDS)
    sample = evaluate.blind_sample(first, 5, 1)
    assert len(sample) == 5 and all(r["outcome"] == "" for r in sample)
    assert set(sample[0]) == set(evaluate.SECOND_FIELDS)
    answers = {(r["company_id"], r["risk_type"]): r["outcome"] for r in first}
    for r in sample:
        r.update(outcome=answers[r["company_id"], r["risk_type"]], labeller="second")
    assert evaluate.agreement(first, sample) == (5, [])
    sample[0]["outcome"] = "changed"
    assert len(evaluate.agreement(first, sample)[1]) == 1
    sample[0]["labeller"] = "demo"
    with pytest.raises(store.DataError, match="different person"):
        evaluate.agreement(first, sample)


# Claude. A stand-in client is used, so these tests need no key and cost nothing.

class FakeClient:
    api_key, auth_token, credentials = "x", None, None

    def __init__(self, stop_reason="end_turn"):
        risks = [reader.Risk(number="1", start_page=3, risk_type="few_customers",
                             key_sentence=make_demo.customers(5, 61.2), sentence_page=3)]
        self.message = SimpleNamespace(
            stop_reason=stop_reason, parsed_output=reader.Reading(risks=risks), model="fake",
            usage=SimpleNamespace(input_tokens=1, output_tokens=1))
        self.beta = SimpleNamespace(messages=self)

    def stream(self, **request):
        self.request = request
        return self

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False

    def get_final_message(self):
        return self.message


def test_reader():
    client = FakeClient()
    result = reader.read_risks(PAGES, client)
    assert result["risks"][0]["risk_type"] == "few_customers"
    assert '<page number="30">' in client.request["messages"][0]["content"]
    assert "one_plant:" in client.request["system"] and "{types}" not in client.request["system"]
    with pytest.raises(reader.ReadingFailed):
        reader.read_risks(PAGES, FakeClient("max_tokens"))


def test_read_command_saves_reading(demo, monkeypatch, capsys):
    client = FakeClient()
    monkeypatch.setattr(reader.anthropic, "Anthropic", lambda: client)
    args = ["--data", str(demo / "data"), "read", str(demo / "pdfs/sample_a.pdf"),
            "--company", "sample_a"]
    main(args)
    assert "Using the saved reading" in capsys.readouterr().out
    main([*args, "--again"])
    assert "1 risks read. 1 quotes are on the stated page" in capsys.readouterr().out
    assert len(store.load_json(demo / "data/readings/sample_a.json")["risks"]) == 1
