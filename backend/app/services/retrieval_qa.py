import requests
import json
from typing import Generator
from app.db.vector_store import get_vector_store
from app.core.config import settings

# Itne characters tak ke document ka POORA text model ko bhejenge (~30k tokens).
# gpt-4o-mini ki context window 128k hai, isliye ye safe hai.
FULL_DOC_MAX_CHARS = 120_000


def format_docs(docs):
    formatted = []
    for doc in docs:
        page = doc.metadata.get("page", "Unknown")
        source = doc.metadata.get("source", "Unknown")
        formatted.append(f"[Source: {source}, Page {page}]\n{doc.page_content}")
    return "\n\n---\n\n".join(formatted)


def get_full_doc_context(vector_store, doc_id: str):
    """
    Ek document ke saare chunks page aur position ke order mein jodkar
    poora text banata hai. Agar document bahut bada hai to None deta hai
    (tab MMR retrieval use hoga).
    Returns: (text or None, chunk_count)
    """
    data = vector_store.get(
        where={"document_id": doc_id},
        include=["documents", "metadatas"],
    )
    docs = data.get("documents") or []
    metas = data.get("metadatas") or []
    if not docs:
        return None, 0

    pairs = sorted(
        zip(docs, metas),
        key=lambda p: (p[1].get("page", 0), p[1].get("start_index", 0)),
    )
    text = "\n".join(f"[Page {m.get('page', 0)}] {d}" for d, m in pairs)
    if len(text) > FULL_DOC_MAX_CHARS:
        return None, len(docs)
    return text, len(docs)


def stream_openrouter_api(messages: list) -> Generator[str, None, None]:
    """Manual SSE streaming from OpenRouter."""
    try:
        response = requests.post(
            url="https://openrouter.ai/api/v1/chat/completions",
            headers={
                "Authorization": f"Bearer {settings.OPENAI_API_KEY}",
                "HTTP-Referer": "http://localhost:3000",
                "X-OpenRouter-Title": "Production RAG Stream Engine",
                "Content-Type": "application/json",
            },
            data=json.dumps({
                "model": "openai/gpt-4o-mini",
                "messages": messages,
                "temperature": 0.0,
                "stream": True,
            }),
            stream=True,
            timeout=60,
        )

        response.raise_for_status()

        for line in response.iter_lines():
            if line:
                line_txt = line.decode("utf-8")
                if line_txt.startswith("data: "):
                    data_str = line_txt[6:]
                    if data_str.strip() == "[DONE]":
                        break
                    try:
                        payload = json.loads(data_str)
                        if "error" in payload:
                            yield f"\n\n[OpenRouter Error: {payload['error'].get('message', 'Unknown Error')}]"
                            break

                        choices = payload.get("choices", [])
                        if choices:
                            delta = choices[0].get("delta", {}).get("content", "")
                            if delta:
                                yield delta
                    except Exception:
                        continue
    except Exception as e:
        yield f"\n\n[System Error: LLM Connection Failed - {str(e)}]"


def answer_query_stream(
    query: str, chat_history: list = None, filter_doc_id: str = None
) -> Generator[str, None, None]:
    vector_store = get_vector_store()

    try:
        total_docs = vector_store._collection.count()
    except Exception:
        total_docs = 5

    if total_docs == 0:
        msg = (
            "Koi document nahi mila. Server restart ke baad purana data "
            "chala jaata hai, isliye PDF dobara upload karein."
        )
        yield json.dumps({"type": "chunk", "content": msg}) + "\n"
        return

    context_str = None
    citations = []

    # --- Raasta 1: chhota/medium PDF -> poora text seedha model ko ---
    if filter_doc_id:
        full_text, chunk_count = get_full_doc_context(vector_store, filter_doc_id)
        if chunk_count == 0:
            msg = (
                "Ye document abhi process ho raha hai ya mila nahi. "
                "Kuch second ruko ya PDF dobara upload karo."
            )
            yield json.dumps({"type": "chunk", "content": msg}) + "\n"
            return
        if full_text:
            context_str = full_text
            yield json.dumps({"type": "citations", "citations": []}) + "\n"

    # --- Raasta 2: bada PDF (ya document_id nahi) -> MMR retrieval ---
    if context_str is None:
        search_kwargs = {
            "k": min(8, total_docs),
            "fetch_k": min(30, total_docs),
            "lambda_mult": 0.7,
        }
        if filter_doc_id:
            search_kwargs["filter"] = {"document_id": filter_doc_id}

        retriever = vector_store.as_retriever(
            search_type="mmr", search_kwargs=search_kwargs
        )
        docs = retriever.invoke(query)

        citations = [
            {
                "page": doc.metadata.get("page", "Unknown"),
                "source": doc.metadata.get("source", "Unknown"),
                "content_snippet": doc.page_content[:150] + "...",
            }
            for doc in docs
        ]
        yield json.dumps({"type": "citations", "citations": citations}) + "\n"
        context_str = format_docs(docs)

    system_prompt = (
        "You are an expert, helpful AI assistant answering questions about a document.\n\n"
        "<instructions>\n"
        "1. Use the document context below to answer the question.\n"
        "2. For general questions like 'what is this about', 'what is written in it' "
        "or 'summarize', read the whole context and give a clear summary.\n"
        "3. Questions may use different words than the document. Match by meaning, "
        "not by exact keywords.\n"
        "4. Only say you don't have the information if the answer truly is not in the "
        "document. Do not use outside knowledge.\n"
        "5. Add [Page X] right after specific facts.\n"
        "6. Reply in the same language as the user's question.\n"
        "</instructions>\n\n"
        f"<context>\n{context_str}\n</context>"
    )

    history = []
    for m in (chat_history or [])[-6:]:
        if isinstance(m, dict) and m.get("role") in ("user", "assistant") and m.get("content"):
            history.append({"role": m["role"], "content": m["content"]})

    messages = (
        [{"role": "system", "content": system_prompt}]
        + history
        + [{"role": "user", "content": query}]
    )

    for chunk in stream_openrouter_api(messages):
        yield json.dumps({"type": "chunk", "content": chunk}) + "\n"
