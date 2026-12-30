# Request lifecycle

```mermaid
flowchart TD
    A[Gradio on FastAPI] --> B{Input accepted?}
    B -->|No| R[Rejected]
    B -->|Yes| C{Redis hit?}
    C -->|Yes| D[Return result]
    C -->|No or offline| E[LangChain parallel analysis]
    E --> F[Skills]
    E --> G[Experience]
    E --> H[Education]
    E --> I[Relevance]
    F & G & H & I --> J[Validate and ground]
    J --> K{Route}
    K -->|Off topic| R
    K -->|Unsupported spans| L[Manual review]
    K -->|Complete, partial or missing| M[Redis TTL 3600 s]
    M --> D
```

## Responsibilities

- `api.py` and `ui.py` expose the interface. `modal_app.py` packages it for remote execution.
- `pipeline.py` owns the request trace, input check, cache lookup, generation observations and timing. `analysis.py` schedules the four calls. Local inference may queue them on one device.
- `llm.py` selects a provider. `prompts.py` separates instructions from the posting. `ticket.py` defines typed spans, the public JSON contract and the internal result record.
- `guard.py` checks exact word boundaries, optional wording, length and field type. `routing.py` and `replies.py` choose a status and explanation.
- `cache.py` stores results under a SHA-256 key. Only line endings and outer whitespace are normalized so case-sensitive spans remain valid. Bump the prompt version in `config.py` when changing instructions or extraction rules.

## Operational checks

Find the **jd-extraction** trace. A model run has four generation observations with input and output counts. Compare generation durations to root time because parallel durations overlap. A Redis hit has a lookup and no generations. The root includes cache status, route, warning count, elapsed milliseconds and tokens. Failed model calls raise a generic error to keep provider details out of the UI.

The health endpoint reports configuration only. Submit a sample to check inference and repeat it to verify cache connectivity. Source checks cannot resolve all ambiguous requirements. A reviewer should compare the result with the posting before making decisions.

The optional upload scripts publish the synthetic dataset and prompt snapshots to a configured Langfuse project. They run only when explicitly invoked. Runtime prompts remain local.
