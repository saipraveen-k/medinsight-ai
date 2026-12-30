import pytest

from app.models.medical import Level, Severity
from app.services import insights
from app.services.catalog import ANALYTES
from app.services.extractor import extract
from app.services.scorer import score


def run(*lines):
    results = extract("\n".join(lines))
    return results, score(results)


@pytest.mark.parametrize(
    ("value", "severity", "points"), [(90, "none", 0), (105, "mild", 4), (115, "moderate", 10), (180, "marked", 20)]
)
def test_severity_grows_with_distance(value, severity, points):
    results, total = run(f"Glucose {value} mg/dL 70 - 100")
    assert (results[0].severity, total.value) == (Severity(severity), points)


def test_low_value_that_does_not_matter_adds_nothing():
    results, total = run("ALT 5 U/L 10 - 49")
    assert results[0].status == "low"
    assert (total.value, total.level) == (0, Level.CLEAR)


def test_urgent_value_overrides_the_score():
    _, total = run("Potassium 6.9 mmol/L 3.5 - 5.1")
    assert total.level is Level.URGENT


def test_urgent_check_needs_matching_units():
    _, total = run("Glucose 45 mmol/L 3.9 - 5.5")
    assert total.level is not Level.URGENT


def test_score_is_capped():
    _, total = run(*(f"{name} 999 mg/dL 1 - 2" for name in ("Glucose", "LDL", "Urea", "BUN", "Creatinine", "Triglycerides", "Calcium")))
    assert total.value == 100


def test_wording():
    results, total = run("Glucose 180 mg/dL 70 - 100", "Vitamin D 12 ng/mL 30 - 100", "Sodium 140 mmol/L 135 - 145")
    insights.explain(results)
    text = insights.build(results, total)
    assert text.headline == "2 of 3 results are outside their range"
    assert text.summary == "Look at Glucose (high) and Vitamin D (low) first. The other 1 result we rated is within range."
    assert text.questions[0] == "What could be causing my high glucose?"
    assert "vitamin D" in text.questions[1]


def test_catalogue_is_consistent():
    aliases = [alias for a in ANALYTES for alias in a.aliases]
    assert len(aliases) == len(set(aliases))
    assert all(a.about and a.if_high and a.if_low for a in ANALYTES)
