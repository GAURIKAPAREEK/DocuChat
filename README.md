# Full-Stack RAG Application (FastAPI + React)

A production-ready Retrieval-Augmented Generation (RAG) system. This project allows users to upload PDF documents, process and embed their contents securely using ChromaDB, and interact with the knowledge base via a streaming, AI-powered chat interface. Conversations are stored in MongoDB Atlas, so chat history persists across page refreshes.

The application is built with a decoupled architecture: a blazing-fast **FastAPI backend** handling the AI orchestration, vector database and chat persistence, and a highly responsive **React (Vite) frontend** for the user interface.


## 🌟 Features

* **PDF Ingestion & Processing**: Upload PDFs to break them down into semantically meaningful chunks with intelligent overlap ensuring no context is lost.
* **Vector Search with ChromaDB**: Uses local, persistent ChromaDB to store high-dimensional embeddings for blazing fast and relevant context retrieval.
* **Streaming AI Responses**: Real-time token streaming so users aren't waiting for the entire LLM response to generate before reading.
* **Precise Citations**: Automatically tracks document metadata, including file names and page numbers, appending them to generated answers for accuracy and fact-checking.
* **Persistent Chat History**: Every question and answer (with its citations) is saved in MongoDB Atlas and restored when the page is reloaded.
* **Session-Based Conversations**: Each browser gets its own session id, and a "New chat" button starts a fresh conversation.
* **History APIs**: REST endpoints to fetch and delete the messages of a session.
* **Decoupled Architecture**: Clean separation of concerns between backend logic and UI, making it highly scalable and easy to maintain.
* **Render-Ready**: Includes a complete `render.yaml` Blueprint for 1-click infrastructure-as-code deployment to Render.

## 🛠️ Technology Stack

**Backend**
* [FastAPI](https://fastapi.tiangolo.com/) - High-performance Python web framework
* [LangChain](https://python.langchain.com/) - Orchestration framework for LLMs
* [ChromaDB](https://www.trychroma.com/) - Persistent local vector database
* [MongoDB Atlas](https://www.mongodb.com/atlas) with [PyMongo](https://pymongo.readthedocs.io/) - Chat history storage
* [OpenRouter](https://openrouter.ai/) - LLM routing and completions (using `gpt-4o-mini` and `text-embedding-3-small`)

**Frontend**
* [React 19](https://react.dev/) - Modern component-based UI
* [Vite](https://vitejs.dev/) - Ultra-fast frontend build tool and dev server

---

## 📂 Project Structure

```text
RAG-CHATBOT/
├── backend/                  # FastAPI Application
│   ├── app/                  # Application source code
│   │   ├── api/              # Routes: chat, upload, history
│   │   ├── core/             # Configuration & environment setup
│   │   ├── db/               # ChromaDB vector store and MongoDB chat history
│   │   ├── services/         # Core logic: ingestion and RAG streaming
│   │   └── main.py           # API server entrypoint
│   ├── .env                  # Backend credentials (git-ignored)
│   ├── Dockerfile            # Backend container image
│   └── requirements.txt      # Python dependencies
│
├── frontend/                 # React Application (Vite)
│   ├── src/                  # Components, Hooks, API integration
│   ├── package.json          # Node.js dependencies
│   └── vite.config.js        # Vite configuration
│
└── render.yaml               # Infrastructure-as-code deployment config
```

## 🔌 API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| POST | `/api/upload` | Upload and index a PDF |
| POST | `/api/chat` | Ask a question (streamed response; saved to MongoDB when `session_id` is sent) |
| GET | `/api/history/{session_id}` | Get all messages of a session |
| DELETE | `/api/history/{session_id}` | Delete all messages of a session |

---

## 🚀 Local Development Setup

### 1. Backend Setup

Open a terminal and navigate to the backend directory:
```bash
cd backend
```

Create and activate a virtual environment:
```bash
python -m venv venv
# On Windows:
.\venv\Scripts\activate
# On Mac/Linux:
source venv/bin/activate
```

Install dependencies:
```bash
pip install -r requirements.txt
```

Create a `.env` file inside the `backend/` folder and add your credentials:
```env
OPENAI_API_KEY="sk-or-v1-..."  # Your OpenRouter or OpenAI API Key
MONGODB_URI="mongodb+srv://<user>:<password>@<cluster>.mongodb.net/"  # MongoDB Atlas connection string
MONGODB_DB_NAME="docuchat"
CHUNK_SIZE=512
CHUNK_OVERLAP=64
```

Start the FastAPI Development Server:
```bash
uvicorn app.main:app --reload --port 8000
```
*The API will be available at [http://localhost:8000](http://localhost:8000)*
*Interactive API docs available at [http://localhost:8000/docs](http://localhost:8000/docs)*

### 2. Frontend Setup

Open a new terminal session and navigate to the frontend directory:
```bash
cd frontend
```

Install Node dependencies:
```bash
npm install
```

Start the Vite Development Server:
```bash
npm run dev
```
*The UI will be available at [http://localhost:5173](http://localhost:5173)*

---

## ☁️ Deployment (Render)

This project features a fully configured `render.yaml` Blueprint which allows you to deploy the frontend and backend simultaneously as Infrastructure-as-code.

1. Push your code to a GitHub/GitLab repository.
2. Log into the [Render Dashboard](https://dashboard.render.com/).
3. Click **New +** and select **Blueprint**.
4. Connect your repository. Render will automatically detect the `render.yaml` file.
5. Provide `OPENAI_API_KEY` and `MONGODB_URI` when prompted in the environment variables step.
6. Click **Apply**.
7. Once the backend is live, set `VITE_API_URL` on the frontend service to the backend's public URL and redeploy the frontend (Vite bakes env variables in at build time).

Render will deploy a **web service** for your FastAPI backend, and a **Static Site** for your React frontend. Make sure your MongoDB Atlas **Network Access** allows connections from Render (for example `0.0.0.0/0`).

> **Note:** On Render's free tier the local ChromaDB data is ephemeral, so re-upload your PDF after a restart. Chat history is stored in MongoDB Atlas and is not affected.

## 📝 License

This project is open-source and available under the [MIT License](LICENSE).
