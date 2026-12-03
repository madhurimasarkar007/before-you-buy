import re
from pathlib import Path

import chromadb
from chromadb.utils import embedding_functions

DATA_DIR = Path("data")
DB_DIR = "chroma_db"
COLLECTION = "before_you_buy"
EMBED_MODEL = "all-MiniLM-L6-v2"
MAX_REVIEW_CHARS = 800   # ~256-token limit of MiniLM; longer reviews get split


def parse_reviews(text):
    reviews = []
    for block in text.split("---"):
        block = block.strip()
        if not block:
            continue
        rating, incentivized, body_lines = -1, "unknown", []
        for line in block.splitlines():
            if line.replace(" ", "").startswith("Rating:"):
                rating = int(line.split(":", 1)[1].strip())
            elif line.replace(" ", "").startswith("Incentivized:"):
                incentivized = line.split(":", 1)[1].strip().lower()
            else:
                body_lines.append(line)
        reviews.append({"text": "\n".join(body_lines).strip(),
                        "rating": rating, "incentivized": incentivized})
    return reviews


def chunk_specs(text, max_chars=800):
    sections = [s.strip() for s in re.split(r"\n\s*\n", text) if s.strip()]
    chunks, current = [], ""
    for section in sections:
        if current and len(current) + len(section) > max_chars:
            chunks.append(current)
            current = section
        else:
            current = f"{current}\n\n{section}" if current else section
    if current:
        chunks.append(current)
    return chunks


def build_chunks(product_dir):
    product = product_dir.name
    ids, docs, metas = [], [], []

    with open(product_dir / "specs.txt", encoding="utf-8") as f:
        for i, chunk in enumerate(chunk_specs(f.read(), max_chars=0)):
            ids.append(f"{product}-spec-{i}")
            docs.append(chunk)
            metas.append({"source": "official_spec", "product": product,
                          "rating": -1, "review_id": -1, "incentivized": "n/a"})

    with open(product_dir / "reviews.txt", encoding="utf-8") as f:
        for review_id, r in enumerate(parse_reviews(f.read())):
            if len(r["text"]) <= MAX_REVIEW_CHARS:
                pieces = [r["text"]]
            else:
                pieces = chunk_specs(r["text"], max_chars=400)
            for j, piece in enumerate(pieces):
                ids.append(f"{product}-review-{review_id}-{j}")
                docs.append(piece)
                metas.append({"source": "user_review", "product": product,
                              "rating": r["rating"], "review_id": review_id,
                              "incentivized": r["incentivized"]})
    return ids, docs, metas


def get_collection(reset=False):
    client = chromadb.PersistentClient(path=DB_DIR)
    ef = embedding_functions.SentenceTransformerEmbeddingFunction(model_name=EMBED_MODEL)
    if reset:
        try:
            client.delete_collection(COLLECTION)
        except Exception:
            pass
    return client.get_or_create_collection(
        COLLECTION, embedding_function=ef, metadata={"hnsw:space": "cosine"})


if __name__ == "__main__":
    col = get_collection(reset=True)

    for product_dir in sorted(p for p in DATA_DIR.iterdir() if p.is_dir()):
        ids, docs, metas = build_chunks(product_dir)
        col.add(ids=ids, documents=docs, metadatas=metas)
        n_spec = sum(m["source"] == "official_spec" for m in metas)
        n_rev = sum(m["source"] == "user_review" for m in metas)
        print(f"{product_dir.name}: {n_spec} spec chunks, {n_rev} review chunks")

    print(f"Total in DB: {col.count()}")

    res = col.query(query_texts=["How long does the battery last?"], n_results=3,
                    where={"source": "user_review"})
    print("\nTop review chunks for 'battery':")
    for doc, meta, dist in zip(res["documents"][0], res["metadatas"][0], res["distances"][0]):
        print(f"  [review {meta['review_id']}, {meta['rating']}★, sim {1 - dist:.2f}] {doc[:90]}...")