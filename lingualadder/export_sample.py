"""Build the small, topic-balanced SAMPLE of the web index that GitHub Pages serves (the full index is ~50 MB).

Per language and topic it keeps up to 2 beginner, 1 intermediate and 1 advanced article (deterministic),
re-numbers postings and keeps the full-corpus idf. Reads data/web/<lang>.json (python -m lingualadder.export_web).
Usage: python -m lingualadder.export_sample [--out DIR] [lang ...]   (default: docs/app/data, en es)"""
import argparse, hashlib, json, os
from collections import defaultdict
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FULL = os.path.join(ROOT, 'data', 'web')
QUOTA = {'beginner': 2, 'intermediate': 1, 'advanced': 1}


def load_full(lang):
    d = json.load(open(os.path.join(FULL, lang + '.json'), encoding='utf-8'))
    for i in range(2, (d.get('parts') or 0) + 2):
        d['terms'].update(json.load(open(os.path.join(FULL, f'{lang}.p{i}.json'), encoding='utf-8')))
    return d


def sample(d):
    by = defaultdict(list)
    for i, doc in enumerate(d['docs']):
        by[(doc[7], doc[5])].append(i)
    keep = []
    for (topic, lv), ids in by.items():
        ids.sort(key=lambda i: hashlib.md5(d['docs'][i][0].encode()).hexdigest())
        keep += ids[:QUOTA.get(lv, 0)]
    keep = sorted(set(keep))
    new = {old: n for n, old in enumerate(keep)}
    terms = {}
    for t, flat in d['terms'].items():
        out, prev, cur = [flat[0]], 0, 0
        for j in range(1, len(flat), 2):
            cur += flat[j]
            if cur in new:
                out += [new[cur] - prev, flat[j + 1]]
                prev = new[cur]
        if len(out) > 1:
            terms[t] = out
    dl = [d['dl'][i] for i in keep]
    o = {k: v for k, v in d.items() if k not in ('docs', 'dl', 'terms', 'parts')}
    o.update(docs=[d['docs'][i] for i in keep], dl=dl, terms=terms, n=len(keep), avgdl=round(sum(dl) / len(dl), 3), sample=True)
    return o


def main(langs, out):
    os.makedirs(out, exist_ok=True)
    for l in langs:
        o = sample(load_full(l))
        f = os.path.join(out, l + '.json')
        json.dump(o, open(f, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
        print(l, o['n'], 'docs,', len(o['terms']), 'terms ->', f, round(os.path.getsize(f) / 1e6, 2), 'MB')


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument('langs', nargs='*', default=['en', 'es'])
    ap.add_argument('--out', default=os.path.join(ROOT, 'docs', 'app', 'data'))
    a = ap.parse_args()
    main(a.langs, a.out)
