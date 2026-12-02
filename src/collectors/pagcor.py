"""Extract hostname leads from PAGCOR's PDF registries and offshore warning."""

from datetime import date, datetime
from html.parser import HTMLParser
from io import BytesIO
import re

import pdfplumber
from pdfminer.pdfexceptions import PDFException

from ..normalize import normalize_domain


DOMAIN_COLUMNS = ("MAIN DOMAIN", "SUB-DOMAIN", "ADDITIONAL URL")
EDITION = re.compile(r"\bas of ([A-Za-z]+ \d{1,2}, \d{4})\b", re.IGNORECASE)
HOST_TOKEN = re.compile(r"(?:https?://)?(?:[a-z0-9-]+\.)+[a-z0-9-]+(?::[0-9]+)?(?:/[^\s,;<>()]*)?", re.I)


def parse_registry(payload: bytes, source_id: str) -> tuple[date, list[tuple[str, str]]]:
    if not payload.startswith(b"%PDF-"):
        raise ValueError("PAGCOR registry is not a PDF")
    game_column = "GAME OFFERING" if source_id == "pagcor-gsa" else "SUITE OF GAMES"
    editions = set()
    leads = []
    try:
        with pdfplumber.open(BytesIO(payload)) as document:
            if not 1 <= len(document.pages) <= 50:
                raise ValueError("unexpected PAGCOR registry page count")
            for page in document.pages:
                heading = page.extract_text() or ""
                match = EDITION.search(heading)
                if not match or "REGISTERED" not in heading.upper():
                    raise ValueError(f"PAGCOR page {page.page_number} has no dated registry heading")
                editions.add(datetime.strptime(match[1], "%B %d, %Y").date())
                tables = page.extract_tables()
                if len(tables) != 1:
                    raise ValueError(f"PAGCOR page {page.page_number} must contain one registry table")
                leads.extend(registry_rows(tables[0], page.page_number, game_column))
    except PDFException as exc:
        raise ValueError(f"invalid PAGCOR PDF: {exc}") from exc
    if len(editions) != 1 or not leads:
        raise ValueError("PAGCOR registry must have one edition date and at least one hostname")
    return editions.pop(), leads


def registry_rows(table: list[list[str | None]], page: int, game_column: str) -> list[tuple[str, str]]:
    if not table:
        raise ValueError(f"empty PAGCOR table on page {page}")
    header = tuple(" ".join((cell or "").upper().split()) for cell in table[0])
    if len(header) != 9 or header[2] != game_column or header[-3:] != DOMAIN_COLUMNS:
        raise ValueError(f"unexpected PAGCOR hostname columns on page {page}")

    leads = []
    for row_number, row in enumerate(table[1:], start=1):
        if len(row) != len(header):
            raise ValueError(f"unexpected PAGCOR row width on page {page}, row {row_number}")
        for column, cell in zip(DOMAIN_COLUMNS, row[-3:], strict=True):
            for token in re.split(r"[\s,;]+", cell or ""):
                if not HOST_TOKEN.fullmatch(token):
                    continue
                try:
                    hostname = normalize_domain(token if "://" in token else f"//{token}")
                except ValueError:
                    continue
                leads.append((hostname, f"page {page}, table row {row_number}, {column.lower()}"))
    return leads


class WarningParagraphs(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.paragraphs: list[tuple[set[str], str]] = []
        self.classes: set[str] | None = None
        self.text: list[str] = []

    def handle_starttag(self, tag, attrs):
        if tag == "p":
            self.classes = set((dict(attrs).get("class") or "").split())
            self.text = []

    def handle_data(self, data):
        if self.classes is not None:
            self.text.append(data)

    def handle_endtag(self, tag):
        if tag == "p" and self.classes is not None:
            self.paragraphs.append((self.classes, " ".join("".join(self.text).split())))
            self.classes = None


def parse_warning(payload: bytes) -> tuple[date, list[tuple[str, str]]]:
    parser = WarningParagraphs()
    parser.feed(payload.decode("utf-8"))
    parser.close()
    headings = [value for classes, value in parser.paragraphs if "head-banner" in classes]
    dates = [value for classes, value in parser.paragraphs if "date-posted" in classes]
    lists = [value for classes, value in parser.paragraphs if "body-text" in classes
             and re.match(r"^The sites? include\b", value, re.IGNORECASE)]
    if (len(headings) != 1 or "illegal offshore gaming" not in headings[0].lower()
            or len(dates) != 1 or len(lists) != 1):
        raise ValueError("unexpected PAGCOR offshore warning layout")
    observed_at = datetime.strptime(dates[0].split("|", 1)[-1].strip(), "%m.%d.%Y").date()
    leads = []
    tokens = (token.rstrip(".") for token in re.split(r"[\s,;()]+", lists[0]))
    for index, token in enumerate(filter(HOST_TOKEN.fullmatch, tokens), start=1):
        try:
            hostname = normalize_domain(token if "://" in token else f"//{token}")
        except ValueError:
            continue
        leads.append((hostname, f"named-sites paragraph, hostname {index}"))
    if not leads:
        raise ValueError("PAGCOR offshore warning has no named hostnames")
    return observed_at, leads
