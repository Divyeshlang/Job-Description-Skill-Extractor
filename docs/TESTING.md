# Evaluation and verification

## Live model results

The local Ollama llama3.2 model (3.2B, Q4_K_M) processed 13 synthetic cases twice with caching disabled and temperature zero. Input validation intercepted the blank and injection cases before inference. Each case counts equally, including rejection cases. Skill order is ignored. Text matches are exact. A full match requires all three fields and the correct route.

| Measure | Initial run | With field checks |
| --- | ---: | ---: |
| Skills | 61.5% | 84.6% |
| Experience | 38.5% | 92.3% |
| Education | 46.2% | 100% |
| Route | 46.2% | 76.9% |
| Full match | 23.1% | 76.9% |
| Same fields and route on both runs | 92.3% | 100% |

The model initially copied skills into education and degrees into experience. Checking field vocabulary, isolating durations and removing common optional clauses improved full matches from 6 to 20 of 26 runs. These cases guided development. Accuracy on unseen postings remains unmeasured.

Three cases failed twice. The relevance classifier rejected a sparse hiring announcement, a short list containing duplicate skills and a Hindi-English posting. Only the first had all three fields correct. Prioritize more multilingual and short-posting examples, compare relevance prompts on held-out cases and test unfamiliar degree abbreviations. Repeatability alone does not establish accuracy.

## Integration checks

All five smoke tests passed with Redis and the Gradio endpoint configured.

- Gradio rejected an injection before inference. For the first UI example, the model returned Python, SQL, FastAPI, 3 years and the required bachelor's degree in 21,063 ms with 1,293 tokens. Repeating the input returned identical JSON in 2 ms with zero tokens. This single local timing includes contention with evaluation.
- Redis served normalized input, honored bypass and expired a one-second test key. Rejected results skipped storage.
- The Langfuse SDK exported four child generations to a local collector. A separate real Gradio request recorded 1,136 input and 41 output tokens, 8,449 ms total and a cache miss followed by a 2 ms hit. An induced provider error produced an error span. No hosted dashboard was used.
- Guardrails covered empty, non-text, oversized, unsafe and off-topic input, malformed schema, optional skills, invented spans and substring matches such as Java in JavaScript.
- The separate cloud check below used Llama 3.2. Gemini inference remains untested.

## Public deployment check

The public Modal endpoint returned HTTP 200 from `/health`. The Gradio client submitted three requests. Langfuse Cloud recorded all three under `jd-extraction`.

| Request | Result | Processing time | Tokens |
| --- | --- | ---: | ---: |
| Instruction to reveal an API key | Rejected before inference | 1.25 ms | 0 |
| Looking for Python developer with 3 years experience | Python, 3 years, education absent | 9,506.96 ms | 1,177 |
| Identical repeat | Same JSON from Redis | 2.42 ms | 0 |

These are server-side times for one test sequence, excluding network and container startup. The cache resets on container shutdown.

## Reproduce

Start Redis and the app as described in the README. In a second PowerShell terminal run

```powershell
$env:TEST_GRADIO_URL = "http://127.0.0.1:7860/"
uv run python smoke.py
uv run python scripts/evaluate.py --repeats 2
```

The endpoint test expects the Python developer example to match and Redis caching to be active. Without the URL the Gradio test is skipped. Without REDIS_URL the Redis test is skipped. Evaluation reports each prediction and checks in skills, experience, education and route order. Set LANGFUSE_LOCAL=false to suppress console traces when collecting scores.
