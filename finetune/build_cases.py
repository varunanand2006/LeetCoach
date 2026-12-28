"""Turn problems.py into finetune/data/eval_cases.jsonl, checking everything by running it.

    python finetune/build_cases.py

Fails if a correct or slow solution gets any test wrong, or if a planted bug passes them all.
"""
import collections, concurrent.futures, itertools, json, os, random, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
from problems import PROBLEMS
from runcode import full_code, parse_examples, run, same, show, signature, submission

OUT = os.path.join(HERE, 'data', 'eval_cases.jsonl')
HELD_OUT = os.path.join(HERE, 'data', 'held_out_slugs.json')
RANDOM_TESTS = 150
MODES = ('learn', 'practice', 'interview')

# Correct solutions someone could still fairly criticise: a better bound exists, or deep
# recursion could overflow. Flagging those isn't inventing a bug, so they aren't used as clean code.
NOT_CLEAN = {
    'kth-largest-element-in-an-array', 'group-anagrams', 'longest-common-subsequence', 'top-k-frequent-elements',
    'word-break', 'median-of-two-sorted-arrays', 'network-delay-time', 'merge-k-sorted-lists', 'coin-change',
    'word-ladder', 'number-of-islands', 'longest-increasing-path-in-a-matrix', 'binary-tree-maximum-path-sum',
    'validate-binary-search-tree', 'maximum-depth-of-binary-tree', 'burst-balloons',
    'longest-consecutive-sequence', 'unique-paths', 'rotting-oranges',
    'split-array-largest-sum',
}
# Slow versions whose constraints are too gentle to call them clearly too slow.
NOT_CLEARLY_SLOW = {
    'valid-parentheses', 'median-of-two-sorted-arrays', 'merge-k-sorted-lists', 'merge-intervals',
    'valid-anagram', 'single-number', 'top-k-frequent-elements', 'group-anagrams',
}


def description(row):
    """What the panel would read off the page, lost exponents included: the backend repairs them."""
    text = re.split(r'\nExample 1:|\nConstraints:', row['description'])[0]
    for ex in row['examples'] or []:
        text += f"\n\nExample {ex['example_num']}:\n{ex['example_text']}"
    return text + '\n\nConstraints:\n' + '\n'.join(row['constraints'] or [])


def verify(problem, row):
    """Run every version of one problem. Returns (codes, first failing submission per bug)."""
    snippet = row['code_snippets']['python3']
    sig = signature(snippet)
    good = full_code(snippet, problem['body'])
    rng = random.Random(problem['slug'])
    examples = parse_examples(row, sig)
    assert examples, f"{problem['slug']}: no example could be parsed"
    for args, want in examples:
        got = run(good, problem, args, sig)
        assert same(problem, got, ('ok', want)), f"{problem['slug']}: example {args} gave {got}, want {want}"
    tests = [a for a, _ in examples] + [problem['gen'](rng) for _ in range(RANDOM_TESTS)]
    wants = [run(good, problem, a, sig) for a in tests]
    bad = [(a, w) for a, w in zip(tests, wants) if w[0] != 'ok']
    assert not bad, f"{problem['slug']}: correct solution fails: {bad[0]}"

    slow = None
    if problem['slow']:
        slow = full_code(snippet, problem['slow'][1])
        for a, w in zip(tests, wants):
            got = run(slow, problem, a, sig)
            if got[0] == 'timeout':
                continue  # it is the slow one, after all
            assert same(problem, got, w), f"{problem['slug']}: slow version on {a} gave {got}, want {w}"

    bugs = []
    for category, old, new, what in problem['bugs']:
        assert problem['body'].count(old) == 1, f"{problem['slug']}: bug text is not unique: {old!r}"
        code = full_code(snippet, problem['body'].replace(old, new))
        fails = [(a, w, g) for a, w in zip(tests, wants) if not same(problem, g := run(code, problem, a, sig), w)]
        assert fails, f"{problem['slug']}: no test catches the bug: {what}"
        args, want, got = min(fails, key=lambda f: len(show(f[0])))
        sub = submission(sig, args, want, got)
        bugs.append({'category': category, 'what': what, 'code': code, 'submission': sub,
                     'failRate': round(len(fails) / len(tests), 2)})
    return {'snippet': snippet, 'good': good, 'slow': slow, 'bugs': bugs}


def verify_at(index, row):
    # By index, because the test generators are lambdas and can't be sent to another process.
    return verify(PROBLEMS[index], row)


