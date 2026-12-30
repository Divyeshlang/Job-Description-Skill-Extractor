from langchain_core.runnables import (
    RunnableLambda,
    RunnableParallel,
    RunnablePassthrough,
)

from .prompts import TASKS


def build_analysis(call):
    def branch(field):
        return RunnableLambda(lambda payload: call(field, payload["jd"]))

    return RunnableParallel(
        **{field: branch(field) for field in (*TASKS, "relevance")},
        original=RunnablePassthrough(),
    )
