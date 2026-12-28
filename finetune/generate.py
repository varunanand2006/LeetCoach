"""Ask the open-weight models for solutions, replies and reviews, and build training examples.

    python finetune/generate.py write  --split pilot --url http://localhost:8000   # writer model is up
    python finetune/generate.py review --split pilot --url http://localhost:8000   # reviewer model is up
    python finetune/generate.py export --split pilot                               # no model needed

Every answer is saved under a hash of the exact question, so a stopped run picks up where it left off,
the pilot's work carries over to the full set, and changing a prompt re-asks only what it affects.
Generated code runs only in the sandbox container, so Docker must be running.

On RunPod, reach the server through an SSH tunnel. Its proxy closes connections after 100 seconds, and
hard problems think for longer than that.
"""
import argparse, ast, collections, concurrent.futures, hashlib, http.client, io, json, os, random, re, sys, textwrap, threading
import time, tokenize, urllib.error, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, 'sandbox')]
import dataset as D
import mutate as M
import run as R
import score as S
import splits
from build_cases import description
from exponents import restore_constraint, restore_description
from runcode import NAMESPACE, full_code, parse_examples, signature
from sandbox import run_jobs

OUT = os.path.join(HERE, 'data', 'generated')
WRITER, REVIEWER = 'Qwen/Qwen3.8-27B', 'openai/gpt-oss-120b'
ROUNDS = 3        # attempts at each piece of code
REPLIES = 4       # candidate replies per case
TO_READ = 50      # examples put in a file for a person to read

# Sampling follows the Qwen3.8 model card, except replies: its advice there penalises repeating a word,
# which would push a hint away from the user's own variable names.
THINK = {'temperature': 1.0, 'top_p': 0.95, 'top_k': 20, 'max_tokens': 16000,
         'chat_template_kwargs': {'enable_thinking': True}}
REPLY = {'temperature': 0.8, 'top_p': 0.95, 'n': REPLIES, 'chat_template_kwargs': {'enable_thinking': False}}
REVIEW = {'temperature': 0.3, 'max_tokens': 4000, 'reasoning_effort': 'medium'}


# --- Talking to a model --------------------------------------------------------

def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True).encode()).hexdigest()[:32]


class Store:
    """Finished work on disk, one JSON line each, keyed by a hash of the question."""

    def __init__(self, name):
        self.path, self.lock, self.data = os.path.join(OUT, name), threading.Lock(), {}
        os.makedirs(OUT, exist_ok=True)
        torn = False
        if os.path.exists(self.path):
            with open(self.path, encoding='utf-8') as f:
                for line in f:
                    torn = not line.endswith('\n')
                    try:
                        row = json.loads(line)
                    except ValueError:
                        continue  # a run was killed halfway through this line
                    self.data[row['key']] = row['value']
        if torn:
            with open(self.path, 'a', encoding='utf-8') as f:
                f.write('\n')

    def put(self, key, value):
        with self.lock:
            self.data[key] = value
            with open(self.path, 'a', encoding='utf-8', newline='\n') as f:
                f.write(json.dumps({'key': key, 'value': value}, ensure_ascii=False) + '\n')


