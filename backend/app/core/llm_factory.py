"""
llm_factory.py - DocuChat me OpenAI / Gemini / Anthropic switch karne ke liye.

Install:
    pip install langchain-openai langchain-google-genai langchain-anthropic

.env me keys:
    OPENAI_API_KEY=...
    GOOGLE_API_KEY=...
    ANTHROPIC_API_KEY=...
"""
import os
from langchain_openai import ChatOpenAI
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_anthropic import ChatAnthropic

# Model names env se override ho sakte hain (naye models aate rehte hain)
DEFAULT_MODELS = {
    "openai": os.getenv("OPENAI_MODEL", "gpt-4o-mini"),
    "gemini": os.getenv("GEMINI_MODEL", "gemini-2.5-flash"),
    "anthropic": os.getenv("ANTHROPIC_MODEL", "claude-haiku-5-5"),
}


def get_llm(provider: str = "openai", temperature: float = 0.0, streaming: bool = True):
    """Provider ke hisaab se LangChain chat model return karta hai."""
    provider = provider.lower()
    model = DEFAULT_MODELS.get(provider)
    if model is None:
        raise ValueError(f"Unknown provider '{provider}'. Use: {list(DEFAULT_MODELS)}")

    if provider == "openai":
        return ChatOpenAI(model=model, temperature=temperature, streaming=streaming)
    if provider == "gemini":
        return ChatGoogleGenerativeAI(model=model, temperature=temperature)
    if provider == "anthropic":
        return ChatAnthropic(model=model, temperature=temperature, streaming=streaming)


# ---------------- FastAPI me use kaise karein ----------------
# from fastapi import FastAPI
# from pydantic import BaseModel
# from llm_factory import get_llm
#
# app = FastAPI()
#
# class ChatRequest(BaseModel):
#     question: str
#     provider: str = "openai"   # React dropdown se aayega
#
# @app.post("/chat")
# async def chat(req: ChatRequest):
#     llm = get_llm(req.provider)
#     # apni existing RAG chain me bas llm replace karo:
#     # chain = prompt | llm | StrOutputParser()
#     # answer = await chain.ainvoke({"context": ctx, "question": req.question})
#     ...

if __name__ == "__main__":
    for p in ["openai", "gemini", "anthropic"]:
        try:
            llm = get_llm(p, streaming=False)
            print(p, "->", llm.invoke("Say hi in 5 words").content)
        except Exception as e:
            print(p, "failed:", e)
