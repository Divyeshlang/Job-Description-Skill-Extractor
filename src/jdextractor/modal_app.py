"""Single-container public demo. Only Gradio is exposed to the internet."""

import os
import subprocess
import time
from pathlib import Path

import modal

root = Path(__file__).resolve().parents[2]
image = (
    modal.Image.from_registry("ollama/ollama:latest", add_python="3.13")
    .entrypoint([])
    .apt_install("redis-server")
    .pip_install_from_requirements(str(root / "requirements.txt"))
    .env(
        {
            "OLLAMA_HOST": "127.0.0.1:11434",
            "OLLAMA_MODELS": "/opt/jd-models",
            "JD_MODEL": "ollama:llama3.2",
            "REDIS_URL": "redis://127.0.0.1:6379/0",
            "GRADIO_ANALYTICS_ENABLED": "False",
        }
    )
    .run_commands(
        "ollama serve >/tmp/ollama-build.log 2>&1 & pid=$!; sleep 3; ollama pull llama3.2 >/tmp/pull.log 2>&1 || { tail -c 600 /tmp/pull.log; exit 1; }; kill $pid"
    )
    .add_local_python_source("jdextractor")
)
app = modal.App("jd-skill-extractor")


@app.function(
    image=image,
    secrets=[modal.Secret.from_name("jd-extractor")],
    timeout=300,
    cpu=2.0,
    memory=5120,
    max_containers=1,
    scaledown_window=30,
)
@modal.concurrent(max_inputs=30)
@modal.asgi_app()
def web():
    import httpx
    from redis import Redis

    subprocess.Popen(
        [
            "redis-server",
            "--bind",
            "127.0.0.1",
            "--save",
            "",
            "--appendonly",
            "no",
            "--maxmemory",
            "64mb",
            "--maxmemory-policy",
            "allkeys-lru",
        ]
    )
    subprocess.Popen(["ollama", "serve"])
    cache = Redis.from_url(os.environ["REDIS_URL"])
    for _ in range(60):
        try:
            if (
                httpx.get("http://127.0.0.1:11434/api/tags")
                .raise_for_status()
                .json()["models"]
                and cache.ping()
            ):
                break
        except (httpx.HTTPError, ConnectionError):
            pass
        time.sleep(0.5)
    else:
        raise RuntimeError("Inference or Redis failed to start")
    from jdextractor.api import app as api

    return api
