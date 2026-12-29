"""A simple, readable score: every result outside its range adds points by how far outside it is.

This orders what to look at first. It is not a clinically validated risk model, and the app says so.
"""

from app.models.medical import CategorySummary, LabResult, Level, Score, Severity, Status
from app.services.catalog import BY_KEY
from app.services.extractor import normal_unit

POINTS = {Severity.NONE: 0, Severity.MILD: 4, Severity.MODERATE: 10, Severity.MARKED: 20}
MEDIUM_FROM, HIGH_FROM = 25, 60


def score(results: list[LabResult]) -> Score:
    for result in results:
        _rate(result)

    total = min(sum(r.points for r in results), 100)
    if any(r.urgent for r in results):
        level = Level.URGENT
    elif total == 0:
        level = Level.CLEAR
    elif total < MEDIUM_FROM:
        level = Level.LOW
    elif total < HIGH_FROM:
        level = Level.MEDIUM
    else:
        level = Level.HIGH

    categories = []
    for category in dict.fromkeys(r.category for r in results):
        group = [r for r in results if r.category == category]
        categories.append(
            CategorySummary(
                category=category,
                total=len(group),
                outside=sum(is_outside(r) for r in group),
                points=sum(r.points for r in group),
            )
        )
    return Score(value=total, level=level, categories=categories)


def is_outside(result: LabResult) -> bool:
    return result.status in (Status.LOW, Status.HIGH)


def _rate(result: LabResult) -> None:
    analyte = BY_KEY[result.key]
    if normal_unit(result.unit) == normal_unit(analyte.unit):
        below = analyte.urgent_below is not None and result.value <= analyte.urgent_below and result.qualifier != ">"
        above = analyte.urgent_above is not None and result.value >= analyte.urgent_above and result.qualifier != "<"
        result.urgent = below or above

    if not is_outside(result):
        return
    result.severity = severity(result)
    matters = analyte.high_matters if result.status is Status.HIGH else analyte.low_matters
    result.points = POINTS[result.severity] if matters else 0


def severity(result: LabResult) -> Severity:
    low, high = result.range_min, result.range_max
    if low is None and high is None:
        return Severity.MILD  # flagged by the lab, but no range to measure against
    bound = high if result.status is Status.HIGH else low
    # Distance past the limit, compared with the width of the range (or the limit itself if one-sided).
    scale = high - low if low is not None and high is not None else bound
    distance = abs(result.value - bound) / scale if scale else 1.0
    if distance <= 0.25:
        return Severity.MILD
    return Severity.MODERATE if distance <= 0.75 else Severity.MARKED
