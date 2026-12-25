"""Make an invented data set and a sample report, without calling Claude.

Every company, figure and event here is invented. The answers that Claude would
give are written by hand below, so the demo shows the steps but says nothing
about how accurate Claude is. Run it from the project folder with
`python demo/make_demo.py`.
"""
import sys
from pathlib import Path

from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import PageBreak, Paragraph, SimpleDocTemplate

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from risktwin import pdf, store  # noqa: E402
from risktwin.__main__ import main  # noqa: E402

DATA = HERE / "data"
TITLES = {
    "few_customers": "We depend on a few customers for a large part of our revenue.",
    "one_plant": "All our products are made at a single plant.",
    "imported_materials": "We import a large part of our raw materials.",
    "other": "We are subject to environmental laws and need several approvals.",
}
OTHER = ("Any delay in renewing our approvals under environmental laws may lead to penalties "
         "and may affect our operations.")


def customers(n, share):
    return (f"Our top {n} customers contributed {share}% of our revenue from operations in "
            "the last financial year, and the loss of any of them may reduce our revenue.")


def plant(place):
    return (f"We make all our products at our plant in {place}, and any shutdown there would "
            "stop our entire production.")


def imports(share):
    return (f"We imported {share}% of our raw materials in the last financial year, and any "
            "limit on imports or rise in shipping costs may reduce our margins.")


# id, name, listing date, {risk type: key sentence}
PAST = [
    ("sample_a", "Sample Chemicals A", "2021-03-25",
     {"few_customers": customers(5, 61.2), "one_plant": plant("Town A")}),
    ("sample_b", "Sample Chemicals B", "2021-07-20",
     {"few_customers": customers(10, 54.8), "imported_materials": imports("12.4")}),
    ("sample_c", "Sample Chemicals C", "2021-09-14",
     {"few_customers": customers(5, 47.5), "one_plant": plant("Town C")}),
    ("sample_d", "Sample Chemicals D", "2022-06-08", {"one_plant": plant("Town D")}),
    ("sample_e", "Sample Chemicals E", "2022-11-21",
     {"few_customers": customers(3, 38.9), "imported_materials": imports("30.1")}),
    ("sample_f", "Sample Chemicals F", "2023-02-10", {"few_customers": customers(10, 72.0)}),
    ("sample_g", "Sample Chemicals G", "2023-07-05",
     {"one_plant": plant("Town G"), "imported_materials": imports("5.6")}),
    ("sample_h", "Sample Chemicals H", "2023-08-17", {"few_customers": customers(5, 58.3)}),
]
NEW = ("sample_new", "Sample Speciality Chemicals (new IPO)",
       {"few_customers": customers(5, 63.7), "one_plant": plant("Town N"),
        "imported_materials": imports("18.2")})

ANNUAL = {"source_title": "Invented annual report", "source_url": "https://example.com/annual"}
LETTER = {"source_title": "Invented exchange filing", "source_url": "https://example.com/filing"}
SILENT = {"note": "The invented annual reports and exchange filings for the 24 months do not "
                  "mention this."}
OUTCOMES = [
    ("sample_a", "few_customers", "came_true",
     {**ANNUAL, "event_date": "2022-05-20", "share_before": "61.2", "share_after": "44.0",
      "revenue_before": "800", "revenue_after": "760"}),
    ("sample_a", "one_plant", "came_true",
     {**LETTER, "event_date": "2022-01-11", "source_quote":
      "A fire at our plant in Town A has stopped production until further notice."}),
    ("sample_b", "few_customers", "did_not",
     {**ANNUAL, "share_before": "54.8", "share_after": "53.1",
      "revenue_before": "430", "revenue_after": "515"}),
    ("sample_b", "imported_materials", "came_true",
     {**ANNUAL, "event_date": "2022-03-31", "source_quote":
      "Higher freight and import prices reduced our margins during the year."}),
    ("sample_c", "few_customers", "not_found", SILENT),
    ("sample_c", "one_plant", "not_found", SILENT),
    ("sample_d", "one_plant", "did_not", {**ANNUAL, "source_quote":
     "Our plant in Town D ran without interruption in both years."}),
    ("sample_e", "few_customers", "came_true",
     {**LETTER, "event_date": "2023-12-04", "source_quote":
      "Our largest customer has ended its supply agreement with the company."}),
    ("sample_e", "imported_materials", "did_not",
     {**ANNUAL, "source_quote": "We received all imported materials on time and our margins rose."}),
    ("sample_f", "few_customers", "not_found", SILENT),
    ("sample_g", "one_plant", "not_found", SILENT),
    ("sample_g", "imported_materials", "came_true",
     {**ANNUAL, "event_date": "2024-09-02", "source_quote":
      "We cut production for six weeks because an imported material arrived late."}),
    ("sample_h", "few_customers", "did_not",
     {**ANNUAL, "share_before": "58.3", "share_after": "45.0", "revenue_before": "300",
      "revenue_after": "460", "note": "The share fell by more than 10 points, but sales to the "
      "group rose from ₹175 crore to ₹207 crore."}),
]


