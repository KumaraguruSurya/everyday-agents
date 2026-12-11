"""Get the AI model, or None if there is no API key (then the app works without AI)."""

import os

from dotenv import load_dotenv

load_dotenv()

DEFAULT_MODEL = "llama-3.3-70b-versatile"


def get_llm():
    if not os.getenv("GROQ_API_KEY"):
        return None
    from langchain_groq import ChatGroq  # imported here so tests never need it

    return ChatGroq(model=os.getenv("GROQ_MODEL", DEFAULT_MODEL), temperature=0)