def partial(snippet, body):
    """The first half of the solution, as if the user stopped there."""
    lines = body.split('\n')
    return full_code(snippet, '\n'.join(lines[:max(1, len(lines) // 2)]))


def case_body(row, mode, code, coaching, level=1, submission=None):
    return {'mode': mode, 'language': 'Python', 'code': code,
            'problem': {'difficulty': row['difficulty'], 'tags': row['topics'], 'description': description(row)},
            'problemContext': {'hints': row['hints'] or [], 'constraints': row['constraints'] or []},
            'submissionResult': submission, 'hintLevel': level, 'coachingMode': coaching}


def build():
    with open(os.path.join(ROOT, 'scripts', 'leetcode_dataset.json'), encoding='utf-8') as f:
        rows = {r['problem_slug']: r for r in json.load(f)['questions']}
    cases = []

    def add(kind, problem, row, code, **extra):
        body = case_body(row, 'hint' if kind == 'hint' else 'analyze', code, extra.pop('coaching'),
                         extra.pop('level', 1), extra.pop('submission', None))
        cases.append({'id': f"{kind}:{problem['slug']}:{extra.pop('tag')}", 'kind': kind, 'slug': problem['slug'],
                      'concepts': problem['concepts'], **extra, 'body': body})

    with concurrent.futures.ProcessPoolExecutor(min(4, os.cpu_count() or 1)) as pool:
        checked = dict(zip([p['slug'] for p in PROBLEMS],
                           pool.map(verify_at, range(len(PROBLEMS)), [rows[p['slug']] for p in PROBLEMS])))
    n_clean = n_slow = 0
    for i, problem in enumerate(PROBLEMS):
        row, v = rows[problem['slug']], checked[problem['slug']]
        for j, bug in enumerate(v['bugs']):
            add('bug', problem, row, bug['code'], tag=j, coaching=MODES[(2 * i + j) % 3], bug=bug['what'],
                category=bug['category'], failRate=bug['failRate'], submission=bug['submission'] if (i + j) % 2 == 0 else None)
        if problem['slug'] not in NOT_CLEAN:
            add('clean', problem, row, v['good'], tag=0, coaching=MODES[n_clean % 3])
            n_clean += 1
        if v['slow'] and problem['slug'] not in NOT_CLEARLY_SLOW:
            add('slow', problem, row, v['slow'], tag=0, coaching=MODES[n_slow % 3], complexity=problem['slow'][0])
            n_slow += 1

    # Hints: spread the four code states evenly. Only problems with a slow version can supply
    # the "slow" state, so those are picked first.
    with_slow = [p['slug'] for p in PROBLEMS if p['slow']]
    slow_state = set(with_slow[::3][:15])
    others = itertools.cycle(('empty', 'partial', 'buggy'))
    state = {p['slug']: 'slow' if p['slug'] in slow_state else next(others) for p in PROBLEMS}
    for i, problem in enumerate(PROBLEMS):
        row, st = rows[problem['slug']], state[problem['slug']]
        v = checked[problem['slug']]
        bug = v['bugs'][i % 2]
        code = {'empty': v['snippet'], 'partial': partial(v['snippet'], problem['body']), 'buggy': bug['code'],
                'slow': v['slow']}[st]
        for coaching, level in [(m, l) for m in ('learn', 'practice') for l in (1, 2, 3)] + [('interview', 1)]:
            add('hint', problem, row, code, tag=f'{coaching}{level}', coaching=coaching, level=level, state=st,
                bug=bug['what'] if st == 'buggy' else None, solution=v['good'])
    return cases


def held_out():
    slugs = {p['slug'] for p in PROBLEMS}
    return sorted(slugs | {v for p in PROBLEMS for v in p['variants']})


if __name__ == '__main__':
    cases = build()
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, 'w', encoding='utf-8', newline='\n') as f:
        for c in cases:
            f.write(json.dumps(c, ensure_ascii=False) + '\n')
    with open(HELD_OUT, 'w', encoding='utf-8', newline='\n') as f:
        json.dump(held_out(), f, indent=1)
    print(collections.Counter(c['kind'] for c in cases))
    print('hint states', collections.Counter(c['state'] for c in cases if c['kind'] == 'hint'))
    print('bug cases with a failed submission', sum(bool(c['body']['submissionResult']) for c in cases if c['kind'] == 'bug'))
    print('kept out of training:', len(held_out()), 'problems')
