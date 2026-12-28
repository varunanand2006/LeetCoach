"""Choose which problems to train on, and write finetune/data/splits.json.

    python finetune/splits.py

Deterministic. Eval problems and their variants can never be chosen.
"""
import collections, json, os, random, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from runcode import parse_examples, signature

OUT = os.path.join(HERE, 'data', 'splits.json')
SIZES = {'train': 700, 'validation': 100}
PILOT = 70  # the first training problems to generate, before paying for the rest


def load_rows():
    with open(os.path.join(os.path.dirname(HERE), 'scripts', 'leetcode_dataset.json'), encoding='utf-8') as f:
        return {q['problem_slug']: q for q in json.load(f)['questions']}


def load_held_out():
    with open(os.path.join(HERE, 'data', 'held_out_slugs.json'), encoding='utf-8') as f:
        return set(json.load(f))


def usable(row):
    """One ordinary Python method, with constraints and at least two examples we can run."""
    snippet = (row.get('code_snippets') or {}).get('python3') or ''
    if 'class Solution' not in snippet or len(re.findall(r'^\s+def ', snippet, re.M)) != 1 or not row['constraints']:
        return False
    try:
        sig = signature(snippet)
    except (IndexError, ValueError):
        return False
    if not all(len(p) == 2 for p in sig[1]) or "'Node'" in snippet or '"Node"' in snippet:
        return False
    return len(parse_examples(row, sig)) >= 2


def family(slug):
    """Numbered sequels share a name, and must not straddle two splits."""
    return re.sub(r'-(i{1,3}|iv|v|vi{0,3}|ix|x)$', '', slug)


def build(rows, held):
    groups = collections.defaultdict(list)
    held_families = {family(s) for s in held}
    for slug, row in rows.items():
        if slug not in held and family(slug) not in held_families and usable(row):
            groups[family(slug)].append(slug)
    order = sorted(groups)
    random.Random('leetcoach-splits').shuffle(order)
    # Match the eval's mix: a quarter easy, half medium, a quarter hard.
    share = {'Easy': .25, 'Medium': .5, 'Hard': .25}
    out = {name: [] for name in SIZES}
    room = {n: {d: round(size * s) for d, s in share.items()} for n, size in SIZES.items()}
    for fam in order:
        need = collections.Counter(rows[s]['difficulty'] for s in groups[fam])
        for name in ('validation', 'train'):
            if all(room[name][d] >= k for d, k in need.items()):
                out[name] += groups[fam]
                for d, k in need.items():
                    room[name][d] -= k
                break
    out['pilot'] = out['train'][:PILOT]
    return out


if __name__ == '__main__':
    rows = load_rows()
    splits = build(rows, load_held_out())
    with open(OUT, 'w', encoding='utf-8', newline='\n') as f:
        json.dump(splits, f, indent=1)
    for name, slugs in splits.items():
        print(name, len(slugs), dict(collections.Counter(rows[s]['difficulty'] for s in slugs)))