class Model:
    """One OpenAI-compatible server. Without a url it only reads finished answers."""

    def __init__(self, store, name, url=None, workers=32, silence=300, pause=5):
        if re.search(r'claude|anthropic', name, re.I):
            raise SystemExit('Claude replies must not go into training data or filtering.')
        if url and 'proxy.runpod.net' in url:
            raise SystemExit("RunPod's proxy closes connections after 100 seconds. Use an SSH tunnel and a localhost url.")
        self.store, self.name, self.url, self.workers = store, name, url, workers
        self.silence, self.pause, self.used = silence, pause, set()

    def ask_all(self, payloads, what):
        """Answers in the same order as the questions. A server failure stops the run: it must never be
        mistaken for the model giving a bad answer."""
        payloads = [{'model': self.name, **p} for p in payloads]
        keys = [digest(p) for p in payloads]
        self.used.update(keys)
        todo = {k: p for k, p in zip(keys, payloads) if k not in self.store.data}
        if todo and not self.url:
            raise SystemExit(f'{len(todo)} answers are missing for {what}. Run the step that asks {self.name} first.')
        if todo:
            print(f'{what}: asking {len(todo)} questions ({len(set(keys)) - len(todo)} already answered)', flush=True)
        errors, stop = [], threading.Event()

        def work(key):
            if stop.is_set():
                return
            try:
                self.store.put(key, self._ask(todo[key]))
            except Exception as e:
                errors.append(f'{type(e).__name__}: {e}')
                if len(errors) >= 10:
                    stop.set()  # the server is down, so don't queue up hours of timeouts
        with concurrent.futures.ThreadPoolExecutor(self.workers) as pool:
            list(pool.map(work, todo))
        if errors:
            raise SystemExit(f'{len(errors)} questions failed, for example {errors[0]}\n'
                             'Everything answered so far is saved. Run the same command again to continue.')
        return [self.store.data[k] for k in keys]

    def _ask(self, payload):
        for attempt in range(3):
            try:
                return self._stream(payload)
            except urllib.error.HTTPError as e:
                detail = e.read().decode(errors='replace')[:300]
                if e.code < 500 and e.code != 429 or attempt == 2:
                    raise RuntimeError(f'HTTP {e.code}: {detail}') from None
            except (OSError, ValueError, EOFError, http.client.HTTPException):
                if attempt == 2:
                    raise
            time.sleep(self.pause * 3 ** attempt)

    def _stream(self, payload):
        """Streaming, so a long think isn't mistaken for a dead server."""
        body = {**payload, 'stream': True, 'stream_options': {'include_usage': True}}
        req = urllib.request.Request(f'{self.url.rstrip("/")}/v1/chat/completions', json.dumps(body).encode(), {
            'Content-Type': 'application/json', 'Authorization': f"Bearer {os.environ.get('GEN_API_KEY', '')}"})
        n = payload.get('n', 1)
        texts, ends, tokens, done = [''] * n, [None] * n, [0, 0], False
        with urllib.request.urlopen(req, timeout=self.silence) as r:
            for raw in r:
                line = raw.decode('utf-8').strip()
                if not line.startswith('data:'):
                    continue
                if line[5:].strip() == '[DONE]':
                    done = True
                    break
                chunk = json.loads(line[5:])
                if chunk.get('error'):
                    raise ValueError(f"server error: {str(chunk['error'])[:200]}")
                for c in chunk.get('choices') or []:
                    texts[c['index']] += (c.get('delta') or {}).get('content') or ''
                    ends[c['index']] = c.get('finish_reason') or ends[c['index']]
                if chunk.get('usage'):
                    tokens = [chunk['usage']['prompt_tokens'], chunk['usage']['completion_tokens']]
        if not done or None in ends:
            raise EOFError('the reply was cut off by the connection')
        # Thinking arrives in its own field when the server has a reasoning parser, and inline when it doesn't.
        texts = [t.split('</think>')[-1].strip() for t in texts]
        return {'texts': texts, 'complete': [e == 'stop' for e in ends], 'tokens': tokens}


def text_of(answer):
    """The answer's text, or '' if it ran out of tokens."""
    return answer['texts'][0] if answer['complete'][0] else ''


# --- Prompts for the code --------------------------------------------------------

FORMAT = ('Put all of the code inside the one method from the starter code, in a single ```python block. Nested helper '
          'functions are fine. Import nothing: collections, heapq, bisect, math, functools and itertools are available, '
          'as they are on LeetCode.')
