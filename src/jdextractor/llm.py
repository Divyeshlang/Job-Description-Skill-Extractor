import json
from typing import Literal

import httpx
from pydantic import BaseModel, ConfigDict

from .prompts import RELEVANCE, SYSTEM, TASKS
from .ticket import Spans


class Classification(BaseModel):
    model_config = ConfigDict(extra="forbid")
    label: Literal["jd", "not_jd"]


def generate(model, field, jd):
    relevance = field == "relevance"
    schema = Classification if relevance else Spans
    system = (
        (RELEVANCE if relevance else SYSTEM + "\n" + TASKS[field])
        + "\nRespond in JSON matching "
        + json.dumps(schema.model_json_schema())
    )
    if model.startswith("ollama:"):
        response = httpx.post(
            "http://127.0.0.1:11434/api/chat",
            timeout=180,
            trust_env=False,
            json={
                "model": model.split(":", 1)[1],
                "stream": False,
                "format": schema.model_json_schema(),
                "messages": [
                    {"role": "system", "content": system},
                    {"role": "user", "content": jd},
                ],
                "options": {"temperature": 0, "num_predict": 512, "num_ctx": 8192},
            },
        )
        data = response.raise_for_status().json()
        parsed = schema.model_validate_json(data["message"]["content"])
        usage = {"input": data["prompt_eval_count"], "output": data["eval_count"]}
    else:
        from langchain_google_genai import ChatGoogleGenerativeAI

        bot = ChatGoogleGenerativeAI(
            model=model, temperature=0, max_retries=2, timeout=45
        )
        result = bot.with_structured_output(
            schema, method="json_schema", include_raw=True
        ).invoke([("system", system), ("human", jd)])
        parsed = result["parsed"]
        if parsed is None:
            raise ValueError("Invalid model output")
        stats = result["raw"].usage_metadata or {}
        usage = {
            k: stats[k + "_tokens"]
            for k in ("input", "output")
            if k + "_tokens" in stats
        }
    return (parsed.label if relevance else parsed), usage
