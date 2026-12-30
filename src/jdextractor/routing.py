from langchain_core.runnables import RunnableBranch

from .replies import format_response_chains, missing_count


def build_router():
    reject, review, missing, partial, complete = format_response_chains()
    return RunnableBranch(
        (lambda x: bool(x["rejection"]), reject),
        (lambda x: bool(x["warnings"]), review),
        (lambda x: missing_count(x["data"]) == 3, missing),
        (lambda x: missing_count(x["data"]) > 0, partial),
        complete,
    )
