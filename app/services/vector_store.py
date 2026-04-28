import uuid
import logging
from typing import List, Tuple, Optional

from langchain_chroma import Chroma
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_core.documents import Document as LCDocument
from langchain_huggingface import HuggingFaceEmbeddings

from app.core.config import get_settings

logger = logging.getLogger(__name__)
settings = get_settings()

_chroma: Optional[Chroma] = None


def _get_chroma() -> Chroma:
    global _chroma
    if _chroma is None:
        embeddings = HuggingFaceEmbeddings(
            model_name="sentence-transformers/all-MiniLM-L6-v2"
        )

        _chroma = Chroma(
            collection_name="knowledge_base",
            embedding_function=embeddings,
            persist_directory=settings.VECTOR_STORE_PATH,
        )
    return _chroma


def embed_and_store(raw_text: str, document_id: str, document_name: str) -> List[dict]:
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=settings.CHUNK_SIZE,
        chunk_overlap=settings.CHUNK_OVERLAP,
        separators=["\n\n", "\n", ". ", " ", ""],
    )

    chunks = splitter.split_text(raw_text)
    if not chunks:
        raise ValueError("No chunks produced from document text.")

    docs = []
    records = []

    for idx, text in enumerate(chunks):
        vid = str(uuid.uuid4())

        docs.append(
            LCDocument(
                page_content=text,
                metadata={
                    "document_id": document_id,
                    "document_name": document_name,
                    "chunk_index": idx,
                    "vector_id": vid,
                },
            )
        )

        records.append(
            {
                "vector_id": vid,
                "chunk_index": idx,
                "text_preview": text[:200],
                "token_count": len(text.split()),
            }
        )

    _get_chroma().add_documents(
        documents=docs,
        ids=[r["vector_id"] for r in records],
    )

    logger.info(f"Stored {len(records)} chunks for '{document_name}'")
    if records:
        logger.info(f"First chunk preview: {records[0]['text_preview']}")

    return records


def delete_document(document_id: str):
    try:
        store = _get_chroma()
        results = store.get(where={"document_id": document_id})

        if results and results.get("ids"):
            store.delete(ids=results["ids"])
            logger.info(f"Deleted {len(results['ids'])} vectors for document_id={document_id}")

    except Exception as e:
        logger.warning(f"Could not delete from vector store: {e}")


def retrieve(question: str) -> List[Tuple[LCDocument, float]]:
    try:
        results = _get_chroma().similarity_search_with_score(
            query=question,
            k=settings.TOP_K_RESULTS,
        )
    except Exception as e:
        logger.exception(f"Vector search failed: {e}")
        return []

    logger.info(f"Raw retrieved results count: {len(results)}")

    output = []
    for i, (doc, score) in enumerate(results, 1):
        logger.info(
            f"[{i}] raw_score={score} | "
            f"doc={doc.metadata.get('document_name')} | "
            f"chunk={doc.metadata.get('chunk_index')} | "
            f"preview={doc.page_content[:150].replace(chr(10), ' ')}"
        )
        output.append((doc, score))

    return output