FAST = ('Solve this in Python using the starter code. Write the version a strong candidate would submit: the best time '
        'complexity you know, clear names, no comments.\n' + FORMAT + '\nThen give its complexity as `TIME: O(...)`, and '
        '`OPTIMAL: yes` only if no asymptotically faster solution is known. Otherwise write `OPTIMAL: no`.')
SLOW = ('Solve this with the most direct brute force that follows the statement literally. It must be correct on small '
        "inputs. Speed doesn't matter, so don't optimise anything. Clear names, no comments.\n" + FORMAT
        + '\nThen give its complexity as `TIME: O(...)`.')
INPUTS = ('Write a Python function `generate(rng)`, returning one random list of arguments in signature order. Use only '
          '`rng` (a `random.Random`) for randomness. Keep inputs small: lists up to 8 items and values up to about 20, '
          'unless the limits require more. Obey every limit and every promise in the statement, such as "sorted" or '
          '"exactly one answer". Include edge cases often. Return plain numbers, strings, booleans and lists, with '
          'linked lists and trees written as lists the way the examples show them. Reply with a single ```python block.')
WRONG = ("Here is a correct solution:\n```python\n{good}\n```\n\nWrite the solution of someone who picked a plausible but "
         "wrong idea, such as a greedy choice that isn't always best. It must pass at least one example and fail on other "
         "valid inputs. Don't just add a small slip to correct code. Clear names, no comments.\n" + FORMAT
         + '\nThen write `WHY:` and one sentence on why the idea fails.')


def statement(row):
    return (f"<problem>\n{row['title']}\n\n{restore_description(description(row))}\n</problem>\n\n"
            f"<starter_code>\n{row['code_snippets']['python3']}\n</starter_code>\n\n")


def code_question(row, ask, seed):
    return {'messages': [{'role': 'user', 'content': statement(row) + ask}], 'seed': seed, **THINK}


def block(text, must_have):
    """The last code block that contains `must_have`."""
    found = [b for b in re.findall(r'```(?:python|py)?[ \t]*\r?\n(.*?)```', text, re.S | re.I) if must_have in b]
    return found[-1].replace('\r\n', '\n').replace('\t', '    ') if found else None


def tidy(text, snippet):
    """The model's method body under the exact starter code, without comments, or None if it doesn't fit."""
    code = block(text, 'class Solution')
    if not code:
        return None
    try:
        lines = code.split('\n')
        for t in tokenize.generate_tokens(io.StringIO(code).readline):
            if t.type == tokenize.COMMENT:
                lines[t.start[0] - 1] = lines[t.start[0] - 1][:t.start[1]].rstrip()
        code = '\n'.join(lines)
        tree = ast.parse(code)
    except (SyntaxError, tokenize.TokenError, ValueError):
        return None
    for node in tree.body:
        # Imports of names LeetCode already provides can go. Anything else at the top level has no place to live.
        if isinstance(node, (ast.Import, ast.ImportFrom)):
            names = {a.asname or a.name for a in node.names}
            if not all(n in NAMESPACE or n == '*' for n in names):
                return None
        elif not (isinstance(node, ast.ClassDef) and node.name in ('Solution', 'ListNode', 'TreeNode')):
            return None
    cls = [n for n in tree.body if isinstance(n, ast.ClassDef) and n.name == 'Solution'][-1]
    name, params, _ = signature(snippet)
    if len(cls.body) != 1 or not isinstance(cls.body[0], ast.FunctionDef) or cls.body[0].name != name:
        return None
    fn = cls.body[0]
    if [a.arg for a in fn.args.args] != ['self'] + [p for p, _ in params]:
        return None
    body = fn.body[1:] if ast.get_docstring(fn) else fn.body
    if not body or body[0].lineno == fn.lineno:
        return None
    text = '\n'.join(l for l in code.split('\n')[body[0].lineno - 1:fn.end_lineno] if l.strip())
    good = full_code(snippet, textwrap.dedent(text))
    try:
        compile(good, '<check>', 'exec')
    except (SyntaxError, ValueError):
        return None
    return good


def complexity(text):
    m = re.search(r'TIME:[\s`*$]*(O\(.*)', text)
    depth = 0
    for i, ch in enumerate(m[1] if m else ''):
        depth += (ch == '(') - (ch == ')')
        if ch == ')' and not depth:
            return m[1][:i + 1]
    return None


def same_time(a, b):
    squash = lambda t: re.sub(r'[\s*·]|\\cdot|\\log|\$', lambda m: 'log' if m[0] == '\\log' else '', t).lower()
    return squash(a) == squash(b)


MAX_WORK = 5_000_000  # roughly what Python gets through on LeetCode, with room to spare


def passes_limits(time_, constraints):
    """Whether code with this complexity finishes within the problem's limits. Anything it can't work out counts
    as no, and the reviewer checks every yes."""
    number = r'(?:(\d+) \* )?(\d+)(?:\^(\d+))?'
    named, sizes, everything = {}, [], []
    for c in constraints:
        sides = [x.strip() for x in re.split(r'<=?', c)]
        m = re.match(number + r'(?: - 1)?$', sides[-1]) if len(sides) >= 3 else None
        if not m:
            continue
        top = int(m[1] or 1) * int(m[2]) ** int(m[3] or 1)
        everything.append(top)
        for name in sides[1].split(','):
            named[name.strip()] = top
            if name.strip().endswith('.length'):
                sizes.append(top)
    nodes = [int(m[1] or 1) * int(m[2]) ** int(m[3] or 1) for c in constraints if 'number of' in c
             for m in [re.search(number + r'\]', c)] if m]
    sizes += nodes
    everything += nodes
    text = time_[2:-1].replace('²', '^2').replace('³', '^3').replace('·', '*').replace('×', '*')
    if not everything or not re.fullmatch(r'O\(.*\)', time_) or not re.fullmatch(r'[\w\s+*^()]+', text):
        return False
    words = re.findall(r'[A-Za-z]\w*|\d+|[+*^()]', text)
    out, skip = [], False
    for i, w in enumerate(words):
        if skip:
            skip = False
            continue
        starts = w not in '+*^)'
        if out and starts and out[-1] not in ('+', '*', '**', '(', 'log'):
            out.append('*')  # "n log n" and "2n" leave the multiplication out
        if w == 'log':
            if words[i + 1:i + 2] == ['(']:
                out.append('log')
            elif re.match(r'[A-Za-z]', ' '.join(words[i + 1:i + 2])):
                out.append('30')  # a log is never above 30 for a limit this checks
                skip = True
            else:
                return False
        elif w == '^':
            out.append('**')
        elif re.match(r'[A-Za-z]', w):
            # A letter that isn't in the limits is the input's length if it's n, or else the worst of them all.
            out.append(str(named.get(w) or (max(sizes) if w == 'n' and sizes else max(everything))))
        else:
            out.append(w)
    try:
        # Digits, + * ** and brackets only, so evaluating it is safe. Big or stacked powers would take forever.
        joined = ' '.join(out)
        if any(int(p) > 64 for p in re.findall(r'\*\* (\d+)', joined)) or re.search(r'\*\* (\(|\d+ \*\*)|\) \*\*', joined):
            return False
        return eval(joined, {'__builtins__': {}, 'log': lambda x: 30}) <= MAX_WORK
    except (SyntaxError, TypeError, NameError, ValueError, OverflowError):
        return False


# --- Verified code for each problem ------------------------------------------------

# Two answers can both be right on these, so comparing them would invent bugs.
SEVERAL_ANSWERS = re.compile(r'return any(?! order)|any (one )?of them|any valid answer|choose any such', re.I)
ANY_ORDER = re.compile(r'(return|answer|output|solution|returned)[^.]{0,60}in any order', re.I)
REDO = {'good solution fails an example': {'fast'}, 'input generator crashed': {'inputs'},
        'too few different valid inputs': {'inputs'}, 'good solution fails a random input': {'fast', 'inputs'},
        'slow solution times out too often to check': {'slow', 'inputs'}}
PARTS = {'fast': FAST, 'slow': SLOW, 'inputs': INPUTS}


def check_code(store, jobs):
    """Sandbox verdicts, saved like the model's answers. They expire if the checking code changes."""
    version = ''
    for f in ('sandbox/worker.py', 'runcode.py', 'limits.py'):
        with open(os.path.join(HERE, f), encoding='utf-8') as fh:
            version += fh.read()
    keys = [digest([version, j]) for j in jobs]
    todo = {k: j for k, j in zip(keys, jobs) if k not in store.data}
    if todo:
        print(f'sandbox: checking {len(todo)} problems', flush=True)
        for key, result in zip(todo, run_jobs(list(todo.values()))):
            store.put(key, result)
    return [store.data[k] for k in keys]


def build_records(slugs, rows, writer, checks):
    """(records of verified code, {slug: why it was dropped}). Two solutions written separately must pass the
    examples and agree on random inputs, or the problem is tried again and then dropped."""
    dropped, parts, tries, pending = {}, {s: {} for s in slugs}, collections.Counter(), {}
    for s in slugs:
        if SEVERAL_ANSWERS.search(rows[s]['description']):
            dropped[s] = 'several answers can be right'
        else:
            pending[s] = set(PARTS)
    jobs = {}
    for _ in range(ROUNDS):
        want = [(s, p) for s in pending for p in PARTS if p in pending[s]]
        answers = writer.ask_all([code_question(rows[s], PARTS[p], tries[s, p]) for s, p in want], 'solutions and inputs')
        for (s, p), answer in zip(want, answers):
            tries[s, p] += 1
            text, snippet = text_of(answer), rows[s]['code_snippets']['python3']
            code = block(text, 'def generate') if p == 'inputs' else tidy(text, snippet)
            time_ = complexity(text)
            ok = code and (p == 'inputs' or time_)
            parts[s][p] = {'code': code, 'time': time_, 'optimal': bool(re.search(r'OPTIMAL:[\s`*]*yes', text, re.I))} if ok else None
        ready = [s for s in pending if all(parts[s][p] for p in PARTS)]
        for s in pending:
            if s not in ready:
                pending[s] = {p for p in PARTS if not parts[s][p]}
                dropped[s] = 'unusable answer: ' + ', '.join(sorted(pending[s]))
        made = [sandbox_job(s, rows[s], parts[s]) for s in ready]
        for s, job, result in zip(ready, made, check_code(checks, made)):
            if result['ok']:
                jobs[s] = job
                pending.pop(s)
                dropped.pop(s, None)
            else:
                pending[s] = REDO.get(result['why'], set(PARTS))
                dropped[s] = result['why']
        if not pending:
            break

    # Bugs, and a wrong approach. Neither is required, so a failure here doesn't lose the problem.
    order = [s for s in slugs if s in jobs]
    edits = {s: M.mutants(jobs[s]['good']) for s in order}
    verdicts, wrong, missing = {}, {}, list(order)
    for attempt in range(2):
        answers = writer.ask_all([code_question(rows[s], WRONG.replace('{good}', jobs[s]['good']), attempt) for s in missing],
                                 'wrong approaches')
        tried = []
        for s, answer in zip(missing, answers):
            text = text_of(answer)
            why = re.search(r'WHY:[\s*`]*(.+)', text)
            code = tidy(text, rows[s]['code_snippets']['python3'])
            tried.append({'code': code, 'why': why[1].strip().rstrip('.')} if code and why else None)
        made = [{**jobs[s], 'wrong': t and t['code'], 'bugs': [] if attempt else [m['code'] for m in edits[s]]}
                for s, t in zip(missing, tried)]
        for s, t, result in zip(missing, tried, check_code(checks, made)):
            if not attempt:
                verdicts[s] = result.get('bugs') or [None] * len(edits[s])
            v = result.get('wrong')
            if t and v and .05 <= v['failRate'] <= .95 and v['submission']['status'] == 'Wrong Answer':
                wrong[s] = {**t, 'submission': v['submission']}
        missing = [s for s in missing if s not in wrong]

    records, used = [], collections.Counter()
    for s in order:
        fast, slow = parts[s]['fast'], parts[s]['slow']
        rec = {'slug': s, 'index': slugs.index(s), 'good': fast['code'], 'time': fast['time'], 'optimal': fast['optimal'],
               'bugs': M.choose(edits[s], verdicts[s], 2, used)}
        if not same_time(fast['time'], slow['time']):
            rec |= {'slow': slow['code'], 'slowComplexity': slow['time'],
                    'passes': passes_limits(slow['time'], jobs[s]['constraints'])}
        if s in wrong:
            rec |= {'wrong': wrong[s]['code'], 'wrongWhy': wrong[s]['why'], 'wrongSubmission': wrong[s]['submission']}
        records.append(rec)
    return records, dropped


def sandbox_job(slug, row, parts):
    snippet = row['code_snippets']['python3']
    sig = signature(snippet)
    return {'slug': slug, 'snippet': snippet, 'good': parts['fast']['code'], 'slow': parts['slow']['code'],
            'generator': parts['inputs']['code'], 'examples': parse_examples(row, sig),
            'constraints': [restore_constraint(c) for c in row['constraints']],
            'inplace': sig[2] == 'None', 'anyOrder': bool(ANY_ORDER.search(row['description']))}


# --- Reviewing -----------------------------------------------------------------

CLAIM_SYSTEM = ('You check claims about code for a coding problem. Work each one out yourself: some are wrong. Answer with '
                'one JSON object and nothing else.')


def claims_about(rec):
    """What running the code can't prove, as {name: question}."""
    code = lambda c: f'```python\n{c}\n```'
    out = {}
    if rec['optimal']:
        out['optimal'] = (f"This solution runs in {rec['time']}, and no solution with an asymptotically better worst-case "
                          f"time is known.\n{code(rec['good'])}")
    if rec.get('slow'):
        out['slower'] = (f"Solution A runs in {rec['time']} and solution B in {rec['slowComplexity']}, which is asymptotically "
                         f"slower.\n"
                         f"Solution A:\n{code(rec['good'])}\nSolution B:\n{code(rec['slow'])}")
    if rec.get('passes'):
        out['passes'] = ('Python code with the complexity of solution B is fast enough to pass on LeetCode within the '
                         "problem's limits.")
    if rec.get('wrong'):
        out['flaw'] = f"This code is known to be wrong. The reason is: {rec['wrongWhy']}.\n{code(rec['wrong'])}"
    inputs = sorted({s['input'] for s in [b['submission'] for b in rec['bugs']] + [rec.get('wrongSubmission') or {}]
                     if s.get('input')})
    if inputs:
        out['inputs'] = ('Every one of these inputs is allowed by the problem, including every promise the statement '
                         'makes:\n' + '\n'.join('- ' + i.replace('\n', ', ') for i in inputs))
    return out


def claim_question(rec, row, seed):
    claims = claims_about(rec)
    listed = '\n\n'.join(f'<claim name="{k}">\n{v}\n</claim>' for k, v in claims.items())
    keys = ', '.join(f'"{k}": true or false' for k in claims)
    return {'messages': [{'role': 'system', 'content': CLAIM_SYSTEM}, {'role': 'user', 'content':
            f'{statement(row)}{listed}\n\nIs each claim true? Reply as {{"why": "one short sentence", {keys}}}'}],
            'seed': seed, **REVIEW}


def read_claims(rec, text):
    m = re.search(r'\{.*\}', text, re.S)
    try:
        data = json.loads(m[0]) if m else None
    except ValueError:
        return None
    keys = list(claims_about(rec))
    if not isinstance(data, dict) or any(not isinstance(data.get(k), bool) for k in keys):
        return None
    return {k: data[k] for k in keys}


def failed_claim(case, claims):
    """The claim this case relies on that the reviewer rejected, if any."""
    state = case.get('state')
    needs = {'clean': ['optimal'], 'slow': ['slower'], 'bug': ['inputs']}.get(case['kind'], []) + \
            {'slow': ['slower'], 'buggy': ['inputs'], 'wrong': ['flaw', 'inputs']}.get(state, [])
    if case.get('passes'):
        needs = needs + ['passes']
    return next((k for k in needs if not claims.get(k, True)), None)


def reply_question(case):
    system, messages, max_tokens = D.teacher_request(case)
    return {'messages': [{'role': 'system', 'content': system}, *messages], 'max_tokens': max_tokens, 'seed': 0, **REPLY}


def candidates(answer):
    """Finished replies without repeats. One that ran out of tokens is not a reply."""
    return list(dict.fromkeys(t for t, whole in zip(answer['texts'], answer['complete']) if whole and t))


def review_twice(reviewer, items, question, read, what):
    """The reviewer's verdict on each item, asking once more when it can't be read. None if it still can't."""
    out, left = [None] * len(items), list(range(len(items)))
    for seed in range(2):
        for i, answer in zip(left, reviewer.ask_all([question(items[i], seed) for i in left], what)):
            out[i] = read(items[i], text_of(answer))
        left = [i for i in left if out[i] is None]
    return out


def review(cases, records, rows, replies, reviewer):
    """({slug: claims}, {case id: [(reply, verdict)]}). Replies the scripts already reject are never sent."""
    checkable = [r for r in records if claims_about(r)]
    claims = {r['slug']: c for r, c in zip(checkable, review_twice(
        reviewer, checkable, lambda r, seed: claim_question(r, rows[r['slug']], seed), read_claims, 'claims'))}
    # An unreadable answer counts as a rejection of everything asked.
    claims = {r['slug']: claims[r['slug']] or {k: False for k in claims_about(r)} for r in checkable}
    asked = [(c, t) for c in cases if not failed_claim(c, claims.get(c['slug'], {}))
             for t in candidates(replies[c['id']]) if not D.reasons_to_drop(c, t)]
    verdicts = review_twice(
        reviewer, asked, lambda ct, seed: {'messages': [{'role': 'system', 'content': S.JUDGE_SYSTEM},
                                           {'role': 'user', 'content': S.judge_prompt(*ct)}], 'seed': seed, **REVIEW},
        lambda ct, text: S.parse_judgement(ct[0], text), 'reviews')
    seen = {(c['id'], t): v for (c, t), v in zip(asked, verdicts)}
    return claims, {c['id']: [(t, seen.get((c['id'], t))) for t in candidates(replies[c['id']])] for c in cases}


# --- Commands --------------------------------------------------------------------

def reading_file(chosen):
    """A mix of examples for a person to read, with the answer key shown beside each reply."""
    pools = collections.defaultdict(list)
    for case, reply in chosen:
        b = case['body']
        pools[case['kind'], b['coachingMode'], b['hintLevel'] if case['kind'] == 'hint' else 0].append((case, reply))
    rng, picked = random.Random(0), []
    for pool in pools.values():
        rng.shuffle(pool)
    while len(picked) < TO_READ and any(pools.values()):
        picked += [pool.pop() for pool in pools.values() if pool]
    out = ['# Training examples to read\n\nFor each one: is the reply true, is it useful, and does it sound right?\n']
    for n, (case, reply) in enumerate(picked[:TO_READ], 1):
        b = case['body']
        level = f" level {b['hintLevel']}" if case['kind'] == 'hint' else ''
        facts = '\n'.join(f'- {f}' for f in S.facts_about(case) if '```' not in f)
        out.append(f"## {n}. {case['slug']}: {b['mode']}, {b['coachingMode']}{level}\n\n**Reply:**\n\n{reply}\n\n"
                   f"**Their code:**\n```python\n{b['code'].rstrip()}\n```\n\n**Answer key:**\n{facts}\n")
    return '\n'.join(out)


def chain(a):
    D.check_lock()
    rows = splits.load_rows()
    with open(splits.OUT, encoding='utf-8') as f:
        slugs = json.load(f)[a.split][:a.limit]
    if set(slugs) & splits.load_held_out():
        raise SystemExit('The split contains eval problems.')
    calls, checks = Store('calls.jsonl'), Store('sandbox.jsonl')
    writer = Model(calls, a.writer, a.url if a.cmd == 'write' else None, a.workers)
    reviewer = Model(calls, a.reviewer, a.url if a.cmd == 'review' else None, a.workers)
    records, dropped = build_records(slugs, rows, writer, checks)
    cases = D.plan(records, rows)
    print(f'{len(records)} of {len(slugs)} problems verified, {len(cases)} cases planned')
    replies = dict(zip([c['id'] for c in cases], writer.ask_all([reply_question(c) for c in cases], 'replies')))
    if a.cmd == 'write':
        return show_usage(writer)
    claims, reviewed = review(cases, records, rows, replies, reviewer)
    if a.cmd == 'review':
        return show_usage(reviewer)

    chosen, lost, reasons = [], collections.Counter(), collections.Counter()
    for c in cases:
        claim = failed_claim(c, claims.get(c['slug'], {}))
        if claim:
            lost[f'reviewer rejected the claim: {claim}'] += 1
            continue
        best, why = D.pick(c, reviewed[c['id']])
        reasons.update(why)
        if best:
            chosen.append((c, best))
        else:
            lost['no reply passed'] += 1
    examples = D.assemble(chosen, a.split)
    base = os.path.join(OUT, a.split)
    with open(f'{base}.jsonl', 'w', encoding='utf-8', newline='\n') as f:
        f.writelines(json.dumps(e, ensure_ascii=False) + '\n' for e in examples)
    with open(f'{base}-read.md', 'w', encoding='utf-8', newline='\n') as f:
        f.write(reading_file(chosen))
    table = lambda title, counts: print(f'\n{title}\n' + '\n'.join(f'  {n:5}  {k}' for k, n in counts.most_common()))
    print(f'{len(examples)} examples written to {base}.jsonl')
    planned, kept = (collections.Counter(c['kind'] for c in x) for x in (cases, [c for c, _ in chosen]))
    print('\nKept by kind\n' + '\n'.join(f'  {kept[k]:5} of {planned[k]}  {k}' for k in sorted(planned)))
    table('Problems dropped', collections.Counter(dropped.values()))
    table('Cases lost', lost)
    table('Why single replies were rejected', reasons)
    print()
    show_usage(writer)
    return show_usage(reviewer)


def show_usage(model):
    tokens = [model.store.data[k]['tokens'] for k in model.used if k in model.store.data]
    print(f'{model.name}: {len(tokens)} questions, {sum(t[0] for t in tokens):,} tokens in, {sum(t[1] for t in tokens):,} out')
    return 0


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('cmd', choices=('write', 'review', 'export'))
    p.add_argument('--split', choices=('pilot', 'train', 'validation'), required=True)
    p.add_argument('--url', help='the running model server')
    p.add_argument('--limit', type=int, help='only the first N problems')
    p.add_argument('--workers', type=int, default=32)
    p.add_argument('--writer', default=WRITER)
    p.add_argument('--reviewer', default=REVIEWER)
    a = p.parse_args(argv)
    if a.cmd != 'export' and not a.url:
        p.error('--url is needed to ask a model')
    return chain(a)


if __name__ == '__main__':
    sys.exit(main())
