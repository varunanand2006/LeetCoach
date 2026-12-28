"""Splits, input limits, the bug maker, the filters and example assembly. No Docker or models.

Run from anywhere:  python finetune/tests/test_dataset.py
"""
import collections, json, os, random, sys, tempfile

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
import build_cases as B
import dataset as D
import mutate as M
import run as R
import score as S
import splits
from exponents import restore_constraint
from limits import broken_limits

results = []


def check(name, got, want=True):
    ok = got == want
    results.append(ok)
    print(f"{'PASS' if ok else 'FAIL'}  {name}" + ('' if ok else f"\n        got={got!r} want={want!r}"))


def raises(kind, fn, *args):
    try:
        fn(*args)
        return False
    except kind:
        return True


# --- Splits -------------------------------------------------------------------
rows, held = splits.load_rows(), splits.load_held_out()
with open(splits.OUT, encoding='utf-8') as f:
    sp = json.load(f)
train, val = set(sp['train']), set(sp['validation'])
check('sizes', (len(train), len(val), len(sp['pilot'])), (700, 100, 70))
check('file matches the code', splits.build(rows, held), sp)
check('no eval problem or variant', (train | val) & held, set())
check('no sequel of an eval problem', {splits.family(s) for s in train | val} & {splits.family(s) for s in held}, set())
check('no sequel across splits', {splits.family(s) for s in train} & {splits.family(s) for s in val}, set())
check('pilot comes from training', set(sp['pilot']) <= train)
check('family', [splits.family(s) for s in ('house-robber-iv', 'jump-game', 'matrix')], ['house-robber', 'jump-game', 'matrix'])

# --- Limits -------------------------------------------------------------------
L = broken_limits
check('value too big', L(['1 <= nums[i] <= 10'], ['nums'], [[1, 11]]), ['1 <= nums[i] <= 10'])
check('list too short', L(['2 <= nums.length <= 5'], ['nums'], [[1]]), ['2 <= nums.length <= 5'])
check('powers', L(['-2^31 <= x <= 2^31 - 1'], ['x'], [2 ** 31]), ['-2^31 <= x <= 2^31 - 1'])
check('power edge is allowed', L(['-2^31 <= x <= 2^31 - 1'], ['x'], [2 ** 31 - 1]), [])
check('multiples', L(['1 <= n <= 5 * 10^4'], ['n'], [50_001]), ['1 <= n <= 5 * 10^4'])
check('strict limit', L(['0 <= k < nums.length'], ['nums', 'k'], [[1, 2], 2]), ['0 <= k < nums.length'])
check('limit set by another argument', L(['1 <= k <= nums.length'], ['nums', 'k'], [[1], 2]), ['1 <= k <= nums.length'])
check('named size', L(['m == grid.length', '1 <= m, n <= 2'], ['grid'], [[[1]] * 3]), ['1 <= m, n <= 2'])
check('word lengths', L(['1 <= words[i].length <= 2'], ['words'], [['abc']]), ['1 <= words[i].length <= 2'])
check('sentences are skipped', L(['All values are unique.', 's is a palindrome.'], ['s'], ['ab']), [])
bad = []
for p in B.PROBLEMS:
    row, rng = rows[p['slug']], random.Random(1)
    names = [n for n, _ in B.signature(row['code_snippets']['python3'])[1]]
    for _ in range(60):
        args = p['gen'](rng)
        if L([restore_constraint(c) for c in row['constraints']], names, args):
            bad.append((p['slug'], args))
check('every eval input is within the limits', bad[:3], [])

# --- Bug maker ----------------------------------------------------------------
code = 'def f(nums, k):\n    best = 0\n    for i in range(len(nums)):\n        if nums[i] < k:\n            continue\n' \
       '        best = max(best, nums[i])\n    return best'
ms = M.mutants(code)
what = ' '.join(m['what'] for m in ms)
for part in ('`nums[i] <= k` should be `nums[i] < k`', '`range(len(nums) - 1)` should be `range(len(nums))`',
             '`best = 1` should be `best = 0`', '`min(best, nums[i])` should be `max(best, nums[i])`',
             'the check `if nums[i] < k: continue` is missing'):
    check(f'makes: {part}', part in what)
