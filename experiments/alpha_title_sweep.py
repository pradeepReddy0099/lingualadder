"""Alpha x sigma sweep of the re-ranker with the exact-title bonus on (en and es, mean of the three levels).

python -m experiments.alpha_title_sweep   -> data/alpha_title_sweep.json
"""
import json

import numpy as np

from lingualadder.config import DATA_DIR
from lingualadder.search import LinguaLadder

from .evaluate import retrieval_eval

ALPHAS = (0.4, 0.5, 0.6, 0.7)
SIGMAS = (0.10, 0.15)
METRICS = ("lingualadder_p10", "lingualadder_ndcg10", "lingualadder_level_match")


def main():
    eng, out = LinguaLadder(), []
    for a in ALPHAS:
        for s in SIGMAS:
            r = retrieval_eval(eng, alpha=a, sigma=s)
            row = {"alpha": a, "sigma": s}
            for lang in ("en", "es"):
                levels = [lv for lv in r[lang] if lv != "queries"]
                row[lang] = {k: round(float(np.mean([r[lang][lv][k] for lv in levels])), 3) for k in METRICS}
            out.append(row)
            print(json.dumps(row), flush=True)
    (DATA_DIR / "alpha_title_sweep.json").write_text(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
