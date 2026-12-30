from pathlib import Path

import modal

root = Path(__file__).resolve().parents[2]
image = (
    modal.Image.debian_slim(python_version="3.13")
    .pip_install_from_requirements(str(root / "requirements.txt"))
    .add_local_python_source("jdextractor")
)
app = modal.App("jd-skill-extractor")


@app.function(
    image=image, secrets=[modal.Secret.from_name("jd-extractor")], timeout=300
)
@modal.asgi_app()
def web():
    from jdextractor.api import app as api

    return api
