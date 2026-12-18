"""
app/api/routes_multimodal.py - Image + PDF page (chart/table) vision endpoints.
Endpoints: POST /api/chat-image, POST /api/chat-pdf-page
"""
import base64
import fitz  # PyMuPDF
from fastapi import APIRouter, File, Form, HTTPException, UploadFile
from langchain_core.messages import HumanMessage, SystemMessage

from app.core.llm_factory import get_llm

router = APIRouter()

ALLOWED_IMAGE_TYPES = {"image/png", "image/jpeg", "image/webp"}
MAX_IMAGE_BYTES = 5 * 1024 * 1024  # 5 MB

SYSTEM_PROMPT = (
    "You are a helpful assistant that answers questions about images and document pages. "
    "Describe only what is visible. If the answer is not in the image, say so. "
    "Do not guess numbers from charts if they are unclear."
)


def _image_block(image_bytes: bytes, mime: str) -> dict:
    """Standard LangChain image format compatible across providers."""
    b64 = base64.b64encode(image_bytes).decode("utf-8")
    return {"type": "image_url", "image_url": {"url": f"data:{mime};base64,{b64}"}}


def ask_about_images(images: list[tuple[bytes, str]], question: str, provider: str) -> str:
    llm = get_llm(provider.strip().lower(), streaming=False)
    content = [{"type": "text", "text": question}]
    content += [_image_block(b, m) for b, m in images]
    messages = [SystemMessage(content=SYSTEM_PROMPT), HumanMessage(content=content)]
    return llm.invoke(messages).content


# ---------- 1. Upload an image + ask a question ----------
@router.post("/chat-image")
async def chat_image(
    image: UploadFile = File(...),
    question: str = Form("Describe this image."),
    provider: str = Form("openai"),
):
    if image.content_type not in ALLOWED_IMAGE_TYPES:
        raise HTTPException(400, "Only PNG, JPEG or WEBP images are allowed.")
    data = await image.read()
    if len(data) > MAX_IMAGE_BYTES:
        raise HTTPException(400, "Image too large (max 5 MB).")

    try:
        answer = ask_about_images([(data, image.content_type)], question, provider)
        return {"answer": answer}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"LLM Error: {str(e)}")


# ---------- 2. Read a PDF page (chart / table / scanned) with a vision model ----------
@router.post("/chat-pdf-page")
async def chat_pdf_page(
    pdf: UploadFile = File(...),
    page: int = Form(1),  # 1-based page number
    question: str = Form("Summarize this page, including any charts or tables."),
    provider: str = Form("openai"),
):
    pdf_bytes = await pdf.read()
    try:
        doc = fitz.open(stream=pdf_bytes, filetype="pdf")
    except Exception:
        raise HTTPException(400, "Invalid PDF file.")

    if not 1 <= page <= len(doc):
        raise HTTPException(400, f"Page must be between 1 and {len(doc)}.")

    pix = doc[page - 1].get_pixmap(dpi=150)  # page -> image
    png_bytes = pix.tobytes("png")

    try:
        answer = ask_about_images([(png_bytes, "image/png")], question, provider)
        return {"page": page, "answer": answer}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"LLM Error: {str(e)}")
