import math
import re
import unicodedata
import chromadb

from app.config.settings import CHROMA_DB, COLLECTION_NAME

_ARABIC_STOPWORDS = {
    "في", "من", "على", "الى", "عن", "مع", "ما", "هي", "هو", "هم",
    "التي", "الذي", "الذين", "هذا", "هذه", "ذلك", "تلك", "ان", "او",
    "كم", "متى", "كيف", "لماذا", "هل", "رقم", "لسنه", "الجديد", "وفقا",
    "غير", "عاديه", "عادي",
}


def _stem_arabic(token: str) -> str:
    for prefix in ("وال", "بال", "كال", "فال", "لل", "ال"):
        if token.startswith(prefix) and len(token) - len(prefix) >= 3:
            token = token[len(prefix):]
            break
    if token[0] in ("و", "ل", "ب") and len(token) >= 5:
        token = token[1:]

    for suffix in ("تها", "تهم", "ته", "ها", "هم", "ات", "ين", "ون", "ه"):
        if token.endswith(suffix) and len(token) - len(suffix) >= 3:
            token = token[:-len(suffix)]
            break
    return token


def _tokenize_arabic(text: str) -> list[str]:
    text = unicodedata.normalize("NFKC", text)
    text = text.replace("\u0640", "")
    text = text.translate(str.maketrans("٠١٢٣٤٥٦٧٨٩", "0123456789"))
    text = re.sub(r"[\u064B-\u065F\u0670]", "", text)
    text = re.sub(r"[أإآٱ]", "ا", text)
    text = text.replace("ى", "ي").replace("ة", "ه")
    raw_tokens = re.findall(r"[\w\u0600-\u06FF]+", text.lower())
    tokens = []
    for t in raw_tokens:
        if len(t) <= 1 or t.isdigit() or t in _ARABIC_STOPWORDS:
            continue
        stemmed = _stem_arabic(t)
        if len(stemmed) > 1 and not stemmed.isdigit() and stemmed not in _ARABIC_STOPWORDS:
            tokens.append(stemmed)
    return tokens


