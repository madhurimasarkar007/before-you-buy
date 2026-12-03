import html
import re

import streamlit as st

st.set_page_config(page_title="Before You Buy", page_icon="🛍️", layout="centered")

# ---------- Product catalogue (friendly names for database slugs) ----------
PRODUCTS = {
    "asus_g14": {"name": "ASUS ROG Zephyrus G14 (2021)", "emoji": "💻", "type": "14-inch gaming laptop"},
}

# ---------- Quick questions a beginner can tap ----------
TOPICS = [
    ("🔋", "Battery life", "How long does the battery really last?"),
    ("⚖️", "Weight", "How heavy is it to carry around?"),
    ("🌀", "Noise & heat", "Does it get loud or hot?"),
    ("🖥️", "Screen", "How good is the screen?"),
    ("🔊", "Speakers", "How good are the speakers?"),
    ("🛠️", "Reliability", "Is it well built and reliable?"),
]

VERDICTS = {
    "matches":         ("✅", "Lives up to the claims", "#DDF3E6", "#1F6B45"),
    "mixed":           ("🤔", "Mixed picture",          "#FCEBD9", "#8A5A1F"),
    "overpromised":    ("⚠️", "Overpromised",           "#F9DCE1", "#8E2F45"),
    "not_enough_info": ("🔍", "Not enough info yet",    "#DEECF8", "#2F5D86"),
}

# ---------- Styling ----------
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Fraunces:opsz,wght@9..144,600;9..144,700&family=DM+Sans:wght@400;500;700&display=swap');

html, body, p, li, label, input, button, textarea, .stMarkdown { font-family: 'DM Sans', sans-serif; }
h1, h2, h3, h4 { font-family: 'Fraunces', serif; }

