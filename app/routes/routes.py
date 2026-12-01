import logging
import time
from fastapi import APIRouter, HTTPException
from app.config.settings import CHAT_MODEL
from app.core.retrieval import retrieve
from app.core.synthesis import synthesize
from app.core.vector_store import vector_store
from app.dto.ask import AskRequest, AskResponse
from app.prompts.system_prompts import validate_citations


logger = logging.getLogger("nagar_legal_ai")
router = APIRouter()


@router.get("/health")
def health():
    return {
        "status": "ok",
        "model": CHAT_MODEL,
        "indexed_chunks": vector_store.count(),
    }


@router.post("/api/ask", response_model=AskResponse)
def ask(payload: AskRequest):
    question = payload.question.strip()

    if not question:
        raise HTTPException(
            status_code=400,
            detail="Question cannot be empty",
        )

    started = time.perf_counter()

    try:
        chunks = retrieve(question)
        result = synthesize(question, chunks)

        latency_ms = int((time.perf_counter() - started) * 1000)

        answer = result["answer"]
        finish_reason = result.get("finish_reason", "stop")

        citations = result.get("citations", [])
        citations_valid = validate_citations(answer, citations)

        if finish_reason == "length":
            answer += (
                "\n\n[Note: This answer may be incomplete "
                "because it reached the length limit.]"
            )

        elif finish_reason == "content_filter":
            raise HTTPException(
                status_code=422,
                detail="This question couldn't be answered",
            )

        logger.info(
            "question=%r chunks=%d sources=%s usage=%s latency_ms=%d",
            question[:80],
            len(chunks),
            result.get("sources", []),
            result.get("usage", {}),
            latency_ms,
        )

        return AskResponse(
            answer=answer,
            sources=result.get("sources", []),
            citations=citations,
            citations_valid=citations_valid,
            usage=result.get("usage", {}),
            latency_ms=latency_ms,
            finish_reason=finish_reason,
            session_id=payload.session_id,
        )

    except HTTPException:
        raise

    except Exception:
        logger.exception("Failed to process question")

        raise HTTPException(
            status_code=500,
            detail="An error occurred while processing your question",
        )
