import re
from app.config.settings import COMPANY_KB_SCOPE, TOP_K
from app.core.llm_client import embed_text, generate_subqueries
from app.core.vector_store import vector_store

_COMPOUND_MARKERS = re.compile(
    r"(\?|؟|\bوهل\b|\bوما\b|\bوكيف\b|\bومتى\b|\bوكم\b|\band\b|\balso\b)",
    re.IGNORECASE,
)


def _is_compound_question(question: str) -> bool:
    markers = _COMPOUND_MARKERS.findall(question)
    return len(markers) >= 2 or (len(question) > 85 and len(markers) >= 1)


def _merge_round_robin(result_lists: list[list[dict]], limit: int) -> list[dict]:
    merged: list[dict] = []
    seen: set[str] = set()
    max_len = max((len(lst) for lst in result_lists), default=0)

    for idx in range(max_len):
        for lst in result_lists:
            if idx >= len(lst):
                continue
            chunk = lst[idx]
            meta = chunk.get("metadata") or {}
            key = str(
                chunk.get("id")
                or f"{chunk.get('source')}:{meta.get('article')}:{(chunk.get('text') or '')[:80]}"
            )
            if key not in seen:
                seen.add(key)
                merged.append(chunk)
                if len(merged) >= limit:
                    return merged
    return merged


def retrieve(
    question: str,
    top_k: int = TOP_K,
    scope: str | None = COMPANY_KB_SCOPE,
) -> list[dict]:
    if not question or not question.strip():
        return []

    if top_k <= 0:
        raise ValueError("top_k must be greater than zero.")

    clean_q = question.strip()

    if not _is_compound_question(clean_q):
        query_embedding = embed_text(clean_q)
        if not query_embedding:
            return []
        return vector_store.query(
            embedding=query_embedding,
            top_k=top_k,
            scope=scope,
            query_text=clean_q,
        )

    subqueries = generate_subqueries(clean_q)
    queries = list(dict.fromkeys(subqueries))

    per_query_k = max(4, (top_k // len(queries)) + 2)
    result_lists: list[list[dict]] = []

    for q in queries:
        emb = embed_text(q)
        if not emb:
            continue
        hits = vector_store.query(
            embedding=emb,
            top_k=per_query_k,
            scope=scope,
            query_text=q,
        )
        if hits:
            result_lists.append(hits)

    return _merge_round_robin(result_lists, limit=top_k)