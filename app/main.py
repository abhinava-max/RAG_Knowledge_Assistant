import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.db.session import create_tables
from app.api import documents, query, logs

logging.basicConfig(level=logging.INFO, format="%(asctime)s | %(levelname)s | %(message)s")


@asynccontextmanager
async def lifespan(app: FastAPI):
    await create_tables()
    yield


app = FastAPI(
    title="AI Knowledge Assistant",
    description="Upload internal documents and query them with natural language using RAG.",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])

app.include_router(documents.router)
app.include_router(query.router)
app.include_router(logs.router)


@app.get("/", tags=["Health"])
async def root():
    return {"status": "running", "docs": "/docs"}
