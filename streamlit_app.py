"""LinguaLadder as a Streamlit app.

Run locally:   streamlit run streamlit_app.py
On first start it builds the indexes from data/raw (about a minute) if they are missing.
"""
import subprocess
import sys

import pandas as pd
import streamlit as st

from lingualadder.config import ALPHA, DATA_DIR, LANGUAGES, LEVELS, NATIVE_LANGUAGES
from lingualadder.ladder import ladder_strip
from lingualadder.search import LinguaLadder, adapt_target, cefr_display

st.set_page_config(page_title="LinguaLadder", page_icon="🪜", layout="wide")

LEVEL_COLORS = {"beginner": "#15803d", "intermediate": "#b45309", "advanced": "#b91c1c"}
EXAMPLES = {"en": ["volcano", "chocolate", "Frida Kahlo", "chess", "football"],
            "es": ["volcán", "chocolate", "Frida Kahlo", "ajedrez", "fútbol"]}


@st.cache_resource(show_spinner="Building the search index (first start only, about a minute)...")
def load_engine():
    if not all((DATA_DIR / f"index_{l}.pkl").exists() for l in ("en", "es")):
        subprocess.run([sys.executable, "-m", "lingualadder.build"], check=True)
    return LinguaLadder(lazy=True)


@st.cache_data(show_spinner=False)
def run_search(lang, query, target, alpha, rerank, k):
    return load_engine().search(lang, query, target, alpha=alpha, rerank=rerank, k=k)


@st.cache_data(show_spinner=False, max_entries=500)
def do_translate(text, src, tgt):
    from lingualadder.translate import translate
    return translate(text, src, tgt)["text"]


def badge(text, color):
    return (f"<span style='background:{color};color:white;padding:2px 8px;border-radius:10px;"
            f"font-size:0.75rem;margin-right:4px'>{text}</span>")


def result_card(r, lang, i):
    lv = r["level"]
    st.markdown(
        f"**{i}. [{r['title']}]({r['url']})** &nbsp; "
        + badge(lv.capitalize(), LEVEL_COLORS.get(lv, "#555"))
        + badge(cefr_display(r["difficulty"], lang), "#334155")
        + ("" if r.get("on_topic", True) else badge("passing mention", "#94a3b8")),
        unsafe_allow_html=True)
    st.caption(f"Difficulty {r['difficulty']:.2f} · relevance {r['relevance']:.2f} · level fit {r['fit']:.2f} · "
               f"{r.get('words', 0):,} words · {r['source']}")
    st.write(r["snippet"][:400] + ("…" if len(r["snippet"]) > 400 else ""))


# ---------------- sidebar: learner profile ----------------
st.sidebar.title("🪜 LinguaLadder")
st.sidebar.caption("Wikipedia search ranked for relevance and reading level")
lang = st.sidebar.selectbox("I'm learning", list(LANGUAGES), format_func=LANGUAGES.get)
level = st.sidebar.radio("My level", list(LEVELS), index=1, format_func=lambda l: LEVELS[l]["label"])

if "target" not in st.session_state or st.session_state.get("level") != level:
    st.session_state.target = LEVELS[level]["target"]
    st.session_state.level = level

st.sidebar.metric("Target difficulty", f"{st.session_state.target:.2f}")
c1, c2 = st.sidebar.columns(2)
if c1.button("Too easy", width="stretch"):
    st.session_state.target = adapt_target(st.session_state.target, ["too_easy"])
    st.rerun()
if c2.button("Too hard", width="stretch"):
    st.session_state.target = adapt_target(st.session_state.target, ["too_hard"])
    st.rerun()

with st.sidebar.expander("Ranking settings"):
    alpha = st.slider("Weight on relevance (a)", 0.0, 1.0, float(ALPHA), 0.05,
                      help="1.0 = plain relevance, lower values favour articles at your level")
    k = st.slider("Results", 5, 20, 10)
    compare = st.checkbox("Compare with plain BM25", value=False)
native = st.sidebar.selectbox("Translate into", list(NATIVE_LANGUAGES),
                              index=list(NATIVE_LANGUAGES).index("en" if lang != "en" else "es"),
                              format_func=NATIVE_LANGUAGES.get)

tab_search, tab_translate, tab_about = st.tabs(["Search", "Translate", "About the project"])

