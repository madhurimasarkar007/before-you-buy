import json
import re
import sys

import anthropic
from dotenv import load_dotenv

from ingest import get_collection

load_dotenv()
MODEL = "claude-sonnet-5-5"


# ---------- R: retrieval ----------

def search(col, query, where, k):
    """One filtered search. Caps k at how many chunks match the filter."""
    available = len(col.get(where=where, include=[])["ids"])
    if available == 0:
        return []
    res = col.query(query_texts=[query], n_results=min(k, available), where=where)
    return [{"text": d, "meta": m, "sim": round(1 - dist, 2)}
            for d, m, dist in zip(res["documents"][0], res["metadatas"][0], res["distances"][0])]


def best_per_reviewer(results, k):
    """Keep only the top-scoring excerpt from each reviewer, up to k reviewers."""
    seen, out = set(), []
    for r in results:
        rid = r["meta"]["review_id"]
        if rid not in seen:
            seen.add(rid)
            out.append(r)
        if len(out) == k:
            break
    return out


def retrieve(question, product, k_spec=3, k_review=8, col=None):
    col = col or get_collection()
    prod = {"product": product}
    rev = {"source": "user_review"}

    specs = search(col, question, {"$and": [prod, {"source": "official_spec"}]}, k_spec)
    low = best_per_reviewer(
        search(col, question, {"$and": [prod, rev, {"rating": {"$gte": 1}}, {"rating": {"$lte": 3}}]}, k_review * 2),
        k_review // 2)
    high = best_per_reviewer(
        search(col, question, {"$and": [prod, rev, {"rating": {"$gte": 4}}]}, k_review * 2),
        k_review // 2)
    reviews = sorted(low + high, key=lambda r: r["sim"], reverse=True)
    return specs, reviews


# ---------- A: augmentation ----------

SYSTEM = (
    "You help everyday shoppers decide whether to buy a product by comparing what the "
    "manufacturer claims with what real buyers report. Use ONLY the provided excerpts and never "
    "add outside knowledge. Treat [S] excerpts as marketing claims and [R] excerpts as individual "
    "anecdotes, not facts. Write for someone with no technical background: short sentences, no "
    "jargon, and explain any technical term or unit in plain words (e.g. '76Wh' = battery size)."
)

OUTPUT_INSTRUCTIONS = """Respond with ONLY a JSON object (no other text, no code fences) with these keys:

{
  "verdict": one of "matches", "mixed", "overpromised", "not_enough_info",
  "bottom_line": "1-2 plain-English sentences a non-technical shopper can act on",
  "official_claim": "What the manufacturer says about this, citing [S#]. If no spec excerpt addresses it, say the manufacturer doesn't mention it.",
  "what_buyers_say": "Patterns among reviewers who actually discuss this topic. Count REVIEWERS, not excerpts (e.g. '3 of {N} reviewers...'). Cite [R#]. Ignore off-topic excerpts.",
  "watch_out_for": "Where claims and real experience differ, or any caveat a buyer should know. If nothing, say so.",
  "reviewers_on_topic": integer count of distinct reviewers who actually discuss this topic
}

Verdict rules:
- "matches": buyers broadly confirm the claim
- "mixed": some buyers confirm and some don't, or the official sources contradict each other
- "overpromised": buyers report clearly worse than what is claimed
- "not_enough_info": fewer than 2 reviewers discuss it, or there is no claim to compare"""


def build_prompt(question, product, specs, reviews):
    n_reviewers = len({r["meta"]["review_id"] for r in reviews})
    lines = [f"Product: {product}", f"Question: {question}", "", "=== OFFICIAL SPEC CLAIMS ==="]
    for i, s in enumerate(specs, 1):
        lines.append(f"[S{i}] {s['text']}")
    lines += ["", f"=== USER REVIEW EXCERPTS (from {n_reviewers} different reviewers) ==="]
    for i, r in enumerate(reviews, 1):
        m = r["meta"]
        lines.append(f"[R{i} | reviewer #{m['review_id']} | {m['rating']}★] {r['text']}")
    lines += ["", OUTPUT_INSTRUCTIONS.replace("{N}", str(n_reviewers))]
    return "\n".join(lines)


def parse_answer(raw):
    """Turn Claude's reply into a dict. Returns None if it isn't valid JSON."""
    cleaned = re.sub(r"^```(?:json)?\s*|\s*```$", "", raw.strip())
    try:
        return json.loads(cleaned)
    except json.JSONDecodeError:
        match = re.search(r"\{.*\}", raw, re.DOTALL)
        if match:
            try:
                return json.loads(match.group())
            except json.JSONDecodeError:
                pass
    return None


# ---------- G: generation ----------

def answer(question, product, col=None):
    specs, reviews = retrieve(question, product, col=col)
    prompt = build_prompt(question, product, specs, reviews)
    client = anthropic.Anthropic()      # reads ANTHROPIC_API_KEY from .env
    msg = client.messages.create(
        model=MODEL,
        max_tokens=4000,
        system=SYSTEM,
        messages=[{"role": "user", "content": prompt}],
    )
    raw = "".join(block.text for block in msg.content if block.type == "text")
    return parse_answer(raw), raw, specs, reviews


if __name__ == "__main__":
    question = sys.argv[1] if len(sys.argv) > 1 else "How is the battery life?"
    data, raw, specs, reviews = answer(question, "asus_g14")
    print(json.dumps(data, indent=2) if data else raw)
    print(f"\n--- Evidence: {len(specs)} spec chunks, {len(reviews)} reviewers ---")
