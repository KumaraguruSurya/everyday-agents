"""Get the AI model, or None if there is no API key (then the app works without AI).

NVIDIA and Groq both speak the same "OpenAI-style" API, so one client works for both:
only the web address, the key and the model name change.
"""

import os

from dotenv import load_dotenv

load_dotenv()

PROVIDERS = {
    # provider: (key name, web address, default model)
    "nvidia": ("NVIDIA_API_KEY", "https://integrate.api.nvidia.com/v1", "meta/llama-3.3-70b-instruct"),
    "groq": ("GROQ_API_KEY", "https://api.groq.com/openai/v1", "llama-3.3-70b-versatile"),
}


def get_llm():
    provider = os.getenv("LLM_PROVIDER", "nvidia").lower()
    if provider not in PROVIDERS:
        raise ValueError(f"LLM_PROVIDER must be one of: {', '.join(PROVIDERS)}")

    key_name, base_url, default_model = PROVIDERS[provider]
    api_key = os.getenv(key_name)
    if not api_key:
        return None

    from langchain_openai import ChatOpenAI  # imported here so tests never need it

    return ChatOpenAI(
        base_url=base_url,
        api_key=api_key,
        model=os.getenv("LLM_MODEL", default_model),
        temperature=0,
        timeout=30,
        max_retries=2,
    )
