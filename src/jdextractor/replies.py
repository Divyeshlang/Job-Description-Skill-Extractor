from langchain_core.runnables import RunnableLambda

from .config import MISSING
from .ticket import JDOutput, RunRecord


def make_record(payload: dict, route: str, reason: str) -> RunRecord:
    return RunRecord(
        data=payload.get("data", JDOutput()),
        route=route,
        reason=reason,
        warnings=payload.get("warnings", []),
    )


def missing_count(data: JDOutput) -> int:
    return (
        int(not data.skills)
        + int(data.experience == MISSING)
        + int(data.education == MISSING)
    )


def format_response_chains():
    reject = RunnableLambda(lambda p: make_record(p, "rejected", p["rejection"]))
    review = RunnableLambda(
        lambda p: make_record(
            p, "review", "Unsupported spans removed; check source manually."
        )
    )
    missing = RunnableLambda(
        lambda p: make_record(p, "missing", "No explicit qualifications were found.")
    )
    partial = RunnableLambda(
        lambda p: make_record(
            p, "partial", "Some requirements were not stated in the source."
        )
    )
    complete = RunnableLambda(
        lambda p: make_record(p, "complete", "All requested fields were found.")
    )
    return reject, review, missing, partial, complete
