"""
app/api/routes_multimodal.py - image + PDF page (chart/table) samajhne ka feature.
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
    """LangChain ka standard image format - sab providers ke liye same."""
    b64 = base64.b64encode(image_bytes).decode("utf-8")
    return {"type": "image_url", "image_url": {"url": f"data:{mime};base64,{b64}"}}


def ask_about_images(images: list[tuple[bytes, str]], question: str, provider: str) -> str:
    llm = get_llm(provider, streaming=False)
    content = [{"type": "text", "text": question}]
    content += [_image_block(b, m) for b, m in images]
    messages = [SystemMessage(content=SYSTEM_PROMPT), HumanMessage(content=content)]
    return llm.invoke(messages).content


# ---------- 1. User ek image upload kare + sawal pooche ----------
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

    answer = ask_about_images([(data, image.content_type)], question, provider)
    return {"answer": answer}


# ---------- 2. PDF ke kisi page (chart / table / scanned) ko vision model se padhna ----------
# OCR fallback se behtar: charts, tables aur layout bhi samajh aata hai.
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

    answer = ask_about_images([(png_bytes, "image/png")], question, provider)
    return {"page": page, "answer": answer}
