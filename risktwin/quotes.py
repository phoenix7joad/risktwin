"""Check that a quote really appears on the page it is said to come from."""
import re
import unicodedata

MIN_LENGTH = 25
PLAIN = str.maketrans({"‘": "'", "’": "'", "“": '"', "”": '"', "‐": "-", "‑": "-",
                       "–": "-", "—": "-", "−": "-", "\u00ad": ""})


def normalise(text):
    """Remove differences that come from page layout. Words, digits and signs stay."""
    text = unicodedata.normalize("NFKC", text).translate(PLAIN)
    # A hyphen between letters may be a line-break hyphen, so drop it on both sides.
    text = re.sub(r"(?<=[A-Za-z])-\s*(?=[A-Za-z])", "", text)
    return re.sub(r"\s+", "", text)


def check_quote(quote, stated_page, pages):
    """Return (status, page).

    ok         the quote is on the stated page
    two_pages  it starts on the stated page and ends on the next one
    moved      it is on exactly one other page, which is returned
    missing    it was not found, so it must not be shown
    """
    wanted = normalise(quote)
    if len(wanted) < MIN_LENGTH:
        return "missing", None
    texts = {p["pdf_page"]: normalise(p["text"]) for p in pages}
    if wanted in texts.get(stated_page, ""):
        return "ok", stated_page
    if stated_page in texts and wanted in texts[stated_page] + texts.get(stated_page + 1, ""):
        # The sentence must begin on the stated page, not only on the next one.
        if wanted not in texts.get(stated_page + 1, ""):
            return "two_pages", stated_page
    elsewhere = [n for n, text in texts.items() if wanted in text]
    if len(elsewhere) == 1:
        return "moved", elsewhere[0]
    return "missing", None
