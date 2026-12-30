import gradio as gr

from .pipeline import configured

engine = configured()
examples = [
    "Hiring a backend developer. Required skills: Python, SQL and FastAPI. 3 years experience. Bachelor's degree in Computer Science required.",
    "Looking for Python developer with 3 years experience",
    "Required: JavaScript and React. Docker is optional.",
]


def extract(jd):
    try:
        result = engine.run(jd)
    except Exception:  # noqa: BLE001 - keep provider errors out of the browser
        raise gr.Error(
            "Extraction failed. Check the model connection and retry."
        ) from None
    data = result.data
    status = f"{result.route.title()} · {result.reason}"
    source = (
        "Redis hit" if result.cache_hit else "Model" if result.tokens else "Validation"
    )
    stats = f"{source}  ·  {result.elapsed_ms:,.0f} ms  ·  {result.tokens:,} tokens"
    return (
        status,
        ", ".join(data.skills) or "None stated",
        data.experience,
        data.education,
        result.json_output(),
        stats,
    )


def build_ui():
    with gr.Blocks(title="Job Description Skill Extractor") as demo:
        gr.Markdown(
            "# Job Description Skill Extractor\nFind required skills, experience and education in a job posting. Use public or sample postings only."
        )
        with gr.Row():
            with gr.Column():
                jd = gr.Textbox(
                    label="Job description",
                    lines=10,
                    placeholder="Paste a job posting or choose an example below…",
                    max_length=12000,
                )
                with gr.Row():
                    submit = gr.Button(
                        "Extract requirements", variant="primary", scale=3
                    )
                    clear = gr.ClearButton()
                gr.Examples(
                    [[x] for x in examples], inputs=jd, label="Try a sample posting"
                )
            with gr.Column():
                status = gr.Textbox(label="Extraction status", interactive=False)
                skills = gr.Textbox(label="Required skills", interactive=False)
                exp = gr.Textbox(label="Experience", interactive=False)
                edu = gr.Textbox(label="Education", interactive=False)
                with gr.Accordion("JSON output", open=False):
                    raw = gr.JSON(show_label=False)
                stats = gr.Textbox(label="Execution", interactive=False)
        outputs = [status, skills, exp, edu, raw, stats]
        submit.click(extract, jd, outputs, api_name="extract", concurrency_limit=1)
        clear.add([jd, *outputs])
    return demo