# ---------------- search ----------------
with tab_search:
    st.header("Find articles you can actually read")
    q = st.text_input("Search Wikipedia", placeholder="e.g. " + ", ".join(EXAMPLES[lang][:3]))
    st.caption("Try: " + " · ".join(EXAMPLES[lang]))
    if q.strip():
        engine = load_engine()
        target = st.session_state.target
        results = run_search(lang, q, target, alpha, True, k)
        if not results:
            st.warning("No articles matched. Try another word.")
        else:
            wide = run_search(lang, q, target, alpha, True, 100)
            strip = ladder_strip(wide)
            if strip:
                st.subheader("The ladder for this topic")
                cols = st.columns(3)
                for col, rung in zip(cols, strip):
                    with col:
                        d = rung["doc"]
                        st.markdown(badge(rung["level"].capitalize(), LEVEL_COLORS[rung["level"]]),
                                    unsafe_allow_html=True)
                        st.markdown(f"[{d['title']}]({d['url']})" if d else "_No article at this level_")
            if compare:
                left, right = st.columns(2)
                with left:
                    st.subheader("LinguaLadder")
                    for i, r in enumerate(results, 1):
                        result_card(r, lang, i)
                with right:
                    st.subheader("Plain BM25")
                    for i, r in enumerate(run_search(lang, q, target, alpha, False, k), 1):
                        result_card(r, lang, i)
            else:
                st.subheader(f"Top {len(results)} for your level")
                for i, r in enumerate(results, 1):
                    result_card(r, lang, i)
                    st.divider()

# ---------------- translate ----------------
with tab_translate:
    st.header("Translate a word or sentence")
    st.caption(f"From {LANGUAGES[lang]} into {NATIVE_LANGUAGES[native]}. Paste something you read in an article.")
    text = st.text_area("Text", height=100)
    if st.button("Translate") and text.strip():
        try:
            st.success(do_translate(text, lang, native))
        except Exception as e:  # network-dependent
            st.error(f"Translation is unavailable right now ({e}).")

# ---------------- about ----------------
with tab_about:
    st.header("About LinguaLadder")
    st.write("A graduate Information Retrieval course project by Pradeep Reddy Sama, Marco Cerritos, "
             "Akshay Karasani and Ryan Zappone. Search engines return the most relevant pages, not the ones a "
             "learner can read. LinguaLadder re-ranks BM25 results by how close each article's predicted "
             "difficulty is to the learner's target level.")
    m = st.columns(4)
    m[0].metric("Level match", "0.434", "+0.212 vs BM25")
    m[1].metric("nDCG@10", "0.770", "-0.022 vs BM25", delta_color="inverse")
    m[2].metric("Difficulty accuracy", "0.860", "+0.088 vs length only")
    m[3].metric("Gap to ideal level", "0.136", "-48% with feedback", delta_color="inverse")
    st.latex(r"\text{score} = a\cdot\frac{\text{BM25}}{\max} + (1-a)\cdot e^{-(d-t)^2/2\sigma^2},"
             r"\quad a=0.5,\ \sigma=0.15")
    st.subheader("Results (152 English + 179 Spanish queries, each at 3 levels)")
    st.dataframe(pd.DataFrame([
        ["English", "Plain BM25", 0.801, 0.819, 0.218], ["English", "LinguaLadder", 0.747, 0.792, 0.465],
        ["Spanish", "Plain BM25", 0.731, 0.764, 0.226], ["Spanish", "LinguaLadder", 0.690, 0.748, 0.403],
        ["Both", "Plain BM25", 0.766, 0.792, 0.222], ["Both", "LinguaLadder", 0.719, 0.770, 0.434]],
        columns=["Language", "System", "P@10", "nDCG@10", "Level match"]), hide_index=True,
        width="stretch")
    st.subheader("The relevance-level trade-off")
    tr = pd.DataFrame({"a": [1.0, 0.8, 0.6, 0.5, 0.2], "nDCG@10": [0.824, 0.811, 0.781, 0.770, 0.723],
                       "Level match": [0.226, 0.339, 0.420, 0.434, 0.458]}).set_index("a").sort_index(ascending=False)
    st.line_chart(tr.reset_index().set_index("a"))
    st.caption("Level match is the share of the top 10 within ±0.15 of the learner's target. Relevance labels are "
               "automatic, so true precision is probably higher. Article text: Wikipedia and Vikidia, CC BY-SA.")
    st.markdown("[Live browser demo](https://pradeepreddy0099.github.io/lingualadder/app/) · "
                "[Code on GitHub](https://github.com/pradeepReddy0099/lingualadder)")