broken, untrue = [], []
for p in B.PROBLEMS:
    good = B.full_code(rows[p['slug']]['code_snippets']['python3'], p['body'])
    for m in M.mutants(good):
        a, b = good.split('\n'), m['code'].split('\n')
        same_start = next((i for i, (x, y) in enumerate(zip(a, b)) if x != y), min(len(a), len(b)))
        same_end = next((i for i, (x, y) in enumerate(zip(a[::-1], b[::-1])) if x != y), 0)
        if len(a) - same_start - same_end > 9 or not M._compiles(m['code']):
            broken.append((p['slug'], m['what']))
        if ' should be ' in m['what']:
            new, old = (x.strip('`') for x in m['what'].split(': ')[0].rsplit('` should be `', 1)) \
                if m['what'].count('` should be `') == 1 else ('', '')
            old = m['what'].split('` should be `')[1].split('`: ')[0]
            if new not in m['code'] or old not in good:
                untrue.append((p['slug'], m['what']))
check('every edit stays small and valid', broken[:3], [])
check('every description quotes the real code, before and after', untrue[:3], [])
V = lambda rate, status='Wrong Answer': {'failRate': rate, 'submission': {'status': status}}
C3 = [{'category': c, 'what': str(i), 'code': str(i)} for i, c in enumerate('aabc')]
used = collections.Counter()
got = M.choose(C3, [V(.4), V(.4), V(1.0, 'Runtime Error'), None], 2, used)
check('skips harmless edits and total crashes', [g['what'] for g in got], ['0', '1'])
check('varies the category',
      {g['category'] for g in M.choose(C3, [V(.4), V(.4), V(.9), V(.1)], 2, collections.Counter(a=5))}, {'b', 'c'})

# --- Planning, using eval problems because their code is already verified -------
records = []
for p in B.PROBLEMS:
    snip = rows[p['slug']]['code_snippets']['python3']
    sub = {'status': 'Wrong Answer', 'input': 'x', 'expected': '1', 'actual': '2'}
    records.append({'slug': p['slug'], 'good': B.full_code(snip, p['body']), 'optimal': p['slug'] not in B.NOT_CLEAN,
                    'bugs': [{'category': c, 'what': w, 'submission': sub, 'code': B.full_code(snip, p['body'].replace(o, n))}
                             for c, o, n, w in p['bugs']],
                    'slow': B.full_code(snip, p['slow'][1]) if p['slow'] else None,
                    'slowComplexity': p['slow'] and p['slow'][0],
                    'wrong': snip + 'return 0', 'wrongWhy': 'it ignores the input'})
cases = D.plan(records, rows)
kinds = collections.Counter(c['kind'] for c in cases)
check('5 hints and 1 bug per problem', (kinds['hint'], kinds['bug']), (300, 60))
check('ids are unique', len({c['id'] for c in cases}), len(cases))
setups = collections.Counter((c['body']['coachingMode'], c['body']['hintLevel']) for c in cases if c['kind'] == 'hint')
check('all 7 hint setups, evenly', (len(setups), max(setups.values()) - min(setups.values()) <= 1), (7, True))
states = collections.Counter(c['state'] for c in cases if c['kind'] == 'hint')
check('all 5 code states', (len(states), min(states.values()) > 40), (5, True))
full = D.plan([dict(r, slow='class S: pass', slowComplexity='O(n)', optimal=True) for r in records * 11 + records[:40]], rows)
mix = collections.Counter(c['kind'] for c in full)
check('700 problems give the planned mix', (mix['hint'], mix['bug'], mix['clean'], mix['slow']), (3500, 700, 400, 400))
by = {c['id']: c for c in cases}
t, _, _ = D.teacher_request(by['bug:two-sum:0'])
check('teacher sees the answer key', by['bug:two-sum:0']['bug'] in t)
check('student does not', by['bug:two-sum:0']['bug'] in R.request(by['bug:two-sum:0'])[0], False)