class VectorStore:
    def __init__(self):
        self._client = chromadb.PersistentClient(path=CHROMA_DB)

        self._collection = self._client.get_or_create_collection(
            name=COLLECTION_NAME,
            metadata={"hnsw:space": "cosine"},
        )

    def add(
        self,
        ids: list[str],
        embeddings: list[list[float]],
        documents: list[str],
        metadatas: list[dict],
    ) -> None:
        self._collection.upsert(
            ids=ids,
            embeddings=embeddings,
            documents=documents,
            metadatas=metadatas,
        )

    def _bm25_scores(
        self,
        query_text: str,
        docs: list[str],
        k1: float = 1.5,
        b: float = 0.75,
    ) -> list[float]:
        query_tokens = _tokenize_arabic(query_text)
        if not query_tokens or not docs:
            return [0.0] * len(docs)

        tokenized_docs = [_tokenize_arabic(doc) for doc in docs]
        num_docs = len(tokenized_docs)
        avgdl = sum(len(d) for d in tokenized_docs) / max(num_docs, 1)

        doc_freqs: dict[str, int] = {}
        for doc_tokens in tokenized_docs:
            for token in set(doc_tokens):
                doc_freqs[token] = doc_freqs.get(token, 0) + 1

        scores = []
        for doc_tokens in tokenized_docs:
            doc_len = len(doc_tokens)
            term_counts: dict[str, int] = {}
            for t in doc_tokens:
                term_counts[t] = term_counts.get(t, 0) + 1

            score = 0.0
            for q_token in query_tokens:
                tf = term_counts.get(q_token, 0)
                if tf == 0:
                    continue
                df = doc_freqs.get(q_token, 0)
                idf = math.log(1 + (num_docs - df + 0.5) / (df + 0.5))
                denom = tf + k1 * (1 - b + b * (doc_len / max(avgdl, 1.0)))
                score += idf * ((tf * (k1 + 1)) / denom)
            scores.append(score)

        return scores

    def query(
        self,
        embedding: list[float],
        top_k: int,
        scope: str | None = None,
        query_text: str | None = None,
    ) -> list[dict]:
        total_docs = self._collection.count()
        if total_docs == 0:
            return []

        candidate_k = min(max(top_k * 5, 40), total_docs)
        query_args = {
            "query_embeddings": [embedding],
            "n_results": candidate_k,
        }
        if scope:
            query_args["where"] = {"scope": scope}

        results = self._collection.query(**query_args)

        vec_ids = results.get("ids", [[]])[0]
        vec_docs = results.get("documents", [[]])[0]
        vec_metas = results.get("metadatas", [[]])[0]
        vec_distances = results.get("distances", [[]])[0]

        candidates: dict[str, dict] = {}
        vec_rank_map: dict[str, int] = {}

        for rank, doc_id in enumerate(vec_ids, start=1):
            metadata = vec_metas[rank - 1] or {}
            vec_rank_map[doc_id] = rank
            candidates[doc_id] = {
                "id": doc_id,
                "text": vec_docs[rank - 1],
                "source": metadata.get("source"),
                "scope": metadata.get("scope"),
                "distance": vec_distances[rank - 1] if vec_distances else None,
                "metadata": metadata,
            }

        if query_text and query_text.strip():
            get_args = {"include": ["documents", "metadatas"]}
            if scope:
                get_args["where"] = {"scope": scope}
            all_items = self._collection.get(**get_args)

            all_ids = all_items.get("ids", [])
            all_docs = all_items.get("documents", [])
            all_metas = all_items.get("metadatas", [])

            bm25_scores = self._bm25_scores(query_text, all_docs)
            ranked_bm25 = sorted(
                zip(all_ids, all_docs, all_metas, bm25_scores),
                key=lambda x: x[3],
                reverse=True,
            )

            bm25_rank_map: dict[str, int] = {}
            for rank, (doc_id, doc_text, meta, score) in enumerate(
                ranked_bm25[:candidate_k], start=1
            ):
                if score <= 0:
                    continue
                bm25_rank_map[doc_id] = rank
                if doc_id not in candidates:
                    metadata = meta or {}
                    candidates[doc_id] = {
                        "id": doc_id,
                        "text": doc_text,
                        "source": metadata.get("source"),
                        "scope": metadata.get("scope"),
                        "distance": None,
                        "metadata": metadata,
                    }

            rrf_k = 60
            scored_candidates = []
            for doc_id, item in candidates.items():
                v_rank = vec_rank_map.get(doc_id, candidate_k + 20)
                b_rank = bm25_rank_map.get(doc_id, candidate_k + 20)
                rrf_score = (1.5 / (rrf_k + v_rank)) + (0.8 / (rrf_k + b_rank))
                scored_candidates.append((rrf_score, item))

            scored_candidates.sort(key=lambda x: x[0], reverse=True)

            final_results = []
            article_counts: dict[str, int] = {}
            for _, item in scored_candidates:
                art = (item.get("metadata") or {}).get("article")
                if art:
                    if article_counts.get(art, 0) >= 3:
                        continue
                    article_counts[art] = article_counts.get(art, 0) + 1
                final_results.append(item)
                if len(final_results) >= top_k:
                    break

            return final_results

        return list(candidates.values())[:top_k]

    def count(self) -> int:
        return self._collection.count()

    def delete(self, ids: list[str]) -> None:
        if ids:
            self._collection.delete(ids=ids)

    def delete_by_source(self, source: str) -> None:
        results = self._collection.get(
            where={"source": source},
            include=[],
        )

        if results["ids"]:
            self._collection.delete(ids=results["ids"])

    def get(self, ids: list[str]) -> dict:
        return self._collection.get(ids=ids)


vector_store = VectorStore()