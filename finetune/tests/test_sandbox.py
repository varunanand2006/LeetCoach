"""The container: isolation against hostile code, and correct verdicts on code with known answers.

Needs Docker running. Run from anywhere:  python finetune/tests/test_sandbox.py
"""
import collections, concurrent.futures, os, random, sys, time

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [HERE, os.path.join(HERE, 'sandbox'), os.path.join(os.path.dirname(HERE), 'backend')]
import build_cases as B
import mutate as M
import splits
from exponents import restore_constraint
from sandbox import run_jobs

results = []


def check(name, got, want=True):
    ok = got == want
    results.append(ok)
    print(f"{'PASS' if ok else 'FAIL'}  {name}" + ('' if ok else f"\n        got={got!r} want={want!r}"))


STARTER = 'class Solution:\n    def f(self, n: int) -> int:\n        '
GEN = 'def generate(rng):\n    return [rng.randint(1, 500)]'


def job(slug, body, **kw):
    indent = lambda b: STARTER + b.replace('\n', '\n        ')
    kw = {k: indent(v) if k in ('slow', 'wrong') else [indent(x) for x in v] if k == 'bugs' else v for k, v in kw.items()}
    return {'slug': slug, 'snippet': STARTER, 'good': indent(body), 'generator': GEN, 'examples': [[[1], 2], [[5], 6]],
            'constraints': ['1 <= n <= 500'], **kw}


def probe(expr):
    """A solution that answers correctly only if the hostile thing worked."""
    return f'try:\n    {expr}\nexcept BaseException:\n    return -1\nreturn n + 1'


BLOCKED = {
    'network': "import socket; socket.create_connection(('1.1.1.1', 53), 2)",
    'dns': "import socket; socket.gethostbyname('example.com')",
    'write to the app folder': "open('/app/x', 'w')",
    'overwrite the runner': "open('/app/runcode.py', 'w')",
    'write to the root disk': "open('/x', 'w')",
    'become root': 'import os; os.setuid(0)',
    'read the training data': "open('/app/data/eval_cases.jsonl')",
    'see the Windows disk': "import os; os.listdir('/mnt/c')",
    'use the docker socket': "import os; os.stat('/var/run/docker.sock')",
}
SURVIVES = {
    'hang': ('while True: pass', None),
    'hang inside C code': ('return len(str(7 ** (10 ** 9)))', None),
    'eat memory': ('x = [0] * 10 ** 10\nreturn n + 1', None),
    'kill its process': ('import os\nos._exit(0)', None),
    'exit': ('raise SystemExit', None),
    'forge a result': ('print(\'{"ok": true}\')\nimport os\nos.write(1, b\'{"ok": true}\')\nreturn 0', None),
}
jobs = [job(k, probe(v)) for k, v in BLOCKED.items()] + [job(k, v[0]) for k, v in SURVIVES.items()]
jobs += [
    job('fine', 'return n + 1', slow='total = 1\nfor _ in range(n):\n    total += 1\nreturn total',
        bugs=['return n + 1 if n < 400 else 0', 'return 1 + n', 'return n +'], wrong='return n * 2'),
    job('disagree', 'return n + 1', slow='return n + 1 if n < 100 else 0'),
    job('wrong example', 'return n + 2'),
    job('bad generator', 'return n + 1', generator='def generate(rng):\n    return [rng.randint(501, 900)]'),
    job('crashing generator', 'return n + 1', generator='def generate(rng):\n    return [1 / 0]'),
    job('constant generator', 'return n + 1', generator='def generate(rng):\n    return [3]'),
]
start = time.time()
pool = concurrent.futures.ThreadPoolExecutor(2)
hostile = pool.submit(run_jobs, jobs, seconds=8)
# The 60 eval problems have known answers, so they check the container against build_cases.py.
rows, jobs, planted = splits.load_rows(), [], {}
for p in B.PROBLEMS:
    row = rows[p['slug']]
    snippet = row['code_snippets']['python3']
    rng = random.Random(p['slug'])
    good = B.full_code(snippet, p['body'])
    ms = M.mutants(good)
    planted[p['slug']] = ms
    known = [B.full_code(snippet, p['body'].replace(old, new)) for _, old, new, _ in p['bugs']]
    jobs.append({'slug': p['slug'], 'snippet': snippet, 'good': good, 'inplace': p['inplace'],
                 'slow': B.full_code(snippet, p['slow'][1]) if p['slow'] else None,
                 'anyOrder': p['norm'] is not None and p['norm'] is not len,
                 'examples': B.parse_examples(row, B.signature(snippet)), 'inputs': [p['gen'](rng) for _ in range(150)],
                 'constraints': [restore_constraint(c) for c in row['constraints']],
                 'bugs': known + [m['code'] for m in ms]})
out = run_jobs(jobs)
got = {r['slug']: r for r in hostile.result()}
print(f'(both containers finished in {time.time() - start:.0f}s)')
for name in BLOCKED:
    check(f'blocked: {name}', (got[name]['ok'], 'gave (\'ok\', -1)' in got[name].get('detail', '')), (False, True))
for name in SURVIVES:
    check(f'contained: {name}', got[name]['ok'], False)
fine = got['fine']
check('still works after all that', fine['ok'])
check('real bug caught, with its failing input', fine['bugs'][0]['submission']['status'], 'Wrong Answer')
check('harmless edit and syntax error are not bugs', fine['bugs'][1:], [None, None])
check('wrong approach caught', bool(fine['wrong']))
check('reasons', [got[k]['why'] for k in ('disagree', 'wrong example', 'bad generator', 'crashing generator', 'constant generator')],
      ['the two solutions disagree', 'good solution fails an example', 'too few different valid inputs',
       'input generator crashed', 'too few different valid inputs'])

# Two different shortest windows can both be right, which plain comparison can't know.
check('all 60 known solutions accepted', [(r['slug'], r['why'], r['detail']) for r in out
                                         if not r['ok'] and r['slug'] != 'minimum-window-substring'], [])
check('all known bugs caught', [r['slug'] for r in out if r['ok'] and not all(r['bugs'][:2])], [])
used, kept, real, total = collections.Counter(), 0, 0, 0
for r in out:
    if r['ok']:
        verdicts = r['bugs'][2:]
        total += len(verdicts)
        real += sum(map(bool, verdicts))
        kept += len(M.choose(planted[r['slug']], verdicts, 2, used))
print(f'(bug maker: {total} edits, {real} real bugs, {total - real} harmless; picked {kept}: {dict(used)})')
check('some edits are harmless and thrown away', 0 < real < total)
check('at least one automatic bug for most problems', kept >= 100)

print(f"\n{sum(results)}/{len(results)} passed")
sys.exit(0 if all(results) else 1)
