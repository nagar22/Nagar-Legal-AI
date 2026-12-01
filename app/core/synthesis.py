from app.core.llm_client import chat_completion
from app.prompts.system_prompts import (
    NAGAR_SYSTEM_PROMPT,
    build_citations,
    build_context_block,
    build_user_message,
    detect_language,
    no_context_message,
    validate_citations,
)


def synthesize(question: str, chunks: list[dict]) -> dict:
    language = detect_language(question)
    citations = build_citations(chunks)

    if not citations:
        return {
            "answer": no_context_message(language),
            "finish_reason": "no_context",
            "usage": {
                "prompt_tokens": 0,
                "completion_tokens": 0,
                "total_tokens": 0,
            },
            "sources": [],
            "citations": [],
            "citations_valid": True,
        }

    context_block = build_context_block(chunks)
    user_message = build_user_message(question, context_block, language=language)

    results = chat_completion(
        messages=[
            {"role": "system", "content": NAGAR_SYSTEM_PROMPT},
            {"role": "user", "content": user_message},
        ],
        max_tokens=1000,
    )

    sources = sorted({
        citation["source"]
        for citation in citations
        if citation.get("source")
    })

    results["sources"] = sources
    results["citations"] = citations
    results["citations_valid"] = validate_citations(results.get("answer", ""), citations)

    return results