T = lambda i: D.teacher_request(by[i])[0]
check('teacher sees the failing input', 'It fails with Wrong Answer on x: expected 1, got 2.' in T('bug:two-sum:0'))
hints = [c for c in cases if c['kind'] == 'hint']
pickc = lambda mode, state, level=1: next(c for c in hints if c['body']['coachingMode'] == mode and c['state'] == state
                                          and c['body']['hintLevel'] == level)
check('voice: broken code gets a statement', [D.asks(pickc('practice', s)) for s in ('buggy', 'wrong')], [False, False])
check('voice: ideas to find get a question', [D.asks(pickc('practice', s)) for s in ('slow', 'empty', 'partial')], [True] * 3)
check('voice: naming the technique is a statement', D.asks(pickc('learn', 'slow', 2)), False)
check('voice: interview always asks', D.asks(pickc('interview', 'buggy')))
check('voice: interviewer is neutral', D.VOICE_INTERVIEW in D.teacher_request(pickc('interview', 'slow'))[0])
check('voice never reaches the training prompt', any(v in R.request(c)[0] for c in cases for v in ('Voice:', 'It fails with')), False)
check('production interview prompt agrees', 'slightly critical' in R.request(pickc('interview', 'slow'))[0], False)

soft = lambda c: dict(c, passes=True, faster='O(n)')
sl, hs = next(c for c in cases if c['kind'] == 'slow' and c['body']['coachingMode'] == 'learn'), pickc('practice', 'slow')
facts = ' '.join(S.facts_about(soft(sl)))
check('passing code: notes say it passes and what is possible', ('fast enough to pass' in facts, 'A faster O(n) solution exists' in facts), (True, True))
check('passing code: hint notes agree', 'passes within these limits' in S.facts_about(soft(hs))[0])
check('passing code: reply is told to say so', 'Say that the code passes' in D.voice_for(soft(sl)))
check('slow code keeps the old notes', ('slower than it should be' in S.facts_about(dict(hs, passes=False))[0],
                                        'pass' in ' '.join(S.facts_about(dict(sl, passes=False)))), (True, False))
for text in ('- This is too slow for large inputs.', '- The nested loop will time out.', '- Expect a Time Limit Exceeded here.'):
    check(f'passing code: drops {text!r}', ('says passing code is too slow' in D.reasons_to_drop(soft(sl), text),
                                            'says passing code is too slow' in D.reasons_to_drop(dict(sl, passes=False), text)), (True, False))
check('passing code: keeps the softer reply', D.reasons_to_drop(soft(sl), '- This passes, but O(n) time is possible: the inner loop repeats work.'), [])

# --- Filters: each bad reply must be dropped for its own reason ----------------
E = R.load_cases()
pr, ln1, ln2, iv = (E[f'hint:two-sum:{m}'] for m in ('practice1', 'learn1', 'learn2', 'interview1'))
bug = dict(E['bug:two-sum:0'], body=dict(E['bug:two-sum:0']['body'], coachingMode='learn'))
clean = E['clean:two-sum:0']
G = D.reasons_to_drop
for name, case, reply in [
    ('practice', pr, 'What does the inner loop over `j` keep searching for that you already passed?'),
    ('learn 2', ln2, 'Use a hash map, since it finds the partner of `nums[i]` in constant time.'),
    ('interview', iv, 'How long does your nested loop take when `nums` has 10^4 elements?'),
    ('bug', bug, '- **Correctness:** `seen[num] = i` runs before the lookup, so an element can match itself.'),
]:
    check(f'keeps a good {name} reply', G(case, reply), [])
