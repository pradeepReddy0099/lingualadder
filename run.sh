#!/usr/bin/env bash
# One-command setup: install, build the index from the included data, evaluate, serve the browser app.
set -e
pip install -r requirements.txt
[ -f data/raw/enwiki.jsonl ] || python -m lingualadder.collect   # only if raw data is missing (~15 min)
python -m lingualadder.build
python -m experiments.evaluate
echo "LinguaLadder: open http://localhost:8000/app/"
python -m http.server 8000 -d docs
