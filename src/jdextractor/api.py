import gradio as gr
from fastapi import FastAPI

from .ui import build_ui, engine

app = FastAPI(title="JD Extractor")


@app.get("/health")
def health():
    return {
        "status": "ready",
        "model": engine.model,
        "redis_configured": bool(engine.cache),
        "langfuse_configured": bool(engine.client),
    }


app = gr.mount_gradio_app(
    app, build_ui(), path="/", theme=gr.themes.Soft(primary_hue="teal")
)
