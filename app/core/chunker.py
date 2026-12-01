import re
import tiktoken

from app.config.settings import (
    CHUNK_SIZE_TOKENS,
    CHUNK_OVERLAP_TOKENS,
)


_ENCODING = tiktoken.get_encoding("cl100k_base")

_ARTICLE_NUM_PATTERN = (
    r"(?:[0-9\u0660-\u0669\u06F0-\u06F9]+|"
    r"الأولى|الثانية|الثالثة|الرابعة|الخامسة|السادسة|السابعة|الثامنة|التاسعة|العاشرة|"
    r"الحادية\s+عشرة|الثانية\s+عشرة|الثالثة\s+عشرة|الرابعة\s+عشرة|الخامسة\s+عشرة)"
)

_ARTICLE_HEADER_RE = re.compile(
    r"^[ \t]*[\(\)\[\]\{\}]?[ \t]*((?:ال)?مادة[ \t]*[\(\)\[\]\{\}]?[ \t]*"
    + _ARTICLE_NUM_PATTERN
    + r")[ \t]*[\(\)\[\]\{\}]?"
)

_PAGE_MARKER_RE = re.compile(r"^---\s*صفحة\s*(\d+)\s*---$")

_DIGIT_TRANS = str.maketrans("٠١٢٣٤٥٦٧٨٩۰۱۲۳۴۵۶۷۸۹", "01234567890123456789")


def count_tokens(text: str) -> int:
    return len(_ENCODING.encode_ordinary(text))


def extract_article_label(article_text: str) -> str | None:
    match = _ARTICLE_HEADER_RE.match(article_text)
    if not match:
        return None
    clean_label = re.sub(r"[\(\)\[\]\{\}]", " ", match.group(1)).translate(_DIGIT_TRANS)
    return " ".join(clean_label.split())


def split_into_articles(text: str) -> list[str]:
    pattern = (
        r"(?=(?:^|\n)[ \t]*[\(\)\[\]\{\}]?[ \t]*(?:ال)?مادة[ \t]*"
        r"[\(\)\[\]\{\}]?[ \t]*" + _ARTICLE_NUM_PATTERN + r"[ \t]*[\(\)\[\]\{\}]?)"
    )
    articles = re.split(pattern, text)
    return [article.strip() for article in articles if article.strip()]


def split_into_sentences(text: str) -> list[str]:
    sentences = re.split(r"(?<=[.!?؟؛])\s+|\n+", text)
    return [sentence.strip() for sentence in sentences if sentence.strip()]


def chunk_text(
    text: str,
    chunk_size: int = CHUNK_SIZE_TOKENS,
    overlap: int = CHUNK_OVERLAP_TOKENS,
) -> list[dict]:
    if chunk_size <= 0:
        raise ValueError("chunk_size must be positive")

    if overlap < 0 or overlap >= chunk_size:
        raise ValueError("overlap must be between 0 and chunk_size")

    if not isinstance(text, str):
        raise TypeError("text must be a string")

    text = text.replace("\r\n", "\n").strip()
    if not text:
        return []

    effective_chunk_size = max(chunk_size, 1200)
    raw_chunks = []
    current_page: int | None = None

    articles = split_into_articles(text)

    for article in articles:
        article_label = extract_article_label(article)
        sentences = split_into_sentences(article)

        current_chunk: list[str] = []
        current_tokens = 0
        chunk_page = current_page
        article_chunk_idx = 0

        def _flush_chunk(parts: list[str], page: int | None) -> None:
            nonlocal article_chunk_idx
            body = " ".join(parts).strip()
            if not body:
                return
            if article_label and article_chunk_idx > 0 and not body.startswith(article_label):
                body = f"({article_label}) {body}"
            raw_chunks.append({
                "text": body,
                "article": article_label,
                "page": page,
            })
            article_chunk_idx += 1

        for sentence in sentences:
            page_match = _PAGE_MARKER_RE.match(sentence)
            if page_match:
                current_page = int(page_match.group(1))
                if not current_chunk:
                    chunk_page = current_page
                continue

            if not current_chunk:
                chunk_page = current_page

            sentence_tokens = count_tokens(sentence)

            if sentence_tokens > effective_chunk_size:
                if current_chunk:
                    _flush_chunk(current_chunk, chunk_page)
                    current_chunk = []
                    current_tokens = 0

                words = sentence.split()
                temporary: list[str] = []

                for word in words:
                    candidate = " ".join(temporary + [word])
                    if count_tokens(candidate) > effective_chunk_size:
                        if temporary:
                            _flush_chunk(temporary, current_page)
                        temporary = [word]
                    else:
                        temporary.append(word)

                if temporary:
                    _flush_chunk(temporary, current_page)

                chunk_page = current_page
                continue

            if current_tokens + sentence_tokens > effective_chunk_size:
                _flush_chunk(current_chunk, chunk_page)

                overlap_sentences: list[str] = []
                overlap_tokens = 0

                for previous in reversed(current_chunk):
                    tokens = count_tokens(previous)
                    if overlap_tokens + tokens > overlap:
                        break
                    overlap_sentences.insert(0, previous)
                    overlap_tokens += tokens

                current_chunk = overlap_sentences
                current_tokens = overlap_tokens
                chunk_page = current_page

            current_chunk.append(sentence)
            current_tokens += sentence_tokens

        if current_chunk:
            _flush_chunk(current_chunk, chunk_page)

    return [
        {
            "text": item["text"],
            "article": item["article"],
            "page": item["page"],
            "chunk_index": index,
            "token_count": count_tokens(item["text"]),
        }
        for index, item in enumerate(raw_chunks)
    ]