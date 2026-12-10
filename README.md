# LinguaLadder

**Wikipedia search ranked for relevance *and* reading level, for learners of English and Spanish.**

Graduate Information Retrieval course project by Pradeep Reddy Sama, Marco Cerritos, Akshay Karasani and Ryan Zappone.

- **Project site (questions, takeaways, results):** https://pradeepreddy0099.github.io/lingualadder/
- **Live demo (runs in the browser, no install):** https://pradeepreddy0099.github.io/lingualadder/app/
- **Data:** included in [`data/raw/`](data/raw/) (see [`data/README.md`](data/README.md))

## Set up and run

The app runs entirely in the browser ([`docs/app/`](docs/app/)), so trying it needs no install:

```bash
python -m http.server -d docs     # open http://localhost:8000/app/  (same app and data as the live demo)
```

Python (**3.10+**) is for building the index and reproducing the results:

```bash
git clone https://github.com/pradeepReddy0099/lingualadder.git
cd lingualadder
python -m venv .venv && source .venv/bin/activate     # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python -m lingualadder.build      # trains the difficulty model, builds BM25 indexes from data/raw (~15 s)
```

Or run `./run.sh` (install, build, evaluate, serve the app).

**Dependencies** (`requirements.txt`): requests, regex, numpy, scikit-learn, scipy, snowballstemmer, pytest;
streamlit and pandas for the Streamlit wrapper ([`streamlit_app.py`](streamlit_app.py), same interface as the demo).

**Reproduce the results**

```bash
python -m experiments.evaluate      # difficulty model + retrieval tables -> data/eval_report.md
python -m experiments.grad_eval     # baselines, ablations, significance tests -> data/grad_eval.json
python -m experiments.adapt_eval    # adaptive-level simulation -> data/adapt_eval.json
python -m pytest                    # unit tests
```

Every other experiment is in [`experiments/`](experiments/) too, one script per question, each writing
`data/<name>.json` (see the table below).

**Browser version:** [`docs/app/`](docs/app/) is the only copy of the app; GitHub Pages and the Streamlit wrapper
both serve it. Because the full index is about 50 MB, it carries a topic-balanced demo sample
(1,175 English and 1,139 Spanish articles, 5.2 MB, in `docs/app/data/`), and the page says so under the results.
To rebuild the browser data:

```bash
python -m lingualadder.export_web      # full-corpus index -> data/web/{en,es}.json (not committed)
python -m lingualadder.export_sample   # demo sample from it -> docs/app/data/
python -m lingualadder.web_parity      # Python's top-10 for sample queries -> tests/js/parity_expected.json
```

JavaScript tests (Node, run from the repo root, need `data/web/` from `export_web`):
`for t in tests/js/*_test.js; do node $t; done`. `parity_test.js` checks that the JavaScript ranking matches Python.

## Data

17,208 articles collected from Wikipedia through the MediaWiki API on 304 topics (volcanoes, football, chocolate,
Frida Kahlo, chess, ...): **8,408 English** (2,114 easy) and **8,800 Spanish** (2,086 easy). The easy examples come from Simple English Wikipedia
and Vikidia; the regular ones from English and Spanish Wikipedia. The raw JSONL files are in `data/raw/`; re-collect
with `python -m lingualadder.collect` (~15 minutes). Text is CC BY-SA. The scripts that later grew and patched
the corpus (larger collection, Spanish growth, level-coverage fills, Spanish topic labels) are in
[`corpus_tools/`](corpus_tools/); their output is already in `data/raw/`, so they are not needed to rebuild.

## How it works

```
query ─► BM25 over the language's index (top 100 candidates)
      ─► re-rank:  score = a · BM25/max  +  (1 − a) · exp(−(difficulty − target)² / 2σ²)     a = 0.5, σ = 0.15
      ─► top 10 with level + CEFR badges ─► tap any word to look it up (Wiktionary)
      ─► "too easy / too hard" feedback moves the learner's target level
```

