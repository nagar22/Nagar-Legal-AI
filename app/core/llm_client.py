import re
from openai import OpenAI
from app.config.settings import (
    CHAT_MODEL,
    EMBEDDING_MODEL,
    OPENAI_API_KEY,
    OPENAI_BASE_URL,
    REQUEST_TIMEOUT_SECONDS,
)

client = OpenAI(
    api_key=OPENAI_API_KEY,
    base_url=OPENAI_BASE_URL,
    timeout=REQUEST_TIMEOUT_SECONDS,
    default_headers={"ngrok-skip-browser-warning": "true"},
)

_DECOMPOSE_PROMPT = (
    "You are a legal search query decomposer. "
    "Break the user's compound legal question into 2 to 4 short, standalone legal search queries. "
    "Convert specific numbers in the user's facts into legal concepts instead of raw numbers "
    "(for example, use 'تجاوز سن الخمسين' instead of '52', and 'مدة الخدمة' instead of '3 سنوات') "
    "so search does not mistakenly match unrelated article numbers. "
    "Use the exact same language as the user's question. "
    "Output ONLY one query per line with no numbering, bullets, or extra text."
)


def chat_completion(
    messages: list[dict],
    temperature: float = 0,
    max_tokens: int = 1024,
) -> dict:
    completion = client.chat.completions.create(
        model=CHAT_MODEL,
        messages=messages,
        temperature=temperature,
        max_tokens=max_tokens,
        extra_body={
            "options": {
                "num_ctx": 8192,
            }
        },
    )

    choice = completion.choices[0]
    return {
        "answer": choice.message.content or "",
        "finish_reason": choice.finish_reason,
        "usage": {
            "prompt_tokens": completion.usage.prompt_tokens if completion.usage else 0,
            "completion_tokens": completion.usage.completion_tokens if completion.usage else 0,
            "total_tokens": completion.usage.total_tokens if completion.usage else 0,
        },
    }


def generate_subqueries(question: str, max_queries: int = 4) -> list[str]:
    try:
        res = chat_completion(
            messages=[
                {"role": "system", "content": _DECOMPOSE_PROMPT},
                {"role": "user", "content": question},
            ],
            temperature=0,
            max_tokens=180,
        )
        raw = res.get("answer") or ""
        queries: list[str] = []
        for line in raw.splitlines():
            cleaned = re.sub(r"^[\-\*\•\d\.\)\s]+", "", line).strip()
            if cleaned and cleaned not in queries:
                queries.append(cleaned)
            if len(queries) >= max_queries:
                break
        return queries if queries else [question]
    except Exception:
        return [question]


def embed_text(text: str) -> list[float]:
    response = client.embeddings.create(model=EMBEDDING_MODEL, input=text)
    return response.data[0].embedding


def embed_batch(texts: list[str], batch_size: int = 32) -> list[list[float]]:
    all_embeddings: list[list[float]] = []
    for i in range(0, len(texts), batch_size):
        batch = texts[i : i + batch_size]
        response = client.embeddings.create(model=EMBEDDING_MODEL, input=batch)
        all_embeddings.extend(item.embedding for item in response.data)
    return all_embeddings