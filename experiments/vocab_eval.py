"""Vocabulary experiments: the vocabulary-aware search term, and what looked-up ("new word") marks are worth.

A simulated learner knows the N most frequent words of the language (frequency = number of article openings
containing the word; N = 300 / 1,500 / 5,000 for beginner / intermediate / advanced). Both parts use the same
queries and relevance as evaluate.py.

beta    Vocabulary-aware re-ranking (the `known`/`beta` option in search()). Each learner searches at their
        level's target; for several beta values we measure nDCG@10, P@10, known-word coverage (mean share of
        tokens in the top-10 snippets the learner knows) and readable share (top-10 snippets with >= 90% known).
        -> data/vocab_eval.json
lookup  A learner whose true level differs from the level they declared. In a session of 30 topic queries
        they read the top result's snippet and mark up to MAXMARK words they do not know. Arms:
          fixed  nothing is learned from the session (declared target, declared known set)
          marks  marked words leave the known set (what the app does)
          adapt  marks plus a difficulty nudge: if the share of unknown words in the top snippet is above HARD
                 the target goes down by STEP; below EASY it goes up by STEP (a learner who marks nothing is
                 not asked anything, so EASY needs the 'too easy' button in the real app)
          hard   like adapt but only the downward nudge (what lookups alone can tell us)
        Measured over the whole session and the last 10 queries: nDCG@10, coverage and readable share under
        the TRUE vocabulary.  -> data/lookup_eval.json

python -m experiments.vocab_eval [beta|lookup]   (default: both)
"""
import json
import sys

import numpy as np

from lingualadder.config import DATA_DIR, LEVELS
from lingualadder.search import LinguaLadder, adapt_target
from lingualadder.textproc import index_tokens
from lingualadder.vocab import known_set, ranked_words

from .evaluate import build_queries, ndcg

BETAS = (0.0, 0.1, 0.3, 0.5, 1.0, 2.0)
HARD, EASY, STEP, MAXMARK, N_Q = 0.20, 0.03, 0.07, 5, 30
ARMS = ("fixed", "marks", "hard", "adapt")


def coverage(snippet, known, lang):
    """Share of the snippet's tokens that are in `known` (0 for an empty snippet)."""
    toks = index_tokens(snippet, lang)
    return sum(t in known for t in toks) / len(toks) if toks else 0.0


# ---- beta: vocabulary-aware re-ranking

def run_beta(eng=None):
    eng = eng or LinguaLadder()
    qs_all = build_queries(eng)
    out = {}
    for lang, qs in qs_all.items():
        for level, cfg in LEVELS.items():
            known = eng.known_words(lang, level)
            for beta in BETAS:
                agg = {"ndcg10": [], "p10": [], "coverage": [], "readable": []}
                for q, topic, n_rel in qs:
                    top = eng.search(lang, q, cfg["target"], known=known, beta=beta)
                    rels = [1 if r["topic"] == topic else 0 for r in top]
                    agg["ndcg10"].append(ndcg(rels, n_rel))
                    agg["p10"].append(sum(rels) / 10)
                    covs = [coverage(r["snippet"], known, lang) for r in top]
                    if covs:
                        agg["coverage"].append(float(np.mean(covs)))
                        agg["readable"].append(float(np.mean([c >= 0.9 for c in covs])))
                out[f"{lang}/{level}/beta{beta}"] = {k: round(float(np.mean(v)), 3) for k, v in agg.items()}
    summ = {}
    for lang in qs_all:
        for beta in BETAS:
            rows = [out[f"{lang}/{lv}/beta{beta}"] for lv in LEVELS]
            summ[f"{lang}/beta{beta}"] = {k: round(float(np.mean([r[k] for r in rows])), 3) for k in rows[0]}
    out["summary"] = summ
    (DATA_DIR / "vocab_eval.json").write_text(json.dumps(out, indent=1))
    return out


# ---- lookup: new-word marks when the declared level is wrong

def session(eng, lang, qs, true_lvl, decl_lvl, arm, ranked, seed):
    rng = np.random.default_rng(seed)
    order = rng.permutation(len(qs))[:N_Q]
    true_known = known_set(ranked, true_lvl, lang=lang)
    marked, target = [], LEVELS[decl_lvl]["target"]
    rows = []
    for i in order:
        q, topic, n_rel = qs[i]
        known = known_set(ranked, decl_lvl, marked if arm != "fixed" else (), lang)
        top = eng.search(lang, q, target, known=known)
        if not top:
            continue
        rels = [1 if r["topic"] == topic else 0 for r in top]
        covs = [coverage(r["snippet"], true_known, lang) for r in top]
        rows.append((ndcg(rels, n_rel), float(np.mean(covs)), float(np.mean([c >= 0.9 for c in covs])), target))
        if arm == "fixed":
            continue
        toks = index_tokens(top[0]["snippet"], lang)
        unk = [t for t in toks if t not in true_known]
        share = len(unk) / len(toks) if toks else 0.0
        marked += list(dict.fromkeys(unk))[:MAXMARK]
        if arm in ("adapt", "hard"):
            if share > HARD:
                target = adapt_target(target, ["too_hard"], step=STEP)
            elif share < EASY and arm == "adapt":
                target = adapt_target(target, ["too_easy"], step=STEP)
    a = np.array(rows)
    return {"ndcg_all": a[:, 0].mean(), "cov_all": a[:, 1].mean(), "read_all": a[:, 2].mean(),
            "ndcg_last": a[-10:, 0].mean(), "cov_last": a[-10:, 1].mean(), "read_last": a[-10:, 2].mean(),
            "target_end": a[-1, 3]}


def run_lookup(eng=None, seeds=8):
    eng = eng or LinguaLadder()
    qs_all = build_queries(eng)
    out = {}
    for lang, qs in qs_all.items():
        ranked = ranked_words(eng.docs[lang], lang)
        for arm in ARMS:
            for true_lvl in LEVELS:
                for decl in LEVELS:
                    rs = [session(eng, lang, qs, true_lvl, decl, arm, ranked, s) for s in range(seeds)]
                    out[f"{lang}/{arm}/true-{true_lvl}/decl-{decl}"] = {k: round(float(np.mean([r[k] for r in rs])), 3) for k in rs[0]}
    summ = {}
    for lang in qs_all:
        for arm in ARMS:
            for scope, pick in (("mismatched", lambda t, d: t != d), ("matched", lambda t, d: t == d)):
                rows = [v for k, v in out.items() if k.startswith(f"{lang}/{arm}/") and
                        pick(k.split("true-")[1].split("/")[0], k.split("decl-")[1])]
                summ[f"{lang}/{arm}/{scope}"] = {m: round(float(np.mean([r[m] for r in rows])), 3) for m in rows[0] if m != "target_end"}
    out["summary"] = summ
    (DATA_DIR / "lookup_eval.json").write_text(json.dumps(out, indent=1))
    return out


def main(argv):
    which = argv[0] if argv else "all"
    if which not in ("all", "beta", "lookup"):
        sys.exit(__doc__)
    eng = LinguaLadder()
    for name, fn in (("beta", run_beta), ("lookup", run_lookup)):
        if which in ("all", name):
            for k, v in fn(eng)["summary"].items():
                print(name, k, v)


if __name__ == "__main__":
    main(sys.argv[1:])
