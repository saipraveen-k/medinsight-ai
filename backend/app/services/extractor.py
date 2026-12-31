"""Turns the text of a lab report into results.

A lab report is a table: name, result, unit, reference range. Each line is read as one row, the name
must match a known test exactly, and only the first number after the name is the result. Numbers in the
range column are therefore never mistaken for results.
"""

import io
import re

import pdfplumber
from pdfminer.pdfparser import PDFSyntaxError
from pdfplumber.utils.exceptions import PdfminerException

from app.models.medical import LabResult, RangeSource, Status
from app.services.catalog import BY_ALIAS, Analyte


class UnreadablePDF(Exception):
    """The file is not a PDF we can open."""


class NoText(Exception):
    """The PDF has no text layer, for example a scan or photo."""


class TooManyPages(Exception):
    """The PDF is longer than the server is set to read."""


_NUM = r"\d[\d,]*(?:\.\d+)?"
_RESULT = re.compile(rf"(?:^|[\s:])(?P<flag>[HL](?=[\s\d<>]))?\s*(?P<op>[<>])?\s*(?P<value>{_NUM})(?=\s|$|[%a-zA-Zµμ/*])")
_BETWEEN = re.compile(rf"({_NUM})\s*(?:-|–|—|to)\s*({_NUM})(?![\d/])")
_LIMIT = re.compile(rf"(?P<label>[A-Za-z][A-Za-z \-]*?)?\s*:?\s*(?P<op><=|>=|<|>|≤|≥|up to)\s*(?P<num>{_NUM})", re.I)
_GOOD_LABELS = {"", "normal", "desirable", "optimal", "reference", "negative", "non reactive", "non-reactive", "adult", "adults"}
_NAME_NOISE = re.compile(r"\b(serum|plasma|whole blood|microscopic|automated|calculated|level|edta)\b")
_RATIO_UNIT = re.compile(r"^(micro\s+\S+|\S+)", re.I)


def read_pdf(data: bytes, max_pages: int | None = None) -> str:
    try:
        with pdfplumber.open(io.BytesIO(data)) as pdf:
            if max_pages and len(pdf.pages) > max_pages:
                raise TooManyPages
            lines = []
            for page in pdf.pages:
                lines.append(page.extract_text() or "")
                page.close()  # frees the page, so a long report does not fill the memory
            text = "\n".join(lines)
    except (PDFSyntaxError, PdfminerException, ValueError) as exc:
        raise UnreadablePDF from exc
    if not text.strip():
        raise NoText
    return text


def extract(text: str) -> list[LabResult]:
    found: dict[str, LabResult] = {}
    for line in text.splitlines():
        result = parse_line(line.strip())
        if result and result.key not in found:
            found[result.key] = result
    return list(found.values())


def parse_line(line: str) -> LabResult | None:
    for match in _RESULT.finditer(line):
        analyte = _find(line[: match.start()])
        if analyte:
            return _build(analyte, match, line)
    return None


def _find(raw: str) -> Analyte | None:
    outside = _clean(re.sub(r"\([^)]*\)", " ", raw))
    if outside in BY_ALIAS:
        return BY_ALIAS[outside]
    return BY_ALIAS.get(_clean(raw))


def _clean(name: str) -> str:
    name = re.sub(r"[^a-z0-9]+", " ", name.lower())
    return " ".join(_NAME_NOISE.sub(" ", name).split())


def _build(analyte: Analyte, match: re.Match, line: str) -> LabResult | None:
    value = _number(match["value"])
    rest = line[match.end() :].strip()
    unit = _unit(rest)
    low, high, exclusive = _printed_range(rest[len(unit) :] if unit else rest)
    source = RangeSource.REPORT
    if low is None and high is None:
        # Without a unit or a range this is a sentence that starts with a test name, not a result row.
        if not unit:
            return None
        if normal_unit(unit) == normal_unit(analyte.unit):
            low, high, source = analyte.low, analyte.high, RangeSource.TYPICAL
        else:
            source = RangeSource.NONE

    status = _status(value, match["op"], low, high, exclusive)
    if status is Status.UNKNOWN and match["flag"]:
        status = Status.HIGH if match["flag"] == "H" else Status.LOW
    return LabResult(
        key=analyte.key,
        name=analyte.name,
        category=analyte.category,
        value=value,
        qualifier=match["op"],
        unit=unit,
        range_min=low,
        range_max=high,
        range_source=source,
        status=status,
        source_line=line[:160],
    )


def _number(text: str) -> float:
    return float(text.replace(",", ""))


def _unit(rest: str) -> str:
    """The unit is the first word after the result, if that word is not already the range."""
    match = _RATIO_UNIT.match(rest)
    if not match:
        return ""
    word = match[0]
    if re.match(r"^x?10[\^*]", word, re.I) or not re.match(r"^[\d<>≤≥\-–:(*]", word):
        return "" if word.lower() in {"up", "normal", "desirable", "h", "l"} else word
    return ""


def _printed_range(text: str) -> tuple[float | None, float | None, bool]:
    between = _BETWEEN.search(text)
    limit = _LIMIT.search(text)
    if between and (not limit or between.start() < limit.start()):
        # "Borderline High : 200 - 239" names an abnormal band, not the normal range.
        label = text[: between.start()].strip(" :-").lower()
        if label in _GOOD_LABELS:
            return _number(between[1]), _number(between[2]), False
        return None, None, False
    if limit:
        label = (limit["label"] or "").strip().lower()
        number, op = _number(limit["num"]), limit["op"].lower()
        if label == "low" and op == "<":  # "Low: <40" means 40 and above is fine
            return number, None, False
        if label in _GOOD_LABELS:
            if op in {"<", "<=", "≤", "up to"}:
                return None, number, op == "<"
            return number, None, op == ">"
    return None, None, False


def _status(value: float, op: str | None, low: float | None, high: float | None, exclusive: bool) -> Status:
    if low is None and high is None:
        return Status.UNKNOWN
    if op == "<":  # the true value is somewhere below `value`
        if low is not None and value <= low:
            return Status.LOW
        return Status.NORMAL if high is None or value <= high else Status.UNKNOWN
    if op == ">":
        if high is not None and value >= high:
            return Status.HIGH
        return Status.NORMAL if low is None or value >= low else Status.UNKNOWN
    if low is not None and (value < low or (exclusive and high is None and value == low)):
        return Status.LOW
    if high is not None and (value > high or (exclusive and value == high)):
        return Status.HIGH
    return Status.NORMAL


def normal_unit(unit: str) -> str:
    u = unit.lower().replace("µ", "u").replace("μ", "u").replace(" ", "").replace("*", "^")
    u = u.replace("micro", "u").removeprefix("x")
    return {
        "thou/ul": "10^3/ul", "k/ul": "10^3/ul", "10^9/l": "10^3/ul",
        "million/ul": "10^6/ul", "mill/ul": "10^6/ul", "million/cmm": "10^6/ul", "10^12/l": "10^6/ul",
        "meq/l": "mmol/l", "iu/l": "u/l", "gm/dl": "g/dl", "g%": "g/dl", "miu/l": "uiu/ml", "uiu/ml": "uiu/ml",
        "mm/1hr": "mm/hr", "mm/h": "mm/hr",
    }.get(u, u)
