# AI Knowledge Assistant

A RAG-based knowledge assistant for uploading internal documents and asking natural-language questions over them.

The project includes a FastAPI backend, a Gradio frontend, PostgreSQL metadata storage, and a local Chroma vector store for semantic search.

## Features

- Upload and index PDF, TXT, and DOCX documents
- Extract document text and split it into configurable chunks
- Store embeddings in a persistent Chroma vector database
- Ask questions against uploaded documents using a Groq-hosted chat model
- Return answers with source chunk previews and confidence labels
- Store query logs in PostgreSQL
- Use either the REST API or the included Gradio interface

## Tech Stack

- Python
- FastAPI
- Gradio
- PostgreSQL
- SQLAlchemy async ORM
- ChromaDB
- LangChain
- Hugging Face sentence-transformer embeddings
- Groq LLM API

## Project Structure

```text
.
├── app/
│   ├── api/                 # FastAPI route handlers
│   ├── core/                # App configuration
│   ├── db/                  # Database session and models
│   ├── schemas/             # Pydantic request/response schemas
│   ├── services/            # Text extraction, vector store, and RAG logic
│   └── main.py              # FastAPI application entrypoint
├── frontend/
│   ├── api_client.py        # Client helpers for the backend API
│   └── gradio_app.py        # Gradio UI
├── vector_store/            # Local persisted Chroma data
├── requirements.txt
└── .env.example
```

## Prerequisites

- Python 3.10 or newer
- PostgreSQL running locally or remotely
- A Groq API key

## Setup

1. Create and activate a virtual environment:

```bash
python -m venv .venv
source .venv/bin/activate
```

On Windows:

```bash
.venv\Scripts\activate
```

2. Install dependencies:

```bash
pip install -r requirements.txt
```

3. Create your environment file:

```bash
cp .env.example .env
```

4. Update `.env` with your Groq API key and PostgreSQL connection string.

Example:

```env
GROQ_API_KEY=your_groq_api_key_here
DATABASE_URL=postgresql://postgres:password@localhost:5432/rag_knowledge_assistant
```

5. Make sure the PostgreSQL database exists:

```bash
createdb rag_knowledge_assistant
```

The application creates the required tables automatically when the backend starts.

## Running the Backend

Start the FastAPI server:

```bash
uvicorn app.main:app --reload
```

The backend will be available at:

- API root: `http://127.0.0.1:8000`
- Swagger docs: `http://127.0.0.1:8000/docs`

## Running the Frontend

In a second terminal, activate the same virtual environment and run:

```bash
python frontend/gradio_app.py
```

The Gradio app will print a local URL in the terminal. The frontend expects the backend to be running at `http://127.0.0.1:8000`.

## API Endpoints

### Health Check

```http
GET /
```

Returns the backend status and docs path.

### Upload Document

```http
POST /documents/upload
```

Uploads and indexes a document.

Supported file types:

- `.pdf`
- `.txt`
- `.docx`

Maximum file size: `20 MB`

Example:

```bash
curl -X POST "http://127.0.0.1:8000/documents/upload" \
  -F "file=@example.pdf"
```

### Ask a Question

```http
POST /query
```

Example:

```bash
curl -X POST "http://127.0.0.1:8000/query" \
  -H "Content-Type: application/json" \
  -d '{"question": "What does the document say about onboarding?"}'
```

### View Query Logs

```http
GET /logs?limit=20&offset=0
```

Example:

```bash
curl "http://127.0.0.1:8000/logs"
```

## Configuration

Configuration is loaded from `.env` through `app/core/config.py`.

| Variable | Required | Default | Description |
| --- | --- | --- | --- |
| `GROQ_API_KEY` | Yes | None | API key used by the Groq chat model. |
| `DATABASE_URL` | Yes | None | PostgreSQL connection URL. |
| `VECTOR_STORE_PATH` | No | `./vector_store` | Directory where Chroma persists vectors. |
| `CHUNK_SIZE` | No | `400` | Text chunk size used during indexing. |
| `CHUNK_OVERLAP` | No | `50` | Overlap between adjacent chunks. |
| `TOP_K_RESULTS` | No | `4` | Number of chunks retrieved per question. |
| `RELEVANCE_THRESHOLD` | No | `0.75` | Reserved relevance threshold setting. |

## How It Works

1. A user uploads a document through the API or Gradio UI.
2. The backend extracts readable text from the document.
3. Text is split into chunks using LangChain's recursive text splitter.
4. Chunks are embedded with `sentence-transformers/all-MiniLM-L6-v2`.
5. Embeddings are stored in Chroma with document metadata.
6. User questions are embedded and matched against the vector store.
7. Retrieved chunks are passed to the Groq chat model as context.
8. The answer, confidence level, source previews, and query log are returned.

## Notes

- Answers are instructed to use only uploaded document context.
- If no relevant context is found, the assistant responds that matching information was not identified.
- The vector store is persisted locally in `VECTOR_STORE_PATH`.
- Query metadata and document metadata are stored in PostgreSQL.

## Troubleshooting

### Missing environment variables

If startup fails with a settings validation error, make sure `.env` exists and contains `GROQ_API_KEY` and `DATABASE_URL`.

### Database connection errors

Confirm PostgreSQL is running and that `DATABASE_URL` points to an existing database.

### Import errors for LangChain integrations

This code imports `langchain_groq` and `langchain_huggingface`. If your environment raises import errors, install the missing packages:

```bash
pip install langchain-groq langchain-huggingface sentence-transformers
```

You may also want to add them to `requirements.txt` so future installs are reproducible.
