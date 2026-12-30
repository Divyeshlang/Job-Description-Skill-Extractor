import os
import time
from contextlib import nullcontext
from threading import Lock

from .analysis import build_analysis
from .cache import QueryCache
from .config import MODEL
from .guard import ground_output, preprocess
from .llm import generate
from .replies import make_record
from .routing import build_router


def telemetry(*, local=False):
    if os.getenv("LANGFUSE_PUBLIC_KEY") and os.getenv("LANGFUSE_SECRET_KEY"):
        from langfuse import get_client

        return get_client()
    if local and os.getenv("LANGFUSE_LOCAL", "").lower() == "true":
        from langfuse import Langfuse
        from opentelemetry.sdk.trace.export import ConsoleSpanExporter

        return Langfuse(
            public_key="pk-lf-local",
            secret_key="sk-lf-local",
            span_exporter=ConsoleSpanExporter(),
            flush_at=1,
        )


class JobExtractor:
    def __init__(self, model=MODEL, generate_fn=generate, cache=None, client=None):
        self.model = model
        self.generate = generate_fn
        self.cache = cache
        self.client = client

    def observe(self, name, **kwargs):
        return (
            self.client.start_as_current_observation(name=name, **kwargs)
            if self.client
            else nullcontext()
        )

    def run(self, jd, use_cache=True):
        start = time.perf_counter()
        tokens = 0
        lock = Lock()

        def call(field, source):
            nonlocal tokens
            with self.observe(field, as_type="generation", model=self.model) as gen:
                try:
                    answer, usage = self.generate(self.model, field, source)
                except Exception:  # noqa: BLE001 - redact provider errors before tracing
                    raise RuntimeError("Model generation failed") from None
                if gen:
                    gen.update(usage_details=usage)
                with lock:
                    tokens += sum(usage.values())
                return answer

        with self.observe("jd-extraction") as trace:
            checked = preprocess(jd)
            source = checked["jd"]
            status = "disabled"
            key = None
            result = None
            if checked["rejection"]:
                result = make_record(checked, "rejected", checked["rejection"])
            elif self.cache and use_cache:
                key = self.cache.key(source, self.model)
                with self.observe("redis-lookup") as span:
                    result, status = self.cache.get(key, source)
                    if span:
                        span.update(metadata={"cache": status})
            if result is None:
                analysis = build_analysis(call).invoke(checked)
                with self.observe("ground-and-route"):
                    result = build_router().invoke(ground_output(analysis))
                if key:
                    status += ":" + self.cache.put(key, result)
            result.tokens = tokens
            result.elapsed_ms = round(1000 * (time.perf_counter() - start), 2)
            if trace:
                trace.update(
                    metadata={
                        "route": result.route,
                        "cache": status,
                        "tokens": tokens,
                        "elapsed_ms": result.elapsed_ms,
                        "warnings": len(result.warnings),
                    }
                )
            return result


def configured():
    url = os.getenv("REDIS_URL")
    return JobExtractor(
        cache=QueryCache(url) if url else None, client=telemetry(local=True)
    )
