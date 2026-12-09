"""LinguaLadder on Streamlit, with the same interface as the browser demo (docs/app).

Run locally:   streamlit run streamlit_app.py
The page, styles and scripts come from docs/app in this repo; the search data (docs/app/data/*.json)
is loaded from the GitHub Pages copy of the same folder.
"""
from pathlib import Path

import streamlit as st

APP_DIR = Path(__file__).resolve().parent / "docs" / "app"
DATA_BASE = "https://pradeepreddy0099.github.io/lingualadder/app/"

st.set_page_config(page_title="LinguaLadder: Wikipedia at your reading level", page_icon="🪜", layout="wide",
                   initial_sidebar_state="collapsed")

# Hide Streamlit's own chrome so only the LinguaLadder interface shows.
st.markdown("""<style>
header[data-testid="stHeader"], footer, #MainMenu, [data-testid="stToolbar"], [data-testid="stDecoration"] {display:none;}
.block-container {padding:0 !important; max-width:100% !important;}
iframe {display:block;}
</style>""", unsafe_allow_html=True)


@st.cache_data
def build_page():
    html = (APP_DIR / "index.html").read_text(encoding="utf-8")
    css = (APP_DIR / "style.css").read_text(encoding="utf-8")
    # data/<lang>.json and Wiktionary links resolve against the published demo
    html = html.replace("<head>", f'<head>\n<base href="{DATA_BASE}">', 1)
    html = html.replace('<link rel="stylesheet" href="style.css">', f"<style>\n{css}\n</style>")
    for js in ("i18n.js", "ll.js", "placement.js", "app.js"):
        code = (APP_DIR / js).read_text(encoding="utf-8").replace("</script>", "<\\/script>")
        html = html.replace(f'<script src="{js}"></script>', f"<script>\n{code}\n</script>")
    return html


if hasattr(st, "iframe"):  # Streamlit 1.5x+: sizes itself to the page
    st.iframe(build_page(), height="content")
else:
    import streamlit.components.v1 as components
    components.html(build_page(), height=2400, scrolling=True)
