import logging
from langchain_groq import ChatGroq
from langchain_core.prompts import ChatPromptTemplate

from app.core.config import get_settings
from app.services.vector_store import retrieve
from app.schemas.schemas import QueryResponse, SourceChunk

logger = logging.getLogger(__name__)
settings = get_settings()

SYSTEM = """You are a strict enterprise knowledge assistant.

Use ONLY the provided context to answer the user's question.
If the context contains relevant information, answer clearly and directly from it.
Do not use outside knowledge.
Do not fabricate or guess.

If the context does not contain enough information to answer, respond with exactly:
"No matching information identified. Please upload relevant documents."

CONTEXT:
{context}

SOURCE DOCUMENTS:
{sources}
"""

HUMAN = """Question: {question}

Instructions:
- Answer only from the context.
- Be concise but clear.
- End with exactly one of these tags:
[High Confidence]
[Medium Confidence]
[Low Confidence]
"""


def _distance_to_relevance(distance: float) -> float:
    """
    Convert Chroma distance to a friendlier 0-1 relevance-ish score.
    Lower distance is better. This is only for display, not ranking.
    """
    try:
        relevance = 1.0 / (1.0 + float(distance))
        return round(relevance, 4)
    except Exception:
        return 0.0


def run_rag_query(question: str) -> QueryResponse:
    chunks = retrieve(question)

    if not chunks:
        return QueryResponse(
            answer="No matching information identified. Please upload relevant documents.",
            sources=[],
            confidence="low",
            tokens_used=None,
            had_relevant_results=False,
        )

    context_parts = []
    source_chunks = []
    seen_docs = set()

    for idx, (doc, score) in enumerate(chunks):
        meta = doc.metadata
        name = meta.get("document_name", "Unknown")
        cidx = meta.get("chunk_index", idx)

        context_parts.append(f"[{name} | Chunk {cidx}]\n{doc.page_content}")

        source_chunks.append(
            SourceChunk(
                document_name=name,
                chunk_preview=doc.page_content[:300] + ("..." if len(doc.page_content) > 300 else ""),
                relevance_score=_distance_to_relevance(score),
                chunk_index=cidx,
            )
        )

        seen_docs.add(name)

    context_str = "\n\n---\n\n".join(context_parts)
    sources_str = ", ".join(sorted(seen_docs))

    llm = ChatGroq(
        model="openai/gpt-oss-120b",
        api_key=settings.GROQ_API_KEY,
        temperature=0.1,
    )

    prompt = ChatPromptTemplate.from_messages([
        ("system", SYSTEM),
        ("human", HUMAN),
    ])
    chain = prompt | llm

    try:
        response = chain.invoke({
            "context": context_str,
            "sources": sources_str,
            "question": question,
        })
        answer = (response.content or "").strip()
    except Exception as e:
        logger.exception("LLM call failed")
        raise RuntimeError(f"LLM call failed: {e}")

    confidence = "medium"
    for tag, level in [
        ("[High Confidence]", "high"),
        ("[Medium Confidence]", "medium"),
        ("[Low Confidence]", "low"),
    ]:
        if tag.lower() in answer.lower():
            confidence = level
            answer = answer.replace(tag, "").replace(tag.lower(), "").strip()
            break

    if not answer:
        answer = "No matching information identified. Please upload relevant documents."
        confidence = "low"

    had_relevant_results = answer != "No matching information identified. Please upload relevant documents."

    tokens_used = len((context_str + question + answer).split()) * 4 // 3

    return QueryResponse(
        answer=answer,
        sources=source_chunks,
        confidence=confidence,
        tokens_used=tokens_used,
        had_relevant_results=had_relevant_results,
    )