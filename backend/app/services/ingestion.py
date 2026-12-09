import os
import uuid

from langchain_text_splitters import RecursiveCharacterTextSplitter

from app.db.vector_store import get_vector_store
from app.core.config import settings
from app.core.logger import logger
from app.services.pdf_text import load_pdf_pages


async def process_and_store_pdf(content: bytes, filename: str, document_id: str):
    """
    1. Bytes ko temp file mein likho (unique naam).
    2. Har page ka text nikalo (khali/garbled page par OCR).
    3. Chunks banao aur ChromaDB mein document_id ke saath store karo.
    """
    temp_path = f"app/temp_{uuid.uuid4().hex}.pdf"

    try:
        with open(temp_path, "wb") as f:
            f.write(content)

        docs = load_pdf_pages(temp_path, filename, document_id)

        if not docs:
            logger.error(f"No text found in {filename}, even after OCR")
            return

        splits = RecursiveCharacterTextSplitter(
            chunk_size=settings.CHUNK_SIZE,
            chunk_overlap=settings.CHUNK_OVERLAP,
            separators=["\n\n", "\n", ".", " ", ""],
            add_start_index=True,
        ).split_documents(docs)

        get_vector_store().add_documents(documents=splits)
        logger.info(f"Ingested {filename}: {len(splits)} chunks (id={document_id})")

    except Exception as e:
        logger.error(f"Ingestion failed for {filename}: {e}", exc_info=True)
    finally:
        if os.path.exists(temp_path):
            os.remove(temp_path)
