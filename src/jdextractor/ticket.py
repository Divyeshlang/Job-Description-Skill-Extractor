from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from .config import MISSING


# Public API schema: exactly these three keys.
class JDOutput(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    skills: list[str] = Field(default_factory=list)
    experience: str = MISSING
    education: str = MISSING


# Internal model outputs are lists of verbatim source spans, even for fields
# that will ultimately be serialized as strings.
class Spans(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    spans: list[str] = Field(
        description="Exact, contiguous text spans copied from the JD; empty if absent."
    )


class RunRecord(BaseModel):
    model_config = ConfigDict(extra="forbid")
    data: JDOutput
    route: Literal["complete", "partial", "missing", "rejected", "review"]
    reason: str = ""
    warnings: list[str] = Field(default_factory=list)
    cache_hit: bool = False
    elapsed_ms: float = 0
    tokens: int = 0

    def json_output(self) -> dict:
        return self.data.model_dump()
