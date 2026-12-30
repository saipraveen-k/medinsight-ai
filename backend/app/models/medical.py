from enum import StrEnum

from pydantic import BaseModel


class Category(StrEnum):
    BLOOD = "blood"
    SUGAR = "sugar"
    LIPIDS = "lipids"
    KIDNEY = "kidney"
    LIVER = "liver"
    ELECTROLYTES = "electrolytes"
    THYROID = "thyroid"
    VITAMINS = "vitamins"
    INFLAMMATION = "inflammation"


class Status(StrEnum):
    LOW = "low"
    NORMAL = "normal"
    HIGH = "high"
    UNKNOWN = "unknown"  # no usable reference range


class Severity(StrEnum):
    NONE = "none"
    MILD = "mild"
    MODERATE = "moderate"
    MARKED = "marked"


class Level(StrEnum):
    CLEAR = "clear"
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    URGENT = "urgent"


class RangeSource(StrEnum):
    REPORT = "report"  # printed next to the result by the lab
    TYPICAL = "typical"  # catalogue fallback for adults
    NONE = "none"


class LabResult(BaseModel):
    key: str
    name: str
    category: Category
    value: float
    qualifier: str | None = None  # "<" or ">" when the lab reports a limit
    unit: str
    range_min: float | None = None
    range_max: float | None = None
    range_source: RangeSource = RangeSource.NONE
    status: Status = Status.UNKNOWN
    severity: Severity = Severity.NONE
    points: int = 0
    urgent: bool = False
    about: str = ""
    meaning: str = ""
    source_line: str = ""


class CategorySummary(BaseModel):
    category: Category
    total: int
    outside: int
    points: int


class Score(BaseModel):
    value: int
    level: Level
    categories: list[CategorySummary]


class Insights(BaseModel):
    headline: str
    summary: str
    questions: list[str]
    next_step: str
    source: str = "rules"  # "rules" or "ai"
    disclaimer: str


class Analysis(BaseModel):
    id: str
    created_at: str
    results: list[LabResult]
    outside_count: int
    score: Score
    insights: Insights
