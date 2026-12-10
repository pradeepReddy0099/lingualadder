"""Title queries: when the query is (a version of) an article's title, does that article come first? (en and es)

Three query types, each tied to one score bonus in search.py:
  nav      the exact title of a topic article (the topic chips the apps show), at the 3 level targets;
           also reports the level fit of the top 10, so the cost of the bonus is visible.
           Bonus: TITLE_BONUS, swept over the values given on the command line.  -> data/nav_eval.json
  prefix   the first 2 words of a 3-5 word title.     Bonus: PREFIX_MATCH (0 vs 0.25).  -> data/prefix_eval.json
  reorder  the words of a 2-3 word title, reversed.    Bonus: REORDER_MATCH (0 vs 0.5).  -> data/reorder_eval.json

python -m experiments.title_eval                 run all three
python -m experiments.title_eval nav [bonus ...] run one (nav takes optional title-bonus values)
"""
import json
import sys
import unicodedata

from lingualadder import search as S
from lingualadder.config import DATA_DIR, LEVELS
from lingualadder.recommend import topic_labels
from lingualadder.search import LinguaLadder

LANGS = ("en", "es")


def norm(s):
    """Lower case, accents removed: 'Volcán' and 'volcan' compare equal."""
    return unicodedata.normalize("NFKD", s.lower()).encode("ascii", "ignore").decode().strip()


def nav(ll, bonus):
    res = {}
    for lang in LANGS:
        docs = ll.docs[lang]
        labels = topic_labels(docs, lang)
        bytitle = {}
        for d in docs:
            bytitle.setdefault(norm(d["title"]), set()).add(d["id"])
        qs = [labels.get(t, t) for t in sorted({d["topic"] for d in docs if d.get("topic")})]
        qs = [q for q in qs if norm(q) in bytitle]
        res[lang] = {"queries": len(qs)}
        for level, cfg in LEVELS.items():
            r1 = r3 = 0
            fit = []
            for q in qs:
                ids = bytitle[norm(q)]
                top = ll.search(lang, q, cfg["target"], k=10, title_bonus=bonus)
                pos = [i for i, x in enumerate(top) if x["id"] in ids]
                r1 += bool(pos and pos[0] == 0)
                r3 += bool(pos and pos[0] < 3)
                fit.append(sum(abs(x["difficulty"] - cfg["target"]) <= 0.15 for x in top) / max(len(top), 1))
            res[lang][level] = {"rank1": round(r1 / len(qs), 3), "top3": round(r3 / len(qs), 3),
                                "level_match": round(sum(fit) / len(fit), 3)}
    return res


def prefix(ll):
    out = {}
    for lang in LANGS:
        docs = [d for d in ll.docs[lang] if "(" not in d["title"] and 3 <= len(d["title"].split()) <= 5][::8][:250]
        r1 = r3 = 0
        for d in docs:
            q = " ".join(d["title"].split()[:2])
            titles = [x["title"] for x in ll.search(lang, q, 0.5, k=10)]
            r1 += bool(titles and titles[0] == d["title"])
            r3 += d["title"] in titles[:3]
        out[lang] = {"queries": len(docs), "rank1": round(r1 / len(docs), 3), "top3": round(r3 / len(docs), 3)}
    return out


def reorder(ll):
    out = {}
    for lang in LANGS:
        docs = [d for d in ll.docs[lang] if "(" not in d["title"] and len(d["title"].split()) in (2, 3)
                and "disambig" not in d["title"].lower()][::12][:250]
        res = {"queries": len(docs)}
        for level, cfg in LEVELS.items():
            r1 = 0
            for d in docs:
                q = " ".join(reversed(d["title"].split()))
                top = ll.search(lang, q, cfg["target"], k=10)
                r1 += bool(top and top[0]["title"] == d["title"])
            res[level] = round(r1 / len(docs), 3)
        out[lang] = res
    return out


def sweep_module_setting(ll, name, values, fn):
    """Run fn(ll) with search.<name> set to each value in turn; the original value is restored afterwards."""
    orig, out = getattr(S, name), {}
    try:
        for v in values:
            setattr(S, name, v)
            out[str(v)] = fn(ll)
            print(name, v, out[str(v)], flush=True)
    finally:
        setattr(S, name, orig)
    return out


def run_nav(ll, bonuses=(0.0, 0.1, 0.2, 0.3, 0.5)):
    out = {}
    for b in bonuses:
        out[str(b)] = nav(ll, b)
        for lang in LANGS:
            r = out[str(b)][lang]
            print(f"bonus {b}: {lang} n={r['queries']} " + " | ".join(
                f"{lv[:3]} r1 {r[lv]['rank1']} top3 {r[lv]['top3']} fit {r[lv]['level_match']}" for lv in LEVELS), flush=True)
    (DATA_DIR / "nav_eval.json").write_text(json.dumps(out, indent=1))


def run_prefix(ll):
    out = sweep_module_setting(ll, "PREFIX_MATCH", (0.0, 0.25), prefix)
    (DATA_DIR / "prefix_eval.json").write_text(json.dumps(out, indent=1))


def run_reorder(ll):
    out = sweep_module_setting(ll, "REORDER_MATCH", (0.0, 0.5), reorder)
    (DATA_DIR / "reorder_eval.json").write_text(json.dumps(out, indent=1))


def main(argv):
    which, rest = (argv[0], argv[1:]) if argv else ("all", [])
    if which not in ("all", "nav", "prefix", "reorder"):
        sys.exit(__doc__)
    ll = LinguaLadder()
    if which in ("all", "nav"):
        run_nav(ll, [float(x) for x in rest] or (0.0, 0.1, 0.2, 0.3, 0.5))
    if which in ("all", "prefix"):
        run_prefix(ll)
    if which in ("all", "reorder"):
        run_reorder(ll)


if __name__ == "__main__":
    main(sys.argv[1:])