def make_rhp(path, name, risks):
    """Write a short PDF laid out like an RHP: contents, risk factors, next section."""
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont
    style = getSampleStyleSheet()["BodyText"]
    for font in ("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", "C:/Windows/Fonts/arial.ttf",
                 "/System/Library/Fonts/Supplemental/Arial Unicode.ttf"):
        if Path(font).exists():
            pdfmetrics.registerFont(TTFont("Demo", font))
            style.fontName = "Demo"
            break
    else:
        # The built-in font has no rupee sign.
        risks = {k: v.replace("₹", "Rs. ") for k, v in risks.items()}
    story = [Paragraph(f"INVENTED DOCUMENT. {name}", style), PageBreak()]
    story += [Paragraph(f"{title} {'.' * 40} {page}", style) for title, page in
              (("SECTION I: GENERAL", 1), ("SECTION II: RISK FACTORS", 3),
               ("SECTION III: INTRODUCTION", 5), ("SECTION IV: OUR BUSINESS", 6))]
    story += [PageBreak(), Paragraph("SECTION II: RISK FACTORS", style)]
    for number, (kind, sentence) in enumerate([*risks.items(), ("other", OTHER)], 1):
        story += [Paragraph(f"{number}. {TITLES[kind]}", style), Paragraph(sentence, style)]
        if number == 2:
            story.append(PageBreak())
    story += [PageBreak(), Paragraph("SECTION III: INTRODUCTION", style)]

    def footer(canvas, doc):
        canvas.drawCentredString(A4[0] / 2, 30, str(doc.page))
    SimpleDocTemplate(str(path), pagesize=A4).build(story, footer, footer)
    return risks


def write_reading(company_id, name, risks):
    path = HERE / "pdfs" / f"{company_id}.pdf"
    path.parent.mkdir(exist_ok=True)
    risks = make_rhp(path, name, risks)
    store.save_json(DATA / "pages" / f"{company_id}.json", pdf.extract_risk_section(path))
    found = []
    for number, (kind, sentence) in enumerate([*risks.items(), ("other", OTHER)], 1):
        page = 3 if number <= 2 else 4
        found.append({"number": str(number), "start_page": page, "risk_type": kind,
                      "key_sentence": sentence, "sentence_page": page})
    store.save_json(DATA / "readings" / f"{company_id}.json",
                    {"complete": True, "model": "none, written by hand for the demo", "risks": found})
    return path


def run():
    for company_id, name, _, risks in PAST:
        write_reading(company_id, name, risks)
    new_pdf = write_reading(NEW[0], NEW[1], NEW[2])
    store.write_csv(DATA / "companies.csv", store.COMPANY_FIELDS, [
        {"company_id": c, "name": n, "listed_on": d,
         "rhp_url": f"https://example.com/{c}.pdf"} for c, n, d, _ in PAST])
    blank = dict.fromkeys(store.OUTCOME_FIELDS, "")
    store.write_csv(DATA / "outcomes.csv", store.OUTCOME_FIELDS, [
        {**blank, "company_id": c, "risk_type": k, "outcome": o, "labeller": "demo", **more}
        for c, k, o, more in OUTCOMES])
    main(["--data", str(DATA), "status"])
    main(["--data", str(DATA), "report", str(new_pdf), "--name", NEW[1], "--id", NEW[0],
          "--out", str(HERE / "sample_report.html"), "--fictional"])


if __name__ == "__main__":
    run()
