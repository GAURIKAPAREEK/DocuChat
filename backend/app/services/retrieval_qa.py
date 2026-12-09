import os
import uuid

from langchain_community.document_loaders import PyPDFLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter

from app.db.vector_store import get_vector_store
from app.core.config import settings
from app.core.logger import logger


async def process_and_store_pdf(content: bytes, filename: str, document_id: str):
    """
    1. Bytes ko temp file mein likho (unique naam, taaki do uploads na takraayein).
    2. PDF load karo, chunks banao.
    3. ChromaDB mein document_id metadata ke saath store karo.
    """
    temp_path = f"app/temp_{uuid.uuid4().hex}.pdf"

    try:
        with open(temp_path, "wb") as f:
            f.write(content)

        docs = PyPDFLoader(temp_path).load()

        # Scanned PDF check: text hi nahi mila to saaf log likho
        if not any(d.page_content.strip() for d in docs):
            logger.error(f"No extractable text in {filename} (scanned PDF? needs OCR)")
            return

        for doc in docs:
            doc.metadata["document_id"] = document_id
            doc.metadata["source"] = filename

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
