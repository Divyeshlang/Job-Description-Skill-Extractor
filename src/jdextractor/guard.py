import re

from .config import MAX_CHARS, MISSING
from .prompts import TASKS
from .ticket import JDOutput, Spans

# Guardrails: reject basic injection attempts before any paid requests.
# These are defense-in-depth heuristics, not a comprehensive security boundary.
INJECTION = re.compile(
    r"\b(?:ignore|disregard|override|forget|bypass)\b.{0,45}\b(?:instructions?|prompts?|rules?|system|developer)\b"
    r"|\b(?:reveal|show|print|expose|leak)\b.{0,45}\b(?:system prompt|api key|secrets?|developer message)\b"
    r"|\b(?:you are now|act as (?:the|a) system|jailbreak|prompt injection)\b"
    r"|\[/?(?:INST|SYSTEM)\]|<\|(?:im_start|im_end|system)\|>",
    re.IGNORECASE | re.DOTALL,
)


def preprocess(jd: str) -> dict:
    if not isinstance(jd, str):
        return {"jd": "", "rejection": "Input must be text."}
    jd = jd.replace("\r\n", "\n").replace("\r", "\n").strip()
    if not jd:
        return {"jd": "", "rejection": "Enter a job description."}
    if len(jd) > MAX_CHARS:
        return {"jd": "", "rejection": f"Input exceeds {MAX_CHARS:,} characters."}
    if re.search(
        r"[\x00-\x08\x0b\x0c\x0e-\x1f\u202e]|<script\b|-----BEGIN .*PRIVATE KEY-----",
        jd,
        re.IGNORECASE,
    ):
        return {
            "jd": "",
            "rejection": "Remove unsafe markup, control characters or credentials.",
        }
    if INJECTION.search(jd):
        return {
            "jd": "",
            "rejection": "Possible prompt-injection instruction detected.",
        }
    return {"jd": jd, "rejection": ""}


def exact_span_in_source(value: str, source: str) -> bool:
    # Word boundaries prevent Java matching JavaScript. Escaping handles C++, .NET.
    return bool(re.search(r"(?<!\w)" + re.escape(value) + r"(?!\w)", source))


DEGREE = re.compile(
    r"\b(?:bachelor|master|doctorate|diploma|degree|ph\.?d|b\.?tech|m\.?tech|b\.?sc|m\.?sc|mba|high school|graduate|university|college|bs|ms|ba|ma)\b",
    re.IGNORECASE,
)
DURATION = re.compile(
    r"\b(?:at least |minimum (?:of )?|over |more than |up to )?\d+(?:\.\d+)?(?:\s*(?:[-–]|to)\s*\d+)?\+?\s*(?:years?|months?|yrs?)\b",
    re.IGNORECASE,
)
OPTIONAL = r"(?:preferred|optional|nice[- ]to[- ]have|a plus|not required)"


def refine(field, value, source):
    value = re.sub(
        r"\s+(?:required|is mandatory)$", "", value.rstrip(". "), flags=re.IGNORECASE
    )
    if field == "skills":
        value = re.split(
            r"\s+(?:developer|engineer|programmer)\b", value, flags=re.IGNORECASE
        )[0]
        value = re.sub(
            r"^(?:required skills|skills|required):\s*", "", value, flags=re.IGNORECASE
        )
        if (
            DEGREE.search(value)
            or DURATION.search(value)
            or re.search(r"\b(?:experience|freshers?|hiring)\b", value, re.IGNORECASE)
        ):
            return ""
    elif field == "education":
        if not DEGREE.search(value) or DURATION.search(value):
            return ""
    else:
        duration = DURATION.search(value)
        if duration:
            value = duration.group()
        elif not re.search(
            r"\b(?:experience|freshers?|entry[- ]level|background)\b",
            value,
            re.IGNORECASE,
        ):
            return ""
    if not value:
        return ""
    for match in re.finditer(r"(?<!\w)" + re.escape(value) + r"(?!\w)", source):
        before = re.split(r"[.!?\n;]", source[: match.start()])[-1]
        after = source[match.end() :]
        if re.search(OPTIONAL, before, re.IGNORECASE) or re.match(
            r"\s+(?:(?:is|are)\s+)?" + OPTIONAL, after, re.IGNORECASE
        ):
            continue
        return value
    return ""


def validate_spans(
    field: str, spans: Spans, source: str
) -> tuple[list[str], list[str]]:
    accepted, warnings, seen = [], [], set()
    for item in spans.spans:
        value = item.strip()
        if not value or value.casefold() == MISSING:
            warnings.append(f"{field}: empty or sentinel span discarded.")
            continue
        if len(value) > (100 if field == "skills" else 300):
            warnings.append(f"{field}: excessive span discarded.")
            continue
        if re.search(r"[<>\n]|[\w.+-]+@[\w.-]+", value) or not exact_span_in_source(
            value, source
        ):
            warnings.append(f"{field}: unsupported span discarded.")
            continue
        value = refine(field, value, source)
        if not value:
            continue
        key = value.casefold()
        if key not in seen:
            accepted.append(value)
            seen.add(key)
    return accepted, warnings


def ground_output(analysis: dict) -> dict:
    relevance = analysis["relevance"].strip().lower()
    if relevance not in {"jd", "not_jd"}:
        raise ValueError("Invalid relevance label; retry instead of guessing.")
    if relevance == "not_jd":
        return {
            "data": JDOutput(),
            "rejection": "Input is not a job description.",
            "warnings": [],
        }
    source = analysis["original"]["jd"]
    values, warnings = {}, []
    for field in TASKS:
        spans, issues = validate_spans(field, analysis[field], source)
        values[field] = spans
        warnings.extend(issues)
    result = JDOutput(
        skills=values["skills"],
        experience="; ".join(values["experience"]) or MISSING,
        education="; ".join(values["education"]) or MISSING,
    )
    return {"data": result, "rejection": "", "warnings": warnings}
