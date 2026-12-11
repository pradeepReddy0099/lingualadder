"""LinguaLadder on Streamlit: serves the browser app from docs/app, with the search data embedded in the page.
Run `streamlit run streamlit_app.py`."""

import base64
import gzip
import hashlib
import json

from pathlib import Path

import streamlit as st

APP_DIR = Path(__file__).resolve().parent / "docs" / "app"
LANGS = ("en", "es")

st.set_page_config(page_title="LinguaLadder: Wikipedia at your reading level", page_icon="🪜", layout="wide",
                   initial_sidebar_state="collapsed")

# Hide Streamlit's own chrome so only the LinguaLadder interface shows.
st.markdown("""<style>
header[data-testid="stHeader"], footer, #MainMenu, [data-testid="stToolbar"], [data-testid="stDecoration"] {display:none;}
.block-container {padding:0 !important; max-width:100% !important;}
iframe {display:block;}
</style>""", unsafe_allow_html=True)

# Unpacks the embedded index for a language the first time the app asks for it.
LOADER = """<script>
(function () {
  const packed = %s;
  async function unpack(b64) {
    const bytes = Uint8Array.from(atob(b64), c => c.charCodeAt(0));
    const stream = new Blob([bytes]).stream().pipeThrough(new DecompressionStream('gzip'));
    return JSON.parse(await new Response(stream).text());
  }
  const done = {};
  window.LL_EMBEDDED = {};
  for (const lang of Object.keys(packed)) {
    Object.defineProperty(window.LL_EMBEDDED, lang, {
      enumerable: true,
      get() { return done[lang] || (done[lang] = unpack(packed[lang])); }
    });
  }
})();
</script>"""


def _load_index(lang):
    idx = json.loads((APP_DIR / "data" / f"{lang}.json").read_text(encoding="utf-8"))
    for i in range(2, (idx.get("parts") or 0) + 2):
        idx["terms"].update(json.loads((APP_DIR / "data" / f"{lang}.p{i}.json").read_text(encoding="utf-8")))
    idx.pop("parts", None)
    return idx


def app_version():
    """Fingerprint of every file in docs/app, so the cached page is rebuilt whenever one of them changes."""
    h = hashlib.sha1()
    for f in sorted(p for p in APP_DIR.rglob("*") if p.is_file()):
        h.update(str(f.relative_to(APP_DIR)).encode() + f.read_bytes())
    return h.hexdigest()


@st.cache_data
def build_page(version):  # `version` is only the cache key: a new one forces a rebuild
    html = (APP_DIR / "index.html").read_text(encoding="utf-8")
    css = (APP_DIR / "style.css").read_text(encoding="utf-8")
    html = html.replace('<link rel="stylesheet" href="style.css">', f"<style>\n{css}\n</style>")
    packed = {lang: base64.b64encode(gzip.compress(json.dumps(_load_index(lang), separators=(",", ":"))
                                                  .encode("utf-8"), 9)).decode("ascii") for lang in LANGS}
    html = html.replace("</head>", LOADER % json.dumps(packed) + "\n</head>", 1)
    for js in ("i18n.js", "ll.js", "placement.js", "app.js"):
        code = (APP_DIR / js).read_text(encoding="utf-8").replace("</script>", "<\\/script>")
        html = html.replace(f'<script src="{js}"></script>', f"<script>\n{code}\n</script>")
    return html


if hasattr(st, "iframe"):  # Streamlit 1.5x+: sizes itself to the page
    st.iframe(build_page(app_version()), height="content")
else:
    import streamlit.components.v1 as components
    components.html(build_page(app_version()), height=2400, scrolling=True)