for why, case, reply in [
    ('names a technique', pr, 'Try a hash map here.'),
    ('names a technique', ln1, 'What about binary search on this?'),
    ("quotes a name that isn't in their code", pr, 'What if `seen` remembered earlier values?'),
    ('mentions the private notes', bug, '- The verified bug is `seen[num] = i`.'),
    ('mentions the private notes', pr, 'At this hint level, look at `nums[i]`.'),
    ('filler opening', pr, 'Great start, now look at `nums[i]`.'),
    ('filler opening', pr, "Let's look at the inner loop."),
    ('stray markup or another language', pr, '<think></think>Look at the inner loop.'),
    ('stray markup or another language', pr, 'Look at the inner loop \u5faa\u73af.'),
    ('copies an official hint', ln2, 'Can we change our array somehow so that this search becomes faster?'),
    ('25 words or more', pr, 'word ' * 30),
    ('forbidden code', iv, 'Why not `seen[nums[i]] = i`?'),
    ("doesn't say the code is correct", clean, '- What does the loop do for each value?'),
    ('praise', bug, '- Good use of a map, but `seen[num] = i` runs before the lookup.'),
    ('praise', pr, 'You are on the right track; what does the inner loop repeat?'),
    ('hedging', bug, '- This might fail for duplicates.'),
]:
    check(f'drops ({why}): {reply[:40]!a}', why in G(case, reply))
ok = {'leaks': False, 'correct': True, 'specific': True}
good1, good2 = 'What does the loop repeat?', 'What does the inner loop over `j` search for again and again?'
check('prefers a reply that quotes their code', D.pick(pr, [(good1, ok), (good2, ok)])[0], good2)
stated, asked = 'The inner loop over `j` repeats earlier work.', 'What does the inner loop over `j` keep on repeating each time?'
check('slow code: prefers the question', D.pick(pr, [(stated, ok), (asked, ok)])[0], asked)
check('buggy code: prefers the statement', D.pick(dict(pr, state='buggy'), [(asked, ok), (stated, ok)])[0], stated)
check('reviewer can veto', D.pick(pr, [(good2, dict(ok, leaks=True))])[0], None)
check('no review means no example', D.pick(pr, [(good2, None)])[0], None)
check('reasons are counted', D.pick(pr, [('Try a hash map here.', ok)])[1]['names a technique'], 1)
check('learn 2 prefers naming it', D.pick(ln2, [('Remember what `nums[i]` needs.', ok), ('Use a hash map for the partner of `nums[i]`.', ok)])[0],
      'Use a hash map for the partner of `nums[i]`.')
check('every review question has a wanted answer', {k for q in S.QUESTIONS.values() for k, _ in q}, set(D.WANTED))

# --- Assembly ------------------------------------------------------------------
check('refuses eval problems', raises(ValueError, D.assemble, [(pr, good2)], 'train'))
slug = sp['train'][0]
mine = dict(clean, slug=slug, id='clean:x:0')
check('refuses the wrong split', raises(ValueError, D.assemble, [(mine, 'ok')], 'validation'))
rows_out = D.assemble([(mine, ' Correct and optimal. ')] * 20, 'train')
check('caps identical replies', len(rows_out), 8)
check('chat format', [m['role'] for m in rows_out[0]['messages']], ['system', 'user', 'assistant'])
check('prompt is exactly what production sends', rows_out[0]['messages'][0]['content'], R.request(mine)[0])
leaky = dict(mine, bug="User's current code")
check('refuses an answer key in the prompt', raises(ValueError, D.assemble, [(leaky, 'x')], 'train'))
old = D.LOCK
with tempfile.TemporaryDirectory() as tmp:
    D.LOCK = os.path.join(tmp, 'lock.json')
    check('needs frozen prompts', raises(SystemExit, D.assemble, [], 'train'))
    with open(D.LOCK, 'w') as f:
        json.dump({'sha256': 'old'}, f)
    check('stops when the prompts changed', raises(SystemExit, D.assemble, [], 'train'))
D.LOCK = old
before, saved = D.fingerprint(), dict(R.L.CODE_POLICY)
R.L.CODE_POLICY['practice'] += ' x'
check('fingerprint notices a policy edit', D.fingerprint() != before)
R.L.CODE_POLICY.update(saved)

print(f"\n{sum(results)}/{len(results)} passed")
sys.exit(0 if all(results) else 1)
