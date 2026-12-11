# LinguaLadder

Wikipedia search ranked for relevance **and** reading level, for learners of English and Spanish.
Graduate Information Retrieval course project by Pradeep Reddy Sama, Marco Cerritos, Akshay Karasani and Ryan Zappone.

**Live app:** https://lingualadder-ir.streamlit.app/

## How it works

```
query ─► BM25 (top 100) ─► re-rank: a · BM25/max + (1 − a) · exp(−(difficulty − target)² / 2σ²)   a = 0.5, σ = 0.15
      ─► top 10 with level + CEFR badges ─► "too easy / too hard" feedback moves the learner's target
```

Difficulty comes from a logistic-regression model trained on easy (Simple English Wikipedia, Vikidia) vs. regular
Wikipedia articles. The app runs entirely in the browser ([`docs/app/`](docs/app/)); Streamlit serves it.

## Data

About **5,000 articles** in [`data/raw/`](data/raw/) (JSONL, one article per line), collected through the MediaWiki
API: **2,174 English** (1,003 easy) and **2,854 Spanish** (955 easy), from Wikipedia, Simple English Wikipedia and
Vikidia. Text is CC BY-SA. Re-collect with `python -m lingualadder.collect`.

## Run

```bash
pip install -r requirements.txt               # Python 3.10+
python -m lingualadder.build                  # difficulty model + BM25 index from data/raw
python -m experiments.evaluate                # main results -> data/eval_report.md
python -m http.server -d docs                 # app at http://localhost:8000/app/
```

`lingualadder/` is the core (collection, features, difficulty model, search), `experiments/` has one script per
evaluation, and `corpus_tools/` has the one-off scripts that grew the corpus.

## Results

Computed on the full 17,208-article collection (8,408 English, 8,800 Spanish, 304 topics), of which `data/raw/` is a
subset, so rerunning on the included data gives somewhat different numbers. 152 English and 179 Spanish queries, each
at 3 levels.

| Language | System | P@10 | nDCG@10 | Level match (±0.15) |
|---|---|---|---|---|
| English | Plain BM25 | 0.801 | 0.819 | 0.218 |
| English | **LinguaLadder** | 0.747 | 0.792 | 0.465 |
| Spanish | Plain BM25 | 0.731 | 0.764 | 0.226 |
| Spanish | **LinguaLadder** | 0.690 | 0.748 | 0.403 |

- Level match roughly doubles for about 0.02 nDCG@10.
- Difficulty model: 0.860 accuracy (5-fold CV) vs. 0.772 for sentence and word length alone.
- Feedback simulation: "too easy / too hard" cut the gap to a learner's ideal difficulty from 0.264 to 0.136.
- CEFR bands match external CEFR-labelled texts well in English (93% within one band) but not in Spanish (67%), so
  Spanish bands are approximate.

**Limitations:** relevance labels are automatic (relevant = collected for the query's topic), level match uses our
own difficulty scores, and learners are simulated rather than real.
