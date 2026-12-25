"""Take the Risk Factors section out of an RHP, page by page."""
import re

import pdfplumber

# Capitals only, because "Risk Factors" also ends ordinary lines of text.
START = re.compile(r"^\s*(?:SECTION\s+[IVXL\d]+\s*[-–—:.]*\s*)?RISK\s+FACTORS\s*$")
SECTION = re.compile(r"^\s*SECTION\s+[IVXL\d]+\b", re.I)
PAGE_NUMBER = re.compile(r"^\s*(?:page\s+)?(\d{1,4}|[ivxl]+)\s*$", re.I)
CONTENTS = re.compile(r"\.{4,}\s*\d+\s*$|\s\d{1,4}\s*$")


class SectionNotFound(Exception):
    pass


def split_page_number(text):
    """Return the text without its printed page number, and that number."""
    lines = text.rstrip().split("\n")
    match = PAGE_NUMBER.match(lines[-1]) if lines else None
    if match:
        return "\n".join(lines[:-1]), match.group(1)
    return "\n".join(lines), None


def start_line(lines):
    """Index of the Risk Factors heading if this page starts the section."""
    contents_lines = sum(bool(re.search(r"\.{4,}\s*\d+\s*$", line)) for line in lines)
    if contents_lines >= 3:
        return None
    for i, line in enumerate(lines[:15]):
        if START.match(line):
            return i
        # The heading is sometimes set on two lines.
        if SECTION.match(line) and i + 1 < len(lines) and START.match(lines[i + 1]):
            return i
    return None


def end_line(lines):
    """Index of the next section's heading, if there is one on this page."""
    for i, line in enumerate(lines):
        if SECTION.match(line) and line.upper() == line and not CONTENTS.search(line) \
                and "RISK FACTORS" not in line.upper():
            return i
    return None


def extract_risk_section(path, first_page=None, last_page=None):
    """Return [{"pdf_page", "printed_page", "text"}] for the Risk Factors section.

    first_page and last_page are PDF page numbers counted from 1. Give both when
    the headings in a document are not recognised.
    """
    if (first_page is None) != (last_page is None):
        raise ValueError("Give both the first and the last page, or neither.")
    pages, started = [], first_page is not None
    with pdfplumber.open(path) as pdf:
        numbers = range(first_page or 1, min(last_page or len(pdf.pages), len(pdf.pages)) + 1)
        for number in numbers:
            page = pdf.pages[number - 1]
            text = page.extract_text(x_tolerance_ratio=0.15) or ""
            page.close()
            body, printed = split_page_number(text)
            lines, finished = body.split("\n"), False
            if first_page is None:
                skip = 0
                if not started:
                    found = start_line(lines)
                    if found is None:
                        continue
                    started, skip = True, found + 1
                    lines = lines[found:]
                stop = end_line(lines[1:]) if skip else end_line(lines)
                if stop is not None:
                    lines, finished = lines[: stop + bool(skip)], True
            if any(line.strip() for line in lines):
                pages.append({"pdf_page": number, "printed_page": printed,
                              "text": "\n".join(lines)})
            if finished:
                return pages
    if first_page is None:
        problem = "the end of the Risk Factors section" if started else "a Risk Factors heading"
        raise SectionNotFound(
            f"Could not find {problem} in {path}. Open the PDF, note the first and last "
            "PDF page of the section, and pass them with --pages FIRST-LAST."
        )
    if not pages:
        raise SectionNotFound(f"No text on those pages of {path}. It may be a scanned PDF.")
    return pages
