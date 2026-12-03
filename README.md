# 🛍️ Before You Buy

**A RAG tool that compares what a manufacturer *claims* about a product with what real buyers *report*, and flags where the two don't match, in plain English with every claim cited.**

Ask *"How is the battery life?"* and get:
- a **verdict**: ✅ Lives up to the claims · 🤔 Mixed picture · ⚠️ Overpromised · 🔍 Not enough info
- a one-line **bottom line** a non-technical shopper can act on
- **What the brand promises**, **What buyers actually say**, and **Watch out for**, each sentence tagged with the exact spec or review it came from

<!-- Add a screenshot: save it as docs/screenshot.png and uncomment the next line -->
<!-- ![App screenshot](docs/screenshot.png) -->

---

## Why not a standard RAG?

A basic RAG runs **one** similarity search over everything and keeps the top-k chunks. For a comparison question that fails: buyer reviews are more numerous and phrased like user questions ("the fans are so loud"), so they crowd the spec chunks out of the top-k, and the model has no claim to compare against.

This project tags every chunk with metadata at ingestion and runs **separate filtered searches**:

| Search | Filter | k |
|---|---|---|
| Official claims | `source = official_spec` | 3 |
| Critical reviews | `source = user_review AND rating 1–3` | 4 |
| Positive reviews | `source = user_review AND rating 4–5` | 4 |

Each answer is therefore guaranteed evidence from **both** sides, balanced between critical and positive buyers.

## Pipeline

```
ingest.py   specs.txt + reviews.txt → chunk → tag metadata → embed (all-MiniLM-L6-v2) → ChromaDB
rag.py      question → 3 filtered searches → 1 excerpt per reviewer → labeled prompt → Claude → JSON verdict
app.py      Streamlit UI: pick product → tap a topic or type a question → verdict + cited cards
```

## Design decisions

- **Spec sections = one chunk each.** Spec facts are short lookups; merging sections (e.g. Audio + Network + Battery) blurred their embeddings so battery questions missed the battery spec.
- **One review = one chunk, unless it's long.** A review is the natural unit of opinion. But `all-MiniLM-L6-v2` reads only ~256 tokens, so longer reviews were silently losing their endings. Long reviews are split into ~400-character pieces, each keeping its `review_id`.
- **Count reviewers, not chunks.** Retrieval keeps the best excerpt per reviewer, and the prompt tells the model to count distinct reviewers ("2 of 8 reviewers…").
- **Grounding.** The model may use only the provided excerpts, must cite every claim, and returns structured JSON with a fixed verdict scale.
- **Two audiences.** Beginners see a verdict and plain-language cards; similarity scores are hidden behind a "Show technical details" toggle.

## Results so far

- Splitting long reviews at paragraph level raised the top retrieval match for a battery question from **0.35 → 0.47** and surfaced the correct review paragraph first.
- For *"How much does it weigh?"* the system caught the manufacturer **contradicting itself**: spec table 1.70 kg vs marketing copy "just 1.6 kg".
- A formal evaluation (10 questions, every claim checked against its cited excerpt) is in progress.

## Run it locally

```bash
git clone https://github.com/madhurimasarkar007/before-you-buy.git
cd before-you-buy
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env            # add your Anthropic API key
# add product data — see data/README.md
python ingest.py
streamlit run app.py
```

## Known limitations

- Small dataset: one product (2021 ASUS ROG Zephyrus G14), 10 Best Buy reviews, collected and cleaned manually.
- Vector search always returns k results, so weakly related excerpts can appear; the prompt instructs the model to ignore off-topic ones.
- Short multi-topic reviews ("Great screen. Great battery.") embed poorly for any single topic.

## Roadmap

- [ ] 10-question evaluation with per-claim grounding rate
- [ ] "Add a product" flow: paste specs + reviews in the app and ingest automatically
- [ ] More reviews and a second product for comparisons
- [ ] Public dataset (Amazon Reviews 2023) for a fully reproducible demo

## Stack
Python · ChromaDB · sentence-transformers · Claude API (Anthropic) · Streamlit