[data-testid="stAppViewContainer"] { background: linear-gradient(180deg, #FBF8F4 0%, #F5F0FB 100%); }
header[data-testid="stHeader"] { background: transparent; }
[data-testid="stToolbar"], #MainMenu, footer { visibility: hidden; }
.block-container { max-width: 820px; padding-top: 2.5rem; padding-bottom: 4rem; }

.hero { text-align: center; margin-bottom: 1.2rem; }
.hero-title { font-family: 'Fraunces', serif; font-size: 2.7rem; color: #2E2A3B; margin: 0; }
.hero-sub { color: #6B6580; font-size: 1.1rem; margin-top: .4rem; line-height: 1.5; }

.step { font-weight: 700; color: #7A62C9; letter-spacing: .06em; text-transform: uppercase;
        font-size: .78rem; margin: 1.6rem 0 .5rem; }

.stButton > button { border-radius: 999px; border: 1px solid #E4DBF5; background: #FFFFFF;
                     color: #2E2A3B; padding: .6rem 1rem; width: 100%; font-weight: 500;
                     transition: all .15s ease; }
.stButton > button:hover { background: #F1ECF9; border-color: #B79CED; color: #2E2A3B; }
[data-testid="stFormSubmitButton"] > button { background: #B79CED; color: #FFFFFF; border: none;
                     border-radius: 999px; font-weight: 700; padding: .55rem 1.4rem; }
[data-testid="stFormSubmitButton"] > button:hover { background: #A386E6; color: #FFFFFF; }
[data-testid="stForm"] { border: none; padding: 0; }
.stTextInput input, [data-baseweb="select"] > div { border-radius: 14px !important; }

.verdict { border-radius: 22px; padding: 1.4rem 1.6rem; margin: 1.2rem 0 .4rem; }
.verdict .label { font-weight: 700; font-size: .82rem; letter-spacing: .06em; text-transform: uppercase; }
.verdict .bottom { font-family: 'Fraunces', serif; font-size: 1.35rem; line-height: 1.45; margin-top: .4rem; color: #2E2A3B; }

.card { background: #FFFFFF; border: 1px solid #EEE8F7; border-radius: 18px; padding: 1.1rem 1.3rem;
        margin: .7rem 0; box-shadow: 0 2px 12px rgba(120, 100, 180, .06); line-height: 1.6; color: #3A3550; }
.card h4 { margin: 0 0 .35rem; font-size: 1.05rem; color: #2E2A3B; }

.cite { background: #F1ECF9; color: #6A4FC0; border-radius: 6px; padding: 0 .35rem;
        font-size: .78em; font-weight: 700; white-space: nowrap; }
.cite.buyer { background: #E3F2EA; color: #2F7A55; }
.cite { cursor: help; }
.quote { background: #FFFFFF; border: 1px solid #EEE8F7; border-left: 4px solid #CDBBF3; border-radius: 12px;
         padding: .7rem 1rem; margin: .45rem 0; color: #3A3550; line-height: 1.55; font-size: .95rem; }
.quote.buyer { border-left-color: #A8DCC0; }
.quote .who { font-weight: 700; font-size: .8rem; color: #6B6580; margin-bottom: .2rem; }
.quote .score { float: right; font-weight: 500; color: #9A94AE; }
.confidence { color: #6B6580; font-size: .92rem; margin: .2rem 0 1rem; text-align: center; }
.footnote { color: #8A84A0; font-size: .85rem; text-align: center; margin-top: 2.5rem; line-height: 1.5; }
</style>
""", unsafe_allow_html=True)


def pretty(text, specs=(), reviews=()):
    """Escape Claude's text for HTML; turn [S1]/[R2] into friendly pills that show the quote on hover."""
    safe = html.escape(str(text or ""))

    def pill(match):
        kind, num = match.group(1), int(match.group(2))
        pool, cls, name = (specs, "", "📄 Spec") if kind == "S" else (reviews, " buyer", "💬 Buyer")
        quote = pool[num - 1]["text"] if 0 < num <= len(pool) else ""
        tip = html.escape(quote[:300] + ("…" if len(quote) > 300 else ""), quote=True)
        return f'<span class="cite{cls}" title="{tip}">{name} {num}</span>'

    return re.sub(r"\[(S|R)(\d+)\]", pill, safe)


def card(title, body, specs=(), reviews=()):
    st.markdown(f'<div class="card"><h4>{title}</h4>{pretty(body, specs, reviews)}</div>', unsafe_allow_html=True)


# ---------- Header (shows instantly, before heavy libraries load) ----------
st.markdown("""
<div class="hero">
  <div class="hero-title">🛍️ Before You Buy</div>
  <div class="hero-sub">See what the brand promises, what real buyers say,<br>and where the two don't match. In plain English.</div>
</div>
""", unsafe_allow_html=True)


@st.cache_resource(show_spinner=False)
def load_backend():
    from ingest import get_collection
    from rag import answer
    return get_collection(), answer


with st.spinner("Getting things ready... (the first load takes about 20 seconds)"):
    col, answer = load_backend()

available = sorted({m["product"] for m in col.get(include=["metadatas"])["metadatas"]})


def label(slug):
    p = PRODUCTS.get(slug, {"name": slug.replace("_", " ").title(), "emoji": "📦", "type": ""})
    return f"{p['emoji']}  {p['name']}"


# ---------- Step 1: product ----------
st.markdown('<div class="step">Step 1 · Pick a product</div>', unsafe_allow_html=True)
product = st.selectbox("Product", available, format_func=label, label_visibility="collapsed")

# ---------- Step 2: question ----------
st.markdown('<div class="step">Step 2 · What matters to you?</div>', unsafe_allow_html=True)
question = None
cols = st.columns(3)
for i, (emoji, name, q) in enumerate(TOPICS):
    if cols[i % 3].button(f"{emoji}  {name}", key=f"topic_{i}"):
        question = q

with st.form("ask", clear_on_submit=False):
    typed = st.text_input("Or ask in your own words",
                          placeholder="e.g. Is it good for college students?")
    if st.form_submit_button("Check it ✨") and typed.strip():
        question = typed.strip()

# ---------- Run ----------
if question:
    with st.spinner("Reading the official specs and real buyer reviews..."):
        data, raw, specs, reviews = answer(question, product, col=col)
    st.session_state.result = {"q": question, "data": data, "raw": raw, "specs": specs, "reviews": reviews}

# ---------- Result ----------
res = st.session_state.get("result")
if res:
    st.markdown(f'<div class="step">Your answer · “{html.escape(res["q"])}”</div>', unsafe_allow_html=True)
    data = res["data"]

    if data:
        emoji, title, bg, fg = VERDICTS.get(data.get("verdict"), VERDICTS["not_enough_info"])
        st.markdown(f"""
        <div class="verdict" style="background:{bg};">
          <div class="label" style="color:{fg};">{emoji} {title}</div>
          <div class="bottom">{pretty(data.get("bottom_line"), res["specs"], res["reviews"])}</div>
        </div>""", unsafe_allow_html=True)

        n = data.get("reviewers_on_topic")
        if isinstance(n, int):
            strength = "limited evidence" if n < 2 else "some evidence" if n < 4 else "good evidence"
            st.markdown(f'<div class="confidence">Based on {n} buyer review{"s" if n != 1 else ""} '
                        f'that mention this · {strength}</div>', unsafe_allow_html=True)

        card("📣 What the brand promises", data.get("official_claim"), res["specs"], res["reviews"])
        card("💬 What buyers actually say", data.get("what_buyers_say"), res["specs"], res["reviews"])
        card("👀 Watch out for", data.get("watch_out_for"), res["specs"], res["reviews"])
    else:
        st.markdown(res["raw"])   # fallback if the reply wasn't valid JSON

    with st.expander("📖 Read the original quotes"):
        st.caption("Hover over any 📄 Spec or 💬 Buyer tag above to see its quote, or read them all here.")
        tech = st.toggle("Show technical details", value=False,
                         help="Shows how closely each quote matched your question (0 to 1).")

        st.markdown("**📄 From the official specs**")
        for i, s in enumerate(res["specs"], 1):
            score = f'<span class="score">match {s["sim"]}</span>' if tech else ""
            st.markdown(f'<div class="quote"><div class="who">Spec {i}{score}</div>'
                        f'{html.escape(s["text"]).replace(chr(10), "<br>")}</div>', unsafe_allow_html=True)

        st.markdown("**💬 From real buyers**")
        for i, r in enumerate(res["reviews"], 1):
            m = r["meta"]
            stars = "★" * m["rating"] + "☆" * (5 - m["rating"]) if m["rating"] > 0 else "no rating"
            score = f'<span class="score">match {r["sim"]}</span>' if tech else ""
            st.markdown(f'<div class="quote buyer"><div class="who">Buyer {i} · {stars}{score}</div>'
                        f'{html.escape(r["text"]).replace(chr(10), "<br>")}</div>', unsafe_allow_html=True)

st.markdown(f"""<div class="footnote">Answers use only the official product page and real buyer reviews. Nothing is made up.<br>
Currently covering: {", ".join(PRODUCTS.get(p, {"name": p})["name"] for p in available)}</div>""",
            unsafe_allow_html=True)