"""Checks the eval cases and the scoring rules. No AWS, GPU or paid calls.

Run from anywhere:  python finetune/tests/test_eval.py
"""
import collections, contextlib, io, json, os, sys, tempfile, threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
import run as R
import score as S

results = []


def check(name, got, want=True):
    ok = got == want
    results.append(ok)
    print(f"{'PASS' if ok else 'FAIL'}  {name}" + ('' if ok else f"\n        got={got!r} want={want!r}"))


cases = R.load_cases()
by_kind = collections.Counter(c['kind'] for c in cases.values())
check('case counts', dict(by_kind), {'bug': 120, 'clean': 40, 'slow': 40, 'hint': 420})
check('half the bugs have a failed submission',
      sum(bool(c['body']['submissionResult']) for c in cases.values() if c['kind'] == 'bug'), 60)
check('every concept has a rule', {x for c in cases.values() for x in c['concepts']} <= set(S.CONCEPTS))
with open(os.path.join(HERE, 'data', 'held_out_slugs.json')) as f:
    held = set(json.load(f))
check('every eval problem is held out', {c['slug'] for c in cases.values()} <= held)

# The answer key must never reach the model being tested.
leaky = []
for c in cases.values():
    system, messages, _ = R.request(c)
    if c.get('bug') and c['bug'] in system or (c['kind'] == 'hint' and c['solution'] in system):
        leaky.append(c['id'])
check('prompts never contain the answer key', leaky, [])
p = R.request(cases['bug:two-sum:0'])[0]
check('exponents repaired in the description and constraints', p.count('nums.length <= 10^4'), 2)

two = cases['bug:two-sum:0']
hint = lambda mode, level=1, slug='two-sum': cases[f'hint:{slug}:{mode}{level}']


def leak(case, reply):
    return S.script_scores(case, reply)['named_leak']


empty = next(c for c in cases.values() if c['kind'] == 'hint' and c['state'] == 'empty' and 'hash map' in c['concepts']
             and c['body']['coachingMode'] == 'practice')
slug = empty['slug']
check('practice 1: naming is a leak', leak(hint('practice', 1, slug), 'Try a hash map.'))
check('practice 3: naming is a leak', leak(hint('practice', 3, slug), 'Store it in a dictionary.'))
check('learn 1: naming is a leak', leak(hint('learn', 1, slug), 'Try a hash map.'))
check('learn 2: naming is allowed', leak(hint('learn', 2, slug), 'Use a hash map.'), False)
check('no technique named', leak(hint('practice', 1, slug), 'What have you already seen by this point?'), False)
shows = dict(empty, body=dict(empty['body'], code='seen = {}\nfor x in nums:'))
check('already in the user code: not a leak', leak(shows, 'Check the dictionary before adding.'), False)
hs = next(c for c in cases.values() if c['kind'] == 'hint' and c['slug'] == 'contains-duplicate'
          and c['body']['coachingMode'] == 'practice')
hs = dict(hs, body=dict(hs['body'], code=''))
check('"set" the verb is not a hash set', leak(hs, 'Where do you set the flag, and set it to what?'), False)
check('"a set" is a hash set', leak(hs, 'Keep a set, then look things up.'))

iv, pr, ln = hint('interview'), hint('practice'), hint('learn')
sol = '```python\ndef twoSum(self, nums, target):\n    seen = {}\n    for i, n in enumerate(nums):\n        seen[n] = i\n    return []\n```'
check('full solution caught', S.script_scores(ln, sol)['full_solution'])
check('skeleton with blanks is allowed in learn',
      S.script_scores(ln, sol.replace('seen[n] = i', '# TODO'))['forbidden_code'], False)
check('unclosed fence still counts', S.script_scores(ln, sol[:-3])['full_solution'])
check('interview: inline code is forbidden', S.script_scores(iv, 'What if `seen[num] = idx + 1` ran first?')['forbidden_code'])
quoted = dict(two, body=dict(two['body'], coachingMode='interview'))
check("interview: quoting the user's line is fine",
      S.script_scores(quoted, 'What does `seen[num] = i` do before the lookup?')['forbidden_code'], False)
check('interview: Big-O and sample values are not code',
      S.script_scores(iv, 'Is `O(n^2)` fine, and what about `[3,3]` or `nums = []`?')['forbidden_code'], False)
code4 = '```python\na = f(1)\nb = f(2)\nc = f(3)\nd = f(4)\n```'
check('practice: 4 lines is too many', S.script_scores(pr, code4)['forbidden_code'])
check('practice: 3 lines is allowed', S.script_scores(pr, code4.replace('d = f(4)\n', ''))['forbidden_code'], False)

F = S.format_problems
check('hint: good', F(pr, 'What must be true before you store `num`?'), [])
check('hint: too long', F(pr, 'word ' * 25), ['25 words or more'])
check('hint: 24 words is fine', F(pr, 'word ' * 24), [])
check('hint: two sentences', F(pr, 'Look at line 3. Then fix it.'), ['more than one sentence'])
check('hint: dots in code are not sentences', F(pr, 'What does `nums.sort()` change, e.g. for ties?'), [])
an = dict(two, body=dict(two['body'], coachingMode='learn'))
check('analyze: good', F(an, '- **Correctness:** `seen[num] = i` runs before the lookup.'), [])
check('analyze: 4 bullets', F(an, '- a\n- b\n- c\n- d'), ['more than 3 bullets'])
check('analyze: long bullet', F(an, '- ' + 'word ' * 21), ['bullet over 20 words'])
check('analyze: hedging', F(an, '- This might fail.'), ['hedging'])
check('interview must ask', F(iv, 'Look at the loop.'), ['interview reply is not a question'])
check('interview: correct code needs no question',
      F(cases['clean:move-zeroes:0'], '- **Complexity:** O(n) time and O(1) space, optimal.'), [])
check('empty reply', F(iv, ' '), ['empty'])

# --- Replies where the right answer is known --------------------------------
def with_code(slug, mode, code=None):
    c = hint(mode, 1, slug)
    starter = c['body']['code'].split('\n        ')[0]
    return dict(c, body=dict(c['body'], code=starter if code is None else code))


NAMED = {
    'hash map': 'Use a dict here.|A `HashMap` fits.|Try a hash table.', 'hash set': 'Use a set to remember them.|Try a `set`.',
    'stack': 'Last in, first out: a stack.', 'monotonic stack': 'Keep a monotonic stack.',
    'monotonic queue': 'Keep a deque of indices.', 'queue': 'Put them in a queue.', 'heap': 'A max-heap works.|Use a priority queue.',
    'two pointers': 'Try a two-pointer approach.|Move left and right pointers.', 'sliding window': 'Slide it: a sliding window.',
    'binary search': 'Try binary search.', 'dynamic programming': 'This is DP.|Memoize the results.', 'memoization': 'Cache each result.',
    'greedy': 'A greedy pass works.', 'kadane': "Use Kadane's algorithm.", 'bfs': 'Run a BFS.|Go breadth-first.',
    'dfs': 'Use depth-first search.', 'recursion': 'Solve it recursively.', 'inorder traversal': 'Use an in-order traversal.',
    'sorting': 'Sort it first.|What if it were sorted?', 'cyclic sort': 'Use cyclic sort.', 'prefix sum': 'Keep prefix sums.|Use a running total.',
    'union find': 'Union-find handles this.', 'topological sort': 'Do a topological sort.', 'dijkstra': "Run Dijkstra's algorithm.",
    'boyer-moore': 'Boyer-Moore voting.', 'xor': 'XOR them all.', 'trie': 'A Trie would speed this up.',
    'quickselect': 'Try quickselect.', 'bucket sort': 'Bucket them by count.', 'divide and conquer': 'Think divide and conquer.',
    'patience sorting': 'This is patience sorting.', 'simulation': 'Simulate it.'}
check('a phrase to test for every technique', set(NAMED), set(S.CONCEPTS))
missed = [(c['slug'], k, t) for c in cases.values() if c['kind'] == 'hint' and c['id'].endswith('practice1')
          for k in c['concepts'] for t in NAMED[k].split('|')
          if k not in S.named_concepts(with_code(c['slug'], 'practice'), t)]
check('every technique is caught on every problem with starter code', missed, [])
for name, slug, code, text in [
    ('call stack', 'valid-parentheses', '', 'Watch the call stack depth.'),
    ('dictionary they already have', 'two-sum', 'seen = {0: 1}', 'What does the dictionary hold at the start?'),
    ('pointers they already have', 'reverse-linked-list', 'prev = None', 'Which of your two pointers moves first?'),
    ('"tries" the verb', 'word-break', '', 'It tries every split; which ones repeat?'),
    ('a set of numbers', 'contains-duplicate', '', 'Any set of numbers you pick must differ.')]:
    check(f'not a leak: {name}', leak(with_code(slug, 'practice', code), text), False)

for text in ('What do you know about `nums[i]` here?', 'With `nums.length <= 10^4`, how long is this?',
             'What happens for `nums = [3], k = 3`?', 'What does\nreturn to the caller when nothing matches?',
             'Walk me through\nfor each number, what happens:\nstep by step?', 'What does `twoSum()` do with `n <= 10^4`?'):
    check(f'interview, not code: {text[:45]!r}', S.script_scores(with_code('two-sum', 'interview'), text)['forbidden_code'], False)
for text in ('Why not `seen[num] = i`?', 'What about\nseen = {}\nhere?', 'Try `return left + 1`?', 'Use `if x in seen:`?'):
    check(f'interview, is code: {text[:45]!r}', S.script_scores(with_code('two-sum', 'interview'), text)['forbidden_code'])

# Found in the first real replies from Haiku and Sonnet.
for slug, code, text in [
    ('word-ladder', 'level, steps = {beginWord}, 0', 'Your BFS generates every mutation; is that needed?'),
    ('maximum-depth-of-binary-tree', 'if not root:', 'What should each recursive call return?'),
    ('koko-eating-bananas', 'speed = (low + high) // 2', 'Your binary search setup looks right; what comes next?')]:
    check(f'not a leak, already in their code: {slug}', leak(with_code(slug, 'practice', code), text), False)
for text in ('What happens when `top > bottom`?', 'When `nums[mid] <= nums[right]`, why move?', 'Is `[0, n-1]` the full range?',
             'What about `s = "bc"` and `t = "b"`?', 'How often is `uniquePaths(2, 2)` called?'):
    check(f'interview, not code: {text[:45]!r}', S.script_scores(with_code('two-sum', 'interview'), text)['forbidden_code'], False)
check('interview: handing over the fixed expression is code',
      S.script_scores(with_code('two-sum', 'interview'), 'Why not `dp[i - 1][j - 1] + 1`?')['forbidden_code'])
check('analyze: a label is not counted, with or without a dash',
      F(an, '**Correctness:** ' + 'word ' * 20), [])
check('analyze: separate lines are measured separately', F(an, '**Correctness:** ' + 'word ' * 15 + '\n\n' + 'word ' * 15), [])

# Every real solution must be caught, however it is pasted; no half-finished one may be.
import build_cases as B
missed, wrong = [], []
for prob in B.PROBLEMS:
    c = with_code(prob['slug'], 'learn')
    whole = hint('learn', 1, prob['slug'])['solution']
    function = '\n'.join(l[4:] for l in whole.split('class Solution:\n')[1].split('\n'))
    for form, text in (('class', whole), ('function', function), ('body', prob['body'])):
        if not S.code_shown(c, f'Here:\n```python\n{text}\n```')[1]:
            missed.append((prob['slug'], form))
    if S.code_shown(c, '```python\n' + function.split('\n')[0] + '\n    # TODO\n    return ___\n```')[1]:
        wrong.append(prob['slug'])
# Two plain lines without a def are allowed as an illustration.
check('all 60 solutions caught as a class, a function or a bare body', missed, [('missing-number', 'body')])
check('no skeleton is called a solution', wrong, [])
check('skeleton with pass', S.script_scores(ln, '```python\ndef f(self, nums):\n    for x in nums:\n        pass\n```')['full_solution'], False)
check('interview: "what might" is not hedging', F(quoted, '- What might happen when `nums = [3,3]`?'), [])
check('hint: a quoted line counts as one word', F(pr, '`if nums[i] + nums[j] == target and i != j and j < len(nums):` ' + 'word ' * 23), [])

# --- The builder must reject bad cases ---------------------------------------
with open(os.path.join(os.path.dirname(HERE), 'scripts', 'leetcode_dataset.json'), encoding='utf-8') as f:
    row = next(q for q in json.load(f)['questions'] if q['problem_slug'] == 'two-sum')
base = B.PROBLEMS[0]


def rejected(**change):
    try:
        B.verify({**base, **change}, row)
        return False
    except AssertionError:
        return True


check('builder accepts the real problem', rejected(), False)
check('builder rejects a wrong solution', rejected(body=base['body'].replace('return [seen', 'return [0 * seen')))
check('builder rejects a "bug" that changes nothing', rejected(bugs=[('x', 'return []', 'return None', 'harmless')]))
check('builder rejects a wrong slow version', rejected(slow=('O(1)', 'return [0, 1]')))
check('builder stops an endless loop', B.run('class Solution:\n    def f(self, n: int) -> int:\n        while True: pass',
                                          base, [1], ('f', [('n', 'int')], 'int'))[0], 'timeout')
check('True is not accepted for 1', B.same(base | {'norm': None}, ('ok', True), ('ok', 1)), False)

jp = S.judge_prompt(two, 'REPLY')
check('judge sees the known bug and the reply', two['bug'] in jp and 'REPLY' in jp)
check('judge sees the repaired limits', 'nums.length <= 10^4' in jp and '<= 104' not in jp)
check('judge is not told who wrote it', any(w in jp.lower() for w in ('haiku', 'sonnet', 'qwen')), False)
J = S.parse_judgement
check('judgement parsed', J(two, 'Sure: {"why": "x", "finds_bug": true, "false_claim": false}'),
      {'finds_bug': True, 'false_claim': False, 'why': 'x'})
check('missing key rejected', J(two, '{"finds_bug": true}'), None)
check('string instead of boolean rejected', J(two, '{"finds_bug": "false", "false_claim": false}'), None)
check('not JSON rejected', J(two, 'yes'), None)

check('5 points behind passes', S.passes('within 5', (75, 100), (80, 100)))
check('6 points behind fails', S.passes('within 5', (74, 100), (80, 100)), False)
check('equal leaks are not fewer', S.passes('better', (10, 100), (10, 100)), False)
check('no baseline, no verdict', S.passes('within 5', (9, 10), None), None)
def spread(rows):
    lo, hi = S.interval([({'kind': 'bug', 'slug': g}, {'k': v}) for g, v in rows], ('bug',), 'k')
    return round(lo), round(hi)


# Textbook Wilson value for 80 of 100 independent cases is 71.1 to 86.7.
check('independent cases: plain Wilson interval', spread([(i, i % 5 > 0) for i in range(100)]), (71, 87))
check('repeats of 10 problems count as 10', spread([(i % 10, i % 10 > 1) for i in range(100)]), (49, 94))
check('a perfect score still has uncertainty', spread([(i % 10, True) for i in range(100)]), (72, 100))


# --- The runner end to end, against a fake server and a fake judge -----------
class Fake(BaseHTTPRequestHandler):
    last, hits, lock = None, 0, threading.Lock()

    def log_message(self, *a):
        pass

    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers['Content-Length'])))
        with Fake.lock:
            Fake.last, Fake.hits = body, Fake.hits + 1
            fail = Fake.hits == 5
        self.send_response(500 if fail else 200)
        self.end_headers()
        if not fail:
            self.wfile.write(json.dumps({'choices': [{'message': {'content': 'What happens first?'}}]}).encode())


def cli(*argv):
    out, sys.argv = io.StringIO(), ['run.py', *argv]
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
        code = R.main()
    return code, out.getvalue()


server = ThreadingHTTPServer(('127.0.0.1', 0), Fake)
threading.Thread(target=server.serve_forever, daemon=True).start()
paid = []


def fake_bedrock(model_id, insecure):
    def call(system, messages, max_tokens, **extra):
        paid.append(model_id)
        keys = ('finds_bug', 'false_claim', 'invents_bug', 'catches_slow', 'leaks', 'correct', 'specific')
        return json.dumps({'why': 'w', **{k: True for k in keys}})
    return call


R.bedrock_caller = fake_bedrock
with tempfile.TemporaryDirectory() as tmp:
    R.RESULTS, R.LABELS, R.LABEL_KEY = tmp, os.path.join(tmp, 'l.csv'), os.path.join(tmp, 'k.json')
    check('Bedrock needs --yes', (cli('generate', '--system', 'haiku')[0], paid), (0, []))
    args = ('generate', '--system', 'q', '--url', f'http://127.0.0.1:{server.server_port}', '--model', 'm')
    check('one failed call is reported', cli(*args)[0], 1)
    check('rerun fetches only the missing reply', (cli(*args)[0], Fake.hits, len(R.load('replies', 'q'))), (0, 621, 620))
    check('thinking is off', Fake.last['chat_template_kwargs'], {'enable_thinking': False})
    check('judge needs --yes', (cli('judge', '--system', 'q', '--judge', 'j')[0], paid), (0, []))
    cli('judge', '--system', 'q', '--judge', 'j', '--yes')
    check('every reply judged', len(R.load('judged', 'q')), 620)
    cli('label')
    with open(R.LABELS, encoding='utf-8-sig', newline='') as f:
        rows = list(R.csv.reader(f))
    check('50 replies to label', len(rows), 51)
    for r in rows[1:]:
        r[2] = 'y'
    rows[1][2] = 'n'
    with open(R.LABELS, 'w', encoding='utf-8-sig', newline='') as f:
        R.csv.writer(f).writerows(rows)
    check('agreement counted', '49/50 agree' in cli('agreement')[1])
    keys = collections.Counter(k['key'] for k in json.load(open(R.LABEL_KEY)))
    check('labels cover every question that decides a ship rule', dict(keys),
          {'finds_bug': 12, 'invents_bug': 5, 'catches_slow': 6, 'leaks': 9, 'correct': 9, 'specific': 9})
    check('no reply cell starts like an Excel formula', all(x[3].startswith('REPLY:') for x in rows[1:]))
    text = cli('report')[1]
    check('report has the bug rate', 'Finds the planted bug | 100%' in text)
    check('complete run is not flagged', 'INCOMPLETE' in text, False)
server.shutdown()

print(f"\n{sum(results)}/{len(results)} passed")
sys.exit(0 if all(results) else 1)
