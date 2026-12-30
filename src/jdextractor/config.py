import os

from dotenv import load_dotenv

load_dotenv()
MODEL = os.getenv("JD_MODEL") or (
    os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")
    if os.getenv("GOOGLE_API_KEY") or os.getenv("GEMINI_API_KEY")
    else "ollama:llama3.2"
)
PROMPT_VERSION = "jd-extractor-v2"
MISSING = "not_available"
MAX_CHARS = 12_000
