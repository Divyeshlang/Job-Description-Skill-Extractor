"""Publish a snapshot for comparison with local prompts."""

from jdextractor.config import PROMPT_VERSION
from jdextractor.pipeline import telemetry
from jdextractor.prompts import RELEVANCE, SYSTEM, TASKS

if __name__ == "__main__":
    client = telemetry()
    if not client:
        raise SystemExit("Configure Langfuse credentials first.")
    prompts = {field: SYSTEM + "\n" + task for field, task in TASKS.items()}
    for key, value in dict(prompts, relevance=RELEVANCE).items():
        client.create_prompt(
            name="jd-" + key, prompt=value, labels=[PROMPT_VERSION], type="text"
        )
