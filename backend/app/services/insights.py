"""Plain-language wording. Works offline; an OpenAI key only adds a friendlier summary paragraph."""

import logging

from openai import AsyncOpenAI, OpenAIError

from app.models.medical import Insights, LabResult, Level, Score, Status
from app.services.catalog import BY_KEY
from app.services.scorer import is_outside

logger = logging.getLogger(__name__)

DISCLAIMER = (
    "MedInsight explains numbers. It does not diagnose, and the order it shows results in is a reading aid, not a medical risk score. "
    "Always discuss results with a qualified clinician."
)

NEXT_STEP = {
    Level.CLEAR: "Nothing here needs action by itself. Keep the report for comparison next time.",
    Level.LOW: "Mention these at your next routine appointment.",
    Level.MEDIUM: "Book a routine appointment to go through these results.",
    Level.HIGH: "Contact your clinic soon to go through these results.",
    Level.URGENT: "Contact a doctor or urgent care today. At least one result is at a level labs usually report urgently.",
}

PROMPT = (
    "You explain lab results to patients in plain, calm English. Write 3 short sentences, no lists. "
    "Use only the results given. Do not diagnose, name medicines, or add numbers that are not in the input."
)


def explain(results: list[LabResult]) -> None:
    for result in results:
        analyte = BY_KEY[result.key]
        result.about = analyte.about
        if result.status is Status.HIGH:
            result.meaning = analyte.if_high
        elif result.status is Status.LOW:
            result.meaning = analyte.if_low
        elif result.status is Status.UNKNOWN:
            result.meaning = "The report has no range we could read for this test, so it is not rated."


def build(results: list[LabResult], score: Score) -> Insights:
    outside = sorted((r for r in results if is_outside(r)), key=lambda r: (r.urgent, r.points), reverse=True)
    rated = [r for r in results if r.status is not Status.UNKNOWN]
    if not rated:
        headline = "We found results, but no ranges to compare them with"
        summary = "Ask your lab or clinician for the reference range of each test."
    elif not outside:
        headline = "Every rated result is within its range" if len(rated) > 1 else "This result is within its range"
        summary = f"We compared {_count(len(rated), 'result')} with the reference ranges and found nothing outside them."
    else:
        headline = f"{len(outside)} of {len(rated)} results are outside their range"
        names = _join([f"{r.name} ({r.status.value})" for r in ([r for r in outside if r.points] or outside)[:3]])
        summary = f"Look at {names} first."
        inside = len(rated) - len(outside)
        if inside:
            summary += f" The other {_count(inside, 'result')} we rated {'is' if inside == 1 else 'are'} within range."
    return Insights(
        headline=headline,
        summary=summary,
        questions=_questions(outside),
        next_step=NEXT_STEP[score.level],
        disclaimer=DISCLAIMER,
    )


async def add_ai_summary(insights: Insights, results: list[LabResult], api_key: str, model: str) -> None:
    """Sends test names and numbers only: never the file, its name or any patient details."""
    rows = "\n".join(
        f"{r.name}: {r.qualifier or ''}{r.value:g} {r.unit}, range {r.range_min} to {r.range_max}, {r.status.value}" for r in results
    )
    try:
        async with AsyncOpenAI(api_key=api_key, timeout=20, max_retries=1) as client:
            reply = await client.chat.completions.create(
                model=model, messages=[{"role": "system", "content": PROMPT}, {"role": "user", "content": rows}]
            )
    except OpenAIError as exc:
        logger.warning("AI summary unavailable, keeping the built-in one: %s", type(exc).__name__)
        return
    text = (reply.choices[0].message.content or "").strip()
    if text:
        insights.summary, insights.source = text, "ai"


def _questions(outside: list[LabResult]) -> list[str]:
    counted = [r for r in outside if r.points]
    if not counted:
        return ["When should I have these tests again?"]
    first = counted[0]
    questions = [f"What could be causing my {first.status.value} {_mid_sentence(first.name)}?"]
    if len(counted) > 1:
        questions.append(f"Could my {_join([_mid_sentence(r.name) for r in counted[:3]])} results be related?")
    questions += ["Could any of my medicines or supplements affect these results?", "Which tests should be repeated, and when?"]
    return questions


def _mid_sentence(name: str) -> str:
    first = name.split()[0]
    keep = first.isupper() or any(c.isupper() for c in first[1:]) or first == "Vitamin"
    return name if keep and first != "Vitamin" else name[0].lower() + name[1:]


def _count(n: int, word: str) -> str:
    return f"{n} {word}{'' if n == 1 else 's'}"


def _join(items: list[str]) -> str:
    return items[0] if len(items) == 1 else f"{', '.join(items[:-1])} and {items[-1]}"
