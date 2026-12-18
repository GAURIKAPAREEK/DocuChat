"""
llm_factory.py - Switch between OpenAI (or OpenRouter) and Gemini.

Install:
    pip install langchain-openai langchain-google-genai

.env keys:
    OPENAI_API_KEY=...      (supports both standard sk-... and OpenRouter sk-or-v1-... keys)
    GOOGLE_API_KEY=...      (or GEMINI_API_KEY=...)
"""
import os
from langchain_openai import ChatOpenAI
from langchain_google_genai import ChatGoogleGenerativeAI


DEFAULT_MODELS = {
    "openai": os.getenv("OPENAI_MODEL", "gpt-4o-mini"),
    "gemini": os.getenv("GEMINI_MODEL", "gemini-2.5-flash"),
}


def get_llm(provider: str = "openai", temperature: float = 0.0, streaming: bool = True):
    """Returns a LangChain chat model for the given provider."""
    provider = provider.strip().lower()
    model = DEFAULT_MODELS.get(provider)
    if model is None:
        raise ValueError(f"Unknown provider '{provider}'. Use: {list(DEFAULT_MODELS)}")

    if provider == "openai":
        api_key = os.getenv("OPENROUTER_API_KEY") or os.getenv("OPENAI_API_KEY", "")
        if not api_key:
            raise ValueError("OPENAI_API_KEY (or OPENROUTER_API_KEY) is missing in environment.")

        # Automatically route OpenRouter keys (sk-or-...) to OpenRouter
        if api_key.startswith("sk-or-"):
            or_model = model if "/" in model else f"openai/{model}"
            return ChatOpenAI(
                model=or_model,
                api_key=api_key,
                base_url="https://openrouter.ai/api/v1",
                temperature=temperature,
                streaming=streaming,
            )

        return ChatOpenAI(
            model=model,
            api_key=api_key,
            temperature=temperature,
            streaming=streaming,
        )

    if provider == "gemini":
        google_key = os.getenv("GOOGLE_API_KEY") or os.getenv("GEMINI_API_KEY", "")
        if not google_key:
            raise ValueError("GOOGLE_API_KEY (or GEMINI_API_KEY) is missing in environment.")
        return ChatGoogleGenerativeAI(
            model=model,
            google_api_key=google_key,
            temperature=temperature,
        )

    raise ValueError(f"Unsupported provider: '{provider}'")


if __name__ == "__main__":
    for p in ["openai", "gemini"]:
        try:
            llm = get_llm(p, streaming=False)
            print(p, "->", llm.invoke("Say hi in 5 words").content)
        except Exception as e:
            print(p, "failed:", e)
