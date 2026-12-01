from app.core.chunker import chunk_text
from app.core.llm_client import embed_batch
from app.core.vector_store import VectorStore
from app.core.document_loader import load_documents
from app.config.settings import COMPANY_KB_SCOPE


def _build_metadata(source: str, piece: dict) -> dict:
    meta = {
        "source": source,
        "chunk_index": piece["chunk_index"],
        "token_count": piece["token_count"],
        "scope": COMPANY_KB_SCOPE,
    }
    if piece.get("article"):
        meta["article"] = str(piece["article"])
    if piece.get("page") is not None:
        meta["page"] = int(piece["page"])
    return meta


def run():
    documents = load_documents()

    if not documents:
        print("Nothing to ingest.")
        return

    vector_store = VectorStore()

    total_chunks = 0

    for doc in documents:
        source = doc["source"]

        # Split document into chunks
        pieces = chunk_text(doc["text"])

        if not pieces:
            print(f"Skipping empty document: {source}")
            continue

        # Extract chunk texts
        chunks = [piece["text"] for piece in pieces]

        # Create metadata
        metadatas = [_build_metadata(source, piece) for piece in pieces]

        # Create unique IDs
        ids = [
            f"{source}::{piece['chunk_index']}"
            for piece in pieces
        ]

        print(f"Processing {source}: {len(chunks)} chunk(s)")

        # Generate embeddings
        embeddings = embed_batch(chunks)

        # Remove old chunks for this document
        vector_store.delete_by_source(source)

        # Store new chunks
        vector_store.add(
            ids=ids,
            embeddings=embeddings,
            documents=chunks,
            metadatas=metadatas,
        )

        total_chunks += len(chunks)

        print(f"Indexed successfully: {source}")

    print("\nIngestion completed.")
    print(f"New chunks indexed: {total_chunks}")
    print(f"Total chunks in vector store: {vector_store.count()}")


if __name__ == "__main__":
    run()