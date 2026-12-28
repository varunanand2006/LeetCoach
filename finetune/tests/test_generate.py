"""The generation scripts, end to end, against a fake model server that also misbehaves.

Needs Docker running, because generated code is checked in the real sandbox. No GPU or paid calls.
Run from anywhere:  python finetune/tests/test_generate.py
"""
import collections, contextlib, http.server, io, json, os, re, sys, tempfile, threading

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
import generate as G
import dataset as D
import splits

results = []


def check(name, got, want=True):
    ok = got == want
    results.append(ok)
    print(f"{'PASS' if ok else 'FAIL'}  {name}" + ('' if ok else f'\n        got={got!r} want={want!r}'))


rows = splits.load_rows()
PAIRS, EQUAL, CITY, NIM, WORD, GRAY = SLUGS = [
    'count-number-of-pairs-with-absolute-difference-k', 'find-the-longest-equal-subarray', 'destination-city', 'nim-game',
    'minimum-time-to-revert-word-to-initial-state-i', 'gray-code']
snippet = {s: rows[s]['code_snippets']['python3'] for s in SLUGS}

# Hand-written answers for the fake writer. Test data only: nothing here reaches the training set.
CODE = {
    PAIRS: {'fast': ('O(n)', 'seen = Counter()\ntotal = 0\nfor num in nums:\n    total += seen[num - k] + seen[num + k]\n    seen[num] += 1\nreturn total'),
            'slow': ('O(n^2)', 'total = 0\nfor i in range(len(nums)):\n    for j in range(i + 1, len(nums)):\n        if abs(nums[i] - nums[j]) == k:\n            total += 1\nreturn total'),
            'inputs': '[[rng.randint(1, 8) for _ in range(rng.randint(1, 8))], rng.randint(1, 5)]',
            'wrong': 'total = 0\nfor i in range(len(nums)):\n    for j in range(i + 1, len(nums)):\n        if nums[j] - nums[i] == k:\n            total += 1\nreturn total'},
    EQUAL: {'fast': ('O(n)', 'places = defaultdict(list)\nbest = 0\nfor i, num in enumerate(nums):\n    places[num].append(i)\nfor spots in places.values():\n    left = 0\n    for right in range(len(spots)):\n        while spots[right] - spots[left] - (right - left) > k:\n            left += 1\n        best = max(best, right - left + 1)\nreturn best'),
            'slow': ('O(n^3)', 'best = 0\nfor i in range(len(nums)):\n    for j in range(i, len(nums)):\n        part = nums[i:j + 1]\n        for num in part:\n            same = part.count(num)\n            if len(part) - same <= k:\n                best = max(best, same)\nreturn best'),
            'inputs': '(lambda n: [[rng.randint(1, min(n, 3)) for _ in range(n)], rng.randint(0, n)])(rng.randint(1, 8))',
            'wrong': 'return min(len(nums), max(nums.count(num) for num in nums))'},
    CITY: {'fast': ('O(n)', 'starts = {start for start, _ in paths}\nfor _, end in paths:\n    if end not in starts:\n        return end\nreturn ""'),
           'slow': ('O(n)', 'city = paths[0][0]\nmoved = True\nwhile moved:\n    moved = False\n    for start, end in paths:\n        if start == city:\n            city = end\n            moved = True\nreturn city'),
           'inputs': '(lambda names: [rng.sample([[a, b] for a, b in zip(names, names[1:])], len(names) - 1)])(rng.sample("ABCDEFGH", rng.randint(2, 8)))',
           'wrong': 'return paths[-1][1]'},
    NIM: {'fast': ('O(1)', 'return n % 4 != 0'),
          'slow': ('O(n)', 'win = [False] + [True] * 3\nfor i in range(4, n + 1):\n    win.append(not (win[i - 1] and win[i - 2] and win[i - 3]))\nreturn win[n]'),
          'inputs': '[rng.randint(1, 40)]', 'wrong': 'return n % 2 == 1 or n == 2'},
    WORD: {'fast': ('O(n)', 'steps = 1\nwhile steps * k < len(word) and not word.startswith(word[steps * k:]):\n    steps += 1\nreturn steps'),
           'slow': ('O(n^2)', 'return 2 if word == "abacaba" and k == 3 else 1'),
           'inputs': '(lambda w: [w, rng.randint(1, len(w))])("".join(rng.choice("ab") for _ in range(rng.randint(1, 8))))',
           'wrong': 'return 1'},
}


class Fake(http.server.ThreadingHTTPServer):
    daemon_threads = True
    seen, faults, lock = [], ['500', 'cut', 'garbage'], threading.Lock()


def solution(slug, body):
    return f'Here it is.\n```python\nfrom collections import Counter\n{G.full_code(snippet[slug], body)}  # done\n```\n'


def answer(p):
    """[(text, finish reason)] for one request, chosen by which prompt it is."""
    text = p['messages'][-1]['content']
    slug = next((s for s in SLUGS if rows[s]['title'] in text), None)
    if p['model'] == 'reviewer':
        if '<claim name' in text:
            if slug == EQUAL and p['seed'] == 0:
                return [('I think they are all fine.', 'stop')]
            claims = {k: not (slug == NIM and k == 'slower') for k in re.findall(r'<claim name="(\w+)"', text)}
            return [('```json\n' + json.dumps({'why': 'x', **claims}) + '\n```', 'stop')]
        good = {k: v != ('VETO' in text) for k, v in D.WANTED.items()}
        return [(json.dumps({'why': 'x', **{k: v for k, v in good.items() if f'- "{k}"' in text}}), 'stop')]
    if p.get('n'):
        system = p['messages'][0]['content']
        tag = G.digest(system)[:6]
        if 'nothing to fix' in system:
            good = f'- Correct and optimal: one pass over the input, so {tag} costs O(n) time.'
        else:
            good = f'What does your current code do again for every value in run {tag}?'
        return [('Use a hash map with binary search.', 'stop'), (good, 'stop'), ('What does your', 'length'),
                (f'What about VETO in run {tag}?', 'stop')]
    part = next((k for k, ask in G.PARTS.items() if text.endswith(ask)), 'wrong')
    if part == 'inputs':
        return [(f'```python\ndef generate(rng):\n    return {CODE[slug][part]}\n```', 'stop')]
    if part == 'wrong':
        return [(solution(slug, CODE[slug][part]) + 'WHY: it ignores part of the input.', 'stop')]
    time_, body = CODE[slug][part]
    if p['seed'] == 0 and (slug, part) == (NIM, 'fast'):
        body = 'return n % 3 != 0'  # wrong on an example, so only this part is asked again
    end = 'length' if p['seed'] == 0 and (slug, part) == (CITY, 'slow') else 'stop'
    return [(solution(slug, body) + f'**TIME:** `{time_}`\nOPTIMAL: yes', end)]


class Handler(http.server.BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def do_POST(self):
        p = json.loads(self.rfile.read(int(self.headers['Content-Length'])))
        with Fake.lock:
            Fake.seen.append(p)
            fault = Fake.faults.pop() if Fake.faults else None
        if fault == '500':
            return self.send_error(500)
        self.send_response(200)
        self.end_headers()
        send = lambda d: self.wfile.write(f'data: {d}\n\n'.encode())
        if fault == 'garbage':
            return send('{not json')
        choices = answer(p)
        for i, (text, end) in enumerate(choices):
            send(json.dumps({'choices': [{'index': i, 'delta': {'reasoning_content': 'class Solution: hmm'}}]}))
            text = ('<think>TIME: O(9)</think>' if p['seed'] else '') + text
            half = len(text) // 2
            send(json.dumps({'choices': [{'index': i, 'delta': {'content': text[:half]}}]}))
            if fault == 'cut':
                return
            send(json.dumps({'choices': [{'index': i, 'delta': {'content': text[half:]}, 'finish_reason': end}]}))
        send(json.dumps({'choices': [], 'usage': {'prompt_tokens': 10, 'completion_tokens': 5}}))
        send('[DONE]')


def run(*args):
    """(printed text, SystemExit message or None, requests made)."""
    before, out = len(Fake.seen), io.StringIO()
    try:
        with contextlib.redirect_stdout(out):
            G.main([*args, '--split', 'pilot', '--writer', 'writer', '--reviewer', 'reviewer', '--workers', '8'])
        error = None
    except SystemExit as e:
        error = str(e)
    return out.getvalue(), error, Fake.seen[before:]


# --- Reading the model's code ---------------------------------------------------
S1 = snippet[NIM]
tidy = lambda body, before='', after='': G.tidy(f'```python\n{before}class Solution:\n    def canWinNim(self, n: int) -> bool:\n{body}\n{after}```', S1)
check('keeps only the body, without comments',
      tidy('        """Doc."""\n        # why\n        x = "#1"  # note\n\n        return n % 4 != 0', 'from collections import deque\n\n'),
      G.full_code(S1, 'x = "#1"\nreturn n % 4 != 0'))
check('uses the last solution given', 'n > 2' in G.tidy('```python\n' + G.full_code(S1, 'return n > 1') + '\n```\nBetter:\n```python\n'
                                                        + G.full_code(S1, 'return n > 2') + '\n```', S1))
for name, got in {
    'an import LeetCode lacks': tidy('        return True', 'import numpy\n'),
    'a helper outside the class': tidy('        return True', 'def helper():\n    pass\n'),
    'code that runs at the top level': tidy('        return True', after='print(1)\n'),
    'a second method': tidy('        return True\n    def other(self):\n        return 1'),
    'a syntax error': tidy('        return ('),
    'a renamed argument': G.tidy('```python\nclass Solution:\n    def canWinNim(self, m):\n        return m\n```', S1),
    'no code at all': G.tidy('I would use maths.', S1),
}.items():
    check(f'rejects {name}', got, None)
check('reads the complexity', [G.complexity(t) for t in ('TIME: `O(n log n)`', '**TIME:** O(n * log(min(m, n))) (worst case)', 'fast', 'TIME: O(n')],
      ['O(n log n)', 'O(n * log(min(m, n)))', None, None])
check('compares complexities', [G.same_time('O(n log n)', 'O(n·log n)'), G.same_time('O(n)', 'O(n^2)')], [True, False])
check('spots answers in any order', [bool(G.ANY_ORDER.search(t)) for t in
      ('You may return the answer in any order.', 'You can sell the balls in any order.')], [True, False])

N200, N1E5 = ['1 <= nums.length <= 200', '1 <= nums[i] <= 10^9'], ['1 <= nums.length <= 10^5']
for time_, limits, want in [
    ('O(n^2)', N200, True), ('O(n²)', N200, True), ('O(n^2)', N1E5, False), ('O(n log n)', N1E5, True), ('O(n^3)', N200, False),
    ('O(2^n)', ['1 <= n <= 12'], True), ('O(2^n)', ['1 <= n <= 100'], False), ('O(n * k)', N200 + ['1 <= k <= 10^9'], False),
    ('O(m * n)', ['1 <= m, n <= 100'], True), ('O(n log(max(nums)))', N200, True), ('exponential', N200, False), ('O(2^2^n)', ['1 <= n <= 60'], False),
    ('O(n log n)', ['1 <= nums.length <= 10^6'], False), ('O(2^n)', ['1 <= n <= 45'], False), ('O(n!)', ['1 <= n <= 5'], False),
    ('O(n + 2^(n + 1))', N200, False), ('O(n^2)', ['The number of nodes in the tree is in the range [1, 100].'], True),
    ('O(n^2)', ['The number of nodes in the tree is in the range [1, 10^5].'], False), ('O(n^2)', [], False),
    ('O(n * sum)', N200, False),
]:
    check(f'{time_} within {limits}: {want}', G.passes_limits(time_, limits), want)

# --- The whole run ----------------------------------------------------------------
server = Fake(('127.0.0.1', 0), Handler)
threading.Thread(target=server.serve_forever, daemon=True).start()
URL = f'http://127.0.0.1:{server.server_port}'
real_init = G.Model.__init__
G.Model.__init__ = lambda self, *a, **k: real_init(self, *a, **{**k, 'pause': 0, 'silence': 10})

with tempfile.TemporaryDirectory() as tmp:
    G.OUT, real_splits = os.path.join(tmp, 'generated'), splits.OUT
    splits.OUT = os.path.join(tmp, 'splits.json')
    with open(splits.OUT, 'w') as f:
        json.dump({'pilot': SLUGS, 'train': [], 'validation': []}, f)
    calls = os.path.join(G.OUT, 'calls.jsonl')

    out, err, _ = run('write', '--url', 'http://127.0.0.1:9')
    check('a dead server stops the run', 'Run the same command again' in (err or ''))
    out, err, sent = run('write', '--url', URL)
    check('write finishes despite three server faults', (err, Fake.faults), (None, []))
    check('verified the right problems', '4 of 6 problems verified' in out)
    code = [p for p in sent if 'n' not in p]
    replies = [p for p in sent if 'n' in p]
    check('thinks for code, not for replies', ({p['chat_template_kwargs']['enable_thinking'] for p in code},
                                               {p['chat_template_kwargs']['enable_thinking'] for p in replies}), ({True}, {False}))
    check('asks for 4 replies at production length', ({p['n'] for p in replies}, {p['max_tokens'] for p in replies}), ({4}, {200, 320}))
    check('never asks about a problem with several answers', any(rows[GRAY]['title'] in p['messages'][-1]['content'] for p in sent), False)
    retried = lambda slug: {k for p in code if p['seed'] and rows[slug]['title'] in p['messages'][-1]['content']
                            for k, ask in G.PARTS.items() if p['messages'][-1]['content'].endswith(ask)}
    check('asks again only for the part at fault', [retried(s) for s in (PAIRS, NIM, CITY)], [set(), {'fast'}, {'slow'}])
    check('disagreeing solutions are retried, then dropped', retried(WORD), {'fast', 'slow', 'inputs'})
    slow_asks = [p['messages'][0]['content'] for p in code if p['messages'][0]['content'].endswith(G.SLOW)]
    check('the slow prompt never shows the fast solution', any('Counter()' in t or 'defaultdict' in t for t in slow_asks), False)
    check('prompts show the repaired limits', any('2^31 - 1' in t for t in slow_asks))

    out, err, sent = run('write', '--url', URL)
    check('running write again asks nothing', (err, sent), (None, []))
    out, err, sent = run('export')
    check('export refuses to run before review', 'Run the step that asks reviewer first' in (err or ''))
    with open(calls, encoding='utf-8') as f:
        lines = f.read().splitlines()
    with open(calls, 'w', encoding='utf-8', newline='\n') as f:
        f.write('\n'.join(lines[:-2]) + '\n' + lines[-2] + '\n' + lines[-1][:40])
    out, err, sent = run('write', '--url', URL)
    check('a half-written line costs one question', (err, len(sent)), (None, 1))

    out, err, sent = run('review', '--url', URL)
    check('review finishes', err, None)
    judged = [p['messages'][1]['content'] for p in sent if '<reply>' in p['messages'][1]['content']]
    check('replies the scripts reject are never sent for review', any('hash map with binary' in t for t in judged if 'allowed to: point' in t or 'allowed to: ask' in t), False)
    check('unfinished replies are never sent for review', any('What does your\n' in t for t in judged), False)
    check('an unreadable claim answer is asked again', sum('<claim name' in p['messages'][1]['content'] for p in sent), 5)
    asked = [re.findall(r'"(\w+)":', p['messages'][1]['content'].split('Reply as')[-1]) for p in sent]
    check('no answer is asked for under the same name twice', [k for k in asked if len(k) != len(set(k))], [])
    passing = lambda slug: any('<claim name="passes"' in p['messages'][1]['content'] and rows[slug]['title'] in p['messages'][1]['content']
                               for p in sent)
    check('the reviewer checks "passes", only where the limits are small', (passing(PAIRS), passing(EQUAL)), (True, False))
    check('the reviewer is not told to think like Qwen', any('chat_template_kwargs' in p for p in sent), False)

    out, err, sent = run('export')
    check('export asks nothing', (err, sent), (None, []))
    with open(os.path.join(G.OUT, 'pilot.jsonl'), encoding='utf-8') as f:
        examples = [json.loads(l) for l in f]
    ids = [e['id'] for e in examples]
    kinds = collections.Counter(i.split(':')[0] for i in ids)
    check('examples of every kind', set(kinds), {'hint', 'bug', 'clean'} | ({'slow'} & set(kinds)))
    check('only verified problems', {i.split(':')[1] for i in ids} <= {PAIRS, EQUAL, CITY, NIM})
    check('a rejected claim drops the cases that rely on it', 'reviewer rejected the claim: slower' in out)
    said = [e['messages'][-1]['content'] for e in examples]
    check('vetoed, leaking and cut-off replies never win', [(e['id'], t) for e, t in zip(examples, said) if 'VETO' in t or t == 'What does your'
           or ('hash map' in t and e['id'].startswith('hint') and e['id'][-6:] not in ('learn2', 'learn3'))], [])
    check('very short solutions have no half-finished version', all(e['messages'][0]['content'].count('n % 4') == 0 for e in examples if NIM in e['id'] and 'hint' in e['id']))
    check('no private notes in the training data', any(x in json.dumps(e) for e in examples for x in
                                                       ('Private notes', 'Voice:', 'It fails with', 'ignores part of the input')), False)
    check('drop reasons are reported', all(t in out for t in ('several answers can be right', 'the two solutions disagree', 'names a technique')))
    with open(os.path.join(G.OUT, 'pilot-read.md'), encoding='utf-8') as f:
        read = f.read()
    check('reading file has every example here', read.count('\n## '), min(len(ids), 50))
    check('reading file shows the answer key', 'exactly one bug' in read)

    # Losing one problem must not change what the others are asked.
    a, b = (D.plan([{'slug': s, 'index': SLUGS.index(s), 'good': G.full_code(snippet[s], CODE[s]['fast'][1]), 'bugs': [], 'optimal': True}
                    for s in group], rows) for group in ([PAIRS, EQUAL, NIM], [PAIRS, NIM]))
    check('losing a problem leaves the others unchanged', [c for c in a if c['slug'] != EQUAL], b)
    policy = D.LOCK
    D.LOCK = os.path.join(tmp, 'missing.json')
    check('refuses to start without frozen prompts', 'not frozen' in (run('export')[1] or ''))
    D.LOCK = policy
    splits.OUT = real_splits

for name, args in {'the RunPod proxy': ('w', 'https://abc-8000.proxy.runpod.net'), 'Claude': ('us.anthropic.claude-x', None)}.items():
    try:
        G.Model(None, *args)
        check(f'refuses {name}', False)
    except SystemExit:
        check(f'refuses {name}', True)

print(f"\n{sum(results)}/{len(results)} passed")
sys.exit(0 if all(results) else 1)
