from pathlib import Path

import pytest

from app.models.medical import RangeSource, Status
from app.services.extractor import NoText, UnreadablePDF, extract, parse_line, read_pdf

FIXTURES = Path(__file__).parent / "fixtures"


def results_of(name):
    return {r.key: r for r in extract(read_pdf((FIXTURES / f"{name}.pdf").read_bytes()))}


def test_reference_ranges_are_not_read_as_results():
    """Regression: 'Glucose 110 mg/dL 70 - 100' used to produce three glucose results."""
    results = extract("Glucose 110 mg/dL 70 - 100")
    assert [(r.key, r.value, r.range_min, r.range_max) for r in results] == [("glucose", 110, 70, 100)]


def test_normal_blood_count_has_nothing_outside():
    results = results_of("blood-count")
    assert len(results) == 8
    assert {r.status for r in results.values()} == {Status.NORMAL}


def test_metabolic_panel():
    results = results_of("metabolic-panel")
    assert len(results) == 11
    assert {k for k, r in results.items() if r.status is Status.HIGH} == {"glucose", "potassium", "bun", "creatinine", "ast", "alt"}


def test_lipid_profile_skips_ratio_and_reads_one_sided_ranges():
    results = results_of("lipid-profile")
    assert set(results) == {"total_cholesterol", "hdl", "ldl", "triglycerides", "vldl"}
    assert results["hdl"].status is Status.LOW
    assert (results["ldl"].range_min, results["ldl"].range_max) == (None, 130)


@pytest.mark.parametrize(
    ("line", "key", "value", "low", "high", "status"),
    [
        ("WBC Count H10570 /cmm 4000 - 10000", "wbc", 10570, 4000, 10000, "high"),
        ("Fasting Blood Sugar H 141.0 mg/dL 74 - 106", "fasting_glucose", 141, 74, 106, "high"),
        ("AST (SGOT) <10 U/L 15.00 - 40.00", "ast", 10, 15, 40, "low"),
        ("Total Protein >12.00 g/dL 5.70 - 8.20", "total_protein", 12, 5.7, 8.2, "high"),
        ("Vitamin B12 L < 148 pg/mL 187 - 833", "vitamin_b12", 148, 187, 833, "low"),
        ("HDL Cholesterol 60.0 mg/dL Low: <40.0", "hdl", 60, 40, None, "normal"),
        ("Cholesterol 189.0 mg/dL Desirable : <200", "total_cholesterol", 189, None, 200, "normal"),
        ("Neutrophils Microscopic 73 % 40 - 80 7716 /cmm 2000 - 6700", "neutrophils", 73, 40, 80, "normal"),
        ("Platelet Count 1,50,000 /cmm 1,50,000 - 4,10,000", "platelets", 150000, 150000, 410000, "normal"),
        ("TSH - Thyroid Stimulating Hormone 0.8199 microIU/mL 0.35 - 4.94", "tsh", 0.8199, 0.35, 4.94, "normal"),
        ("Hemoglobin: 13.5 g/dL 12.0 to 15.5", "hemoglobin", 13.5, 12, 15.5, "normal"),
        ("LDL 130 mg/dL < 130", "ldl", 130, None, 130, "high"),
    ],
)
def test_row_styles(line, key, value, low, high, status):
    result = parse_line(line)
    assert (result.key, result.value, result.range_min, result.range_max, result.status) == (key, value, low, high, status)
    assert result.range_source is RangeSource.REPORT


@pytest.mark.parametrize(
    "line",
    [
        "Hb A2 2.8 % 2.2 - 3.2",  # not total hemoglobin
        "Cholesterol/HDL Ratio 6.4 - < 5.0",
        "Glucose 2",
        "increased AST, ALT levels. NAFLD is considered as hepatic manifestation",
        "Age: 50 years",
        "Microalbumin (per urine volume) 10.50 mg/L < 16.7",
        "",
    ],
)
def test_lines_that_are_not_known_results(line):
    assert parse_line(line) is None


def test_typical_range_only_when_units_match():
    typical = parse_line("HbA1c H 7.10 % For Screening:")
    assert (typical.range_source, typical.range_max, typical.status) == (RangeSource.TYPICAL, 5.6, Status.HIGH)
    other_unit = parse_line("Glucose 6.1 mmol/L")
    assert (other_unit.range_source, other_unit.status) == (RangeSource.NONE, Status.UNKNOWN)


def test_abnormal_band_is_not_used_as_the_normal_range():
    result = parse_line("Vitamin D 25 ng/mL Deficiency : < 10")
    assert (result.range_source, result.range_min, result.status) == (RangeSource.TYPICAL, 30, Status.LOW)


def test_limit_result_that_cannot_be_judged():
    assert parse_line("Creatinine <2.0 mg/dL 0.6 - 1.2").status is Status.UNKNOWN


def test_unreadable_and_empty_pdfs():
    with pytest.raises(UnreadablePDF):
        read_pdf(b"%PDF-1.4 broken")
    import io

    from reportlab.pdfgen.canvas import Canvas

    buffer = io.BytesIO()
    canvas = Canvas(buffer)
    canvas.showPage()
    canvas.save()
    with pytest.raises(NoText):
        read_pdf(buffer.getvalue())