| Module | What it does |
|---|---|
| `lingualadder/collect.py` | Downloads topical articles from Wikipedia, Simple English Wikipedia and Vikidia |
| `lingualadder/textproc.py` | Tokenization and the 15 difficulty features |
| `lingualadder/difficulty.py` | Logistic regression difficulty model (features z-scored per language) |
| `lingualadder/search.py` | BM25 written from scratch, level-aware re-ranker, adaptive target |
| `lingualadder/vocab.py`, `recommend.py`, `placement.py` | Known words, topic picks, placement scoring (Python copies of the browser rules, used by the experiments) |
| `lingualadder/export_web.py`, `export_sample.py`, `web_parity.py` | Browser index (full and Pages sample) and the JS parity fixture |
| `experiments/evaluate.py`, `grad_eval.py`, `adapt_eval.py` | Main results (tables below) |
| `experiments/title_eval.py` | Title queries (exact, prefix, reordered) and the title bonuses |
| `experiments/vocab_eval.py` | Vocabulary-aware ranking and looked-up word marks |
| `experiments/cefr_validate.py`, `cefr_es_exp.py`, `cefr_split.py` | CEFR band validation, the Spanish CEFR experiment, display split of the top band |
| `experiments/` (others) | Difficulty-model variants, ranking sweeps, placement, recommendation and read-next checks |
| `corpus_tools/` | One-off corpus growth and coverage scripts |
| `docs/app/` | The app: JS BM25 + re-ranker (`ll.js`), interface (`app.js`), placement test, English/Spanish text |
| `docs/index.html` | Project site |
| `tests/`, `tests/js/` | Python tests; JavaScript tests and the mobile layout check |

Levels: Beginner < 0.35 ≤ Intermediate < 0.65 ≤ Advanced, targets 0.20 / 0.50 / 0.80.

## Results (English + Spanish: 152 English and 179 Spanish queries, each at 3 levels)

Corpus: 8,408 English articles (2,114 easy) and 8,800 Spanish articles (2,086 easy). Every one of the 304 topics has
at least one beginner, one intermediate and one advanced article in both languages. Top 10 results, default settings
(topic guard on, a = 0.5).

| Language | System | P@10 | nDCG@10 | Level match (±0.15 of target) |
|---|---|---|---|---|
| English | Plain BM25 | 0.801 | 0.819 | 0.218 |
| English | **LinguaLadder** | 0.747 | 0.792 | 0.465 |
| Spanish | Plain BM25 | 0.731 | 0.764 | 0.226 |
| Spanish | **LinguaLadder** | 0.690 | 0.748 | 0.403 |
| Both | Plain BM25 | 0.766 | 0.792 | 0.222 |
| Both | **LinguaLadder** | 0.719 | 0.770 | 0.434 |

- Level match roughly doubles for a cost of about 0.02 nDCG@10 (an article titled exactly like the query gets a score bonus, so name searches find it first). The weight `a` moves along this trade-off
  (alpha sweep in `data/eval_report.md`: a = 0.8 gives nDCG@10 0.811 and level match 0.339).
- Difficulty model: 0.860 accuracy (5-fold CV) vs 0.772 for sentence and word length alone; trained on one language
  and tested on the other it reaches 0.804 (es) and 0.879 (en).
- Second evaluation (`data/grad_eval.json`, 331 queries, source-label level fit with paired significance tests):
  level fit by source label 0.500 (BM25) -> 0.762 (LinguaLadder). It uses a different relevance judgement, so its
  nDCG@10 values (0.789 -> 0.507) are not comparable with the table above.
- Adaptive level: in simulation, "too easy / too hard" feedback cut the gap to a learner's ideal difficulty from
  0.264 to 0.136.
- Relevance labels are automatic (an article is relevant if it was collected for the query's topic), so true
  precision is probably higher.

## Limitations

Automatic relevance labels; level match judged with our own difficulty scores (we also report a source-label
measure); simulated rather than real learners; easy articles are still fewer than regular ones on many topics.


## CEFR bands, validated
`python -m experiments.cefr_validate` scores externally CEFR-labelled texts (UniversalCEFR: Cambridge exams and ELG for English, Kwiziq and Habla Cultura for Spanish) with the production difficulty model. English: Spearman 0.84 with the CEFR level, bands exact 51% / within one band 93% on held-out texts (the old bands: 5% / 39%). Spanish: Spearman 0.18, bands exact 27% / within one 67%, no better than always guessing the most common level, so Spanish bands are indicative only (see CHANGELOG).
