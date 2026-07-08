import os
from functools import lru_cache
from langchain_groq import ChatGroq

DEFAULT_MODEL = os.getenv("GROQ_MODEL", "gemma2-9b-it")
LARGE_MODEL = os.getenv("GROQ_MODEL_LARGE", "llama-3.3-70b-versatile")


@lru_cache(maxsize=2)
def _build_llm(model_name: str, temperature: float = 0.2):
    return ChatGroq(
        model=model_name,
        temperature=temperature,
        api_key=os.getenv("GROQ_API_KEY"),
    )


def get_llm(large: bool = False, temperature: float = 0.2):
    """Return the small/fast model by default, or the larger model for harder reasoning."""
    model_name = LARGE_MODEL if large else DEFAULT_MODEL
    return _build_llm(model_name, temperature)
