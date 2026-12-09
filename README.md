# DocuChat: Full-Stack RAG Document Q&A (FastAPI + React)

DocuChat lets you upload a PDF and ask questions about it in natural language. It answers by meaning, not by keyword matching, streams the response in real time and shows page-level citations. Scanned and image-only PDF pages are handled with an OCR fallback. Conversations are stored in MongoDB Atlas, so chat history survives page refreshes.

**Live demo:** _add your frontend link_ · **Backend API docs:** _add your backend link_/docs

> Hosted on Render's free tier: the server sleeps when idle (first request can take 30-60 s) and uploaded documents are cleared after a restart, so re-upload your PDF if you see "Document not found".

<!-- Add 2-3 screenshots here, e.g. ![DocuChat](docs/screenshot1.png) -->

## 🌟 Features

* **Smart context strategy**: small and medium documents (up to ~120,000 characters) are sent to the LLM in full, so general questions like "what is this about?" or "summarize" work. Larger documents use MMR-based semantic retrieval over ChromaDB.
* **Meaning-based search**: questions are matched with embeddings, so different wording than the document still finds the right content.
* **OCR fallback**: pages with no text layer (images) or a corrupted font encoding are rendered and read with Tesseract OCR (PyMuPDF + pytesseract).
* **Streaming responses**: tokens are streamed to the UI as they are generated.
* **Citations**: file name and page numbers are tracked in chunk metadata (shown for retrieval-based answers).
* **Follow-up questions**: the last few messages are sent with each query, so "what is written in it?" has context.
* **Replies in the user's language**: the prompt instructs the model to answer in the language of the question.
* **Persistent chat history**: questions and answers are saved in MongoDB Atlas and restored on reload; each browser gets a session id and "New chat" starts a fresh one.
* **History APIs**: REST endpoints to fetch and delete the messages of a session.
* **Decoupled architecture**: FastAPI backend and React (Vite) frontend, deployable with a `render.yaml` Blueprint and a Docker image.

## 🛠️ Technology Stack

**Backend**
* [FastAPI](https://fastapi.tiangolo.com/): Python web framework
* [LangChain](https://python.langchain.com/): chunking, vector store and retrieval
* [ChromaDB](https://www.trychroma.com/): local persistent vector database
* [PyMuPDF](https://pymupdf.readthedocs.io/) + [Tesseract OCR](https://github.com/tesseract-ocr/tesseract): text extraction with OCR fallback
* [MongoDB Atlas](https://www.mongodb.com/atlas) with PyMongo: chat history
* [OpenRouter](https://openrouter.ai/): LLM and embeddings (`gpt-4o-mini`, `text-embedding-3-small`)
* Docker: backend container

**Frontend**
* [React 19](https://react.dev/) and [Vite](https://vitejs.dev/)

## 🧠 How It Works

1. **Upload**: the PDF is read page by page. Pages with too little text, or with garbled text, are OCR'd.
2. **Index**: pages are split into 512-character chunks (64 overlap), embedded and stored in ChromaDB with `document_id`, page and source metadata.
3. **Ask**: for a small document, all its chunks are rejoined in page order and sent to the LLM with the question. For a large document, the 8 most relevant and diverse chunks are retrieved with MMR.
4. **Answer**: the response is streamed to the UI and saved to MongoDB.

## 📂 Project Structure

```text
RAG-CHATBOT/
├── backend/
│   ├── app/
│   │   ├── api/              # Routes: chat, upload, history
│   │   ├── core/             # Configuration and logging
│   │   ├── db/               # ChromaDB vector store, MongoDB chat history
│   │   ├── services/
│   │   │   ├── pdf_text.py   # Text extraction with OCR fallback
│   │   │   ├── ingestion.py  # Chunking and indexing
│   │   │   └── retrieval_qa.py  # Context selection, prompt, streaming
│   │   └── main.py
│   ├── Dockerfile            # Installs Tesseract OCR
│   └── requirements.txt
├── frontend/                 # React (Vite)
└── render.yaml
```

## 🔌 API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| POST | `/api/upload` | Upload and index a PDF (returns `document_id`) |
| POST | `/api/chat` | Ask a question (streamed; send `document_id` and `session_id`) |
| GET | `/api/history/{session_id}` | Get all messages of a session |
| DELETE | `/api/history/{session_id}` | Delete all messages of a session |

---

## 🚀 Local Development Setup

### 0. Install Tesseract OCR (needed for the OCR fallback)

* **Windows:** install from the [UB Mannheim builds](https://github.com/UB-Mannheim/tesseract/wiki) and add it to PATH
* **macOS:** `brew install tesseract`
* **Ubuntu/Debian:** `sudo apt-get install tesseract-ocr`

### 1. Backend

```bash
cd backend
python -m venv venv
# Windows: .\venv\Scripts\activate    |  Mac/Linux: source venv/bin/activate
pip install -r requirements.txt
```

Create `backend/.env`:
```env
OPENAI_API_KEY="sk-or-v1-..."   # OpenRouter key
MONGODB_URI="mongodb+srv://<user>:<password>@<cluster>.mongodb.net/"
MONGODB_DB_NAME="docuchat"
CHUNK_SIZE=512
CHUNK_OVERLAP=64
```

Run:
```bash
uvicorn app.main:app --reload --port 8000
```
API: http://localhost:8000 · Docs: http://localhost:8000/docs

### 2. Frontend

```bash
cd frontend
npm install
npm run dev
```
UI: http://localhost:5173

> **API URL:** the frontend reads the backend address from `getApiBase()` in `src/components/ChatWindow.jsx` and `UploadModal.jsx`. Point it to `http://localhost:8000` for local development.

---

## ☁️ Deployment (Render)

1. Push the repo to GitHub and create a Render **Blueprint** from it (`render.yaml`).
2. Provide `OPENAI_API_KEY` and `MONGODB_URI`.
3. The backend is built from `backend/Dockerfile` (which installs Tesseract); the frontend is a Static Site.
4. Allow Render in MongoDB Atlas **Network Access** (for example `0.0.0.0/0`).

## ⚠️ Known Limitations

* On Render's free tier, ChromaDB data is ephemeral: uploaded PDFs are lost on restart. Chat history in MongoDB is not affected. A persistent disk or a hosted vector database would fix this.
* OCR is English-only and adds a few seconds per image page; very large scanned PDFs may exceed the free tier's memory.
* Very large documents use top-k retrieval, so broad "summarize everything" questions may be less complete.
* Answers are limited to what is in the document; the model is instructed not to use outside knowledge.

## 📝 License

MIT License.
