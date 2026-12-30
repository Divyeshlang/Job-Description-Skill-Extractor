# Job Description Skill Extractor

Paste a job posting into Gradio to extract required skills, experience and education. The app shows the exact phrases it found, a completion status and a three-field JSON record. It runs locally with Ollama or uses Gemini with a Google API key.

[Open the local demo](http://127.0.0.1:7860/) · [Architecture](docs/ARCHITECTURE.md) · [Test results](docs/TESTING.md)

The demo link works on the computer running the server. GitHub hosts the source. No public application URL is configured.

## Problem and objectives

Job postings mix requirements with preferences, benefits and general responsibilities. Manual comparison is slow, and inferred qualifications can mislead applicants. This project aims to preserve the posting's wording, leave missing qualifications empty, remove unsupported claims, and make repeat requests faster and measurable.

For “Looking for Python developer with 3 years experience” the local model returned

```json
{
  "skills": ["Python"],
  "experience": "3 years",
  "education": "not_available"
}
```

## Workflow

1. FastAPI serves the Gradio interface and a configuration check at `/health`.
2. Input guardrails reject blank, oversized, suspicious or unsafe text before model calls.
3. Redis looks up a hash of the normalized posting, model and prompt version.
4. On a miss, LangChain runs four branches for relevance, skills, experience and education. Ollama or Gemini returns structured responses.
5. Pydantic validates the schema. Source matching and field checks discard unsupported spans, remove duplicates and filter common optional qualifications.
6. The router assigns complete, partial, missing, rejected or review. Redis retains eligible results for one hour. Langfuse records timing, cache activity, routing and per-generation token usage when enabled.

## Run locally

Use Python 3.13, uv, Ollama and a Redis server. Run these commands from the repository root. Start Ollama first. If Redis already runs on port 6379, skip the Docker command.

```sh
git clone https://github.com/Divyeshlang/Job-Description-Skill-Extractor.git
cd Job-Description-Skill-Extractor
uv sync --frozen
ollama pull llama3.2
docker run --rm -d --name jd-redis -p 127.0.0.1:6379:6379 redis:8
python -c "import shutil; shutil.copyfile('.env.example', '.env')"
uv run uvicorn jdextractor.api:app --host 127.0.0.1 --port 7860
```

Open the demo and choose the first example. Select **Extract requirements** twice to see the cache hit. The first call can take longer while Ollama loads the model. The JSON panel contains only the extracted fields.

For pip, activate a fresh Python environment, run `python -m pip install -r requirements.txt -e .` and omit the `uv run` prefix. The notebook uses the same installed package.

## Configuration

- Set `JD_MODEL=ollama:llama3.2` for local inference. For Gemini set `JD_MODEL` to a Gemini model ID available to your account and supply `GOOGLE_API_KEY`. Gemini receives the posting in each branch.
- Set `REDIS_URL` to your instance. Leave it empty to disable caching. A connection failure falls back to model execution. Cached fields can contain excerpts of the job description.
- With `LANGFUSE_LOCAL=true` the Langfuse SDK sends spans to the local console. For a dashboard, set `LANGFUSE_PUBLIC_KEY`, `LANGFUSE_SECRET_KEY` and the project’s `LANGFUSE_BASE_URL`. These credentials take precedence over console export. Restart after configuration changes.
- Use public sample text. Keep credentials in the ignored `.env` file or a secret manager. The demo has no sign-in or rate limiting.

## Test and evaluate

```sh
uv run python smoke.py
uv run python scripts/evaluate.py --repeats 2
```

The smoke suite uses controlled model responses and a real Redis connection when configured. Evaluation uses the selected model with caching disabled. It prints predictions, field matches, route accuracy, latency, tokens and consistency. Gemini runs can incur charges. See the [evaluation report](docs/TESTING.md) for limitations.

## Optional Modal deployment

The Modal entry point serves the same ASGI application. Authenticate with `uv run modal setup` and create a Modal secret named `jd-extractor` containing a Gemini model ID in `JD_MODEL`, a Google API key, a reachable Redis URL and Langfuse project settings. A cloud container cannot reach your laptop's localhost. Run `uv run modal deploy -m jdextractor.modal_app` and check the resulting endpoint. Add access controls before sharing a paid model endpoint.

The directory layout follows [ReviewPulse](https://github.com/SreeramKalluri-In/ReviewPulse). The package is named `jdextractor` and implements the supplied job extraction workflow.
