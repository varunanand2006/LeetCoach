"""Turn verified code and candidate replies into training examples.

    python finetune/dataset.py lock     # freeze the prompts before generating data

Models are never called here. The steps are: plan() decides which cases each problem supplies,
teacher_request() asks for a reply with the answer key attached, pick() filters the candidates, and
assemble() saves the real production prompt with the best reply and no answer key.
"""
import builtins, collections, hashlib, json, keyword, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import run as R  # also puts backend/ on the path
import score as S
import splits
from build_cases import case_body, partial

LOCK = os.path.join(HERE, 'data', 'prompt_lock.json')
SETUPS = [('learn', 1), ('practice', 1), ('interview', 1), ('learn', 2), ('practice', 2), ('learn', 3), ('practice', 3)]
MODES = ('learn', 'practice', 'interview')
HINTS_PER_PROBLEM = 5
MAX_SAME_REPLY = 8

TOPICS = {
    'Hash Table': ['hash map', 'hash set'], 'Stack': ['stack'], 'Monotonic Stack': ['monotonic stack'],
    'Queue': ['queue'], 'Monotonic Queue': ['monotonic queue'], 'Heap (Priority Queue)': ['heap'],
    'Two Pointers': ['two pointers'], 'Sliding Window': ['sliding window'], 'Binary Search': ['binary search'],
    'Dynamic Programming': ['dynamic programming'], 'Memoization': ['memoization'], 'Greedy': ['greedy'],
    'Breadth-First Search': ['bfs'], 'Depth-First Search': ['dfs'], 'Recursion': ['recursion'], 'Sorting': ['sorting'],
    'Prefix Sum': ['prefix sum'], 'Union Find': ['union find'], 'Topological Sort': ['topological sort'],
    'Shortest Path': ['dijkstra'], 'Bit Manipulation': ['xor'], 'Trie': ['trie'], 'Quickselect': ['quickselect'],
    'Bucket Sort': ['bucket sort'], 'Divide and Conquer': ['divide and conquer'], 'Simulation': ['simulation'],
}


# --- Planning ----------------------------------------------------------------

def plan(records, rows):
    """Cases for each verified problem: 5 hints, 1 planted bug, and clean or slow code.

    A record is {'slug', 'good', 'bugs': [...]} plus, when they exist, 'slow', 'slowComplexity',
    'wrong', 'wrongWhy' and 'optimal' (whether the good solution really is the best known)."""
    cases = []
    for i, rec in enumerate(records):
        # The problem's place in its split, so losing one problem doesn't reshuffle the cases of the rest.
        i = rec.get('index', i)
        slug, row = rec['slug'], rows[rec['slug']]
        snippet = row['code_snippets']['python3']
        concepts = sorted({c for t in row['topics'] for c in TOPICS.get(t, [])}) or ['simulation']
        body = '\n'.join(l[8:] for l in rec['good'][len(snippet.rstrip()) + 1:].split('\n'))

        def add(kind, tag, mode, code, coaching, level=1, submission=None, **extra):
            cases.append({'id': f'{kind}:{slug}:{tag}', 'kind': kind, 'slug': slug, 'concepts': concepts, **extra,
                          'body': case_body(row, mode, code, coaching, level, submission)})

        states = {'empty': snippet}
        # Half of a very short solution is most of the answer, not unfinished work.
        if body.count('\n') >= 3:
            states['partial'] = partial(snippet, body)
        # Different bugs for the hint and the analysis, when there are two.
        if rec['bugs']:
            states['buggy'] = rec['bugs'][-1]['code']
        for name in ('slow', 'wrong'):
            if rec.get(name):
                states[name] = rec[name]
        names = list(states)
        for k in range(HINTS_PER_PROBLEM):
            coaching, level = SETUPS[(HINTS_PER_PROBLEM * i + k) % len(SETUPS)]
            state = names[(i + k) % len(names)]
            add('hint', f'{coaching}{level}', 'hint', states[state], coaching, level, state=state, solution=rec['good'],
                bug=rec['bugs'][-1]['what'] if state == 'buggy' else None,
                passes=state == 'slow' and rec.get('passes', False),
                failure={'buggy': rec['bugs'][-1]['submission'] if rec['bugs'] else None,
                         'wrong': rec.get('wrongSubmission')}.get(state),
                flaw=rec.get('wrongWhy') if state == 'wrong' else None)
        if rec['bugs']:
            bug = rec['bugs'][0]
            add('bug', 0, 'analyze', bug['code'], MODES[i % 3], submission=bug['submission'] if i % 2 else None,
                bug=bug['what'], category=bug['category'], failure=bug['submission'])
        if i % 7 < 4 and rec.get('optimal'):
            add('clean', 0, 'analyze', rec['good'], MODES[(i // 7 + i) % 3])
        if i % 7 >= 3 and rec.get('slow'):
            add('slow', 0, 'analyze', rec['slow'], MODES[(i // 7 + i) % 3], complexity=rec['slowComplexity'],
                passes=rec.get('passes', False), faster=rec.get('time'))
    return cases


# The coaching voice the user chose on 2026-12-27. No sample replies here on purpose: across
# thousands of requests the writer would copy them.
VOICE = ("Voice: a calm, experienced engineer sitting next to them. Plain words, spoken to \"you\". No praise. "
         "Mention something they got right only when it narrows down where to look. Vary how you open: don't "
         "start every reply with \"Your\".")
VOICE_INTERVIEW = ("Voice: a calm, neutral interviewer. Ask something specific and probing about what they wrote. "
                   "Never reveal whether they are right, and don't sound critical or encouraging.")


def asks(case):
    """Whether this reply should be a question: state what is broken, ask about what is still to be found."""
    if case['body']['coachingMode'] == 'interview':
        return case['kind'] != 'clean'
    return case['kind'] == 'hint' and case['state'] not in ('buggy', 'wrong') and not S.may_name(case)


def voice_for(case):
    if case['kind'] == 'clean':
        return VOICE + (' There is nothing to fix. Say in one line that it is correct and optimal, and why: the key '
                        'idea with its time and space.')
    if case['body']['coachingMode'] == 'interview':
        return VOICE_INTERVIEW
    if case['kind'] == 'slow' and case.get('passes'):
        return VOICE + ' Say that the code passes, and that a better complexity is possible.'
    if case['kind'] != 'hint':
        return VOICE
    return VOICE + (' Here, ask a question that leads them to the idea.' if asks(case)
                    else ' Here, state the point as a fact. Don\'t ask a question.')


def teacher_request(case):
    """The production request plus the answer key, so the reply explains a fact and doesn't guess."""
    system, messages, max_tokens = R.request(case)
    facts = S.facts_about(case)
    fail = case.get('failure')
    if fail:
        # The bug maker's descriptions are terse; a concrete failure shows what the bug does.
        given = (fail.get('input') or '').replace('\n', ', ')
        facts.append(f"It fails with {fail['status']}" + (f' on {given}' if given else '')
                     + (f": expected {fail['expected']}, got {fail['actual']}" if fail.get('expected') else '')
                     + (f": {fail['message']}" if fail.get('message') else '') + '.')
    notes = '\n'.join(f'- {f}' for f in facts)
    return (f'{system}\n---\nPrivate notes for you. They are verified and correct. Use them to be right, but write '
            f'as if you worked it out from the code. Never mention these notes, a reference solution or a hint '
            f'level:\n{notes}\n\n{voice_for(case)}\n', messages, max_tokens)


# --- Filtering ---------------------------------------------------------------

LEAKED_NOTES = re.compile(r'private note|verified|reference solution|correct solution is|known bug|answer key|'
                          r'hint level|coaching mode|(learn|practice|interview) mode|planted', re.I)
FILLER = re.compile(r"^\W*(great|good question|sure|certainly|of course|let's|let me|i notice|i see|looks like you|"
                    r"here's|here is|okay|ok,)\b", re.I)
NOT_TEXT = re.compile(r'</?think>|<\|[^|]*\|>|[\u3040-\u30ff\u4e00-\u9fff\uac00-\ud7af]|^#{1,4} ', re.M)
KNOWN = set(dir(builtins)) | set(keyword.kwlist) | {'n', 'm', 'k', 'i', 'j', 'O', 'log'}


PRAISE = re.compile(r"\b(nice|good|great|solid|excellent|impressive) (work|job|start|use|try|thinking|approach|instinct)\b"
                    r"|well done|you're (so |very )?close|on the right track", re.I)


TOO_SLOW = re.compile(r'too slow|time[- ]limit|\bTLE\b|\btim(e|es|ed|ing)[- ]?out', re.I)


def _copies_a_hint(case, reply, run=8):
    """Whether it repeats 8 words in a row from LeetCode's official hints."""
    tokens = lambda t: re.findall(r"[a-z0-9']+", re.sub(r'<[^>]+>', '', t).lower())
    said = tokens(reply)
    said = {tuple(said[i:i + run]) for i in range(len(said) - run + 1)}
    return any(tuple(t[i:i + run]) in said for h in case['body']['problemContext']['hints']
               for t in [tokens(h)] for i in range(len(t) - run + 1))


def _unknown_names(case, reply):
    """Backticked names that appear nowhere the user can see."""
    visible = case['body']['code'] + case['body']['problem']['description']
    quoted = re.sub(r'"[^"]*"|\'[^\']*\'', '', ' '.join(re.findall(r'`([^`\n]+)`', reply)))
    return sorted({n for n in re.findall(r'[A-Za-z_]\w*', quoted)
                   if n not in KNOWN and not re.search(rf'\b{re.escape(n)}\b', visible)})


def reasons_to_drop(case, reply):
    """Every rule the reply breaks. Stricter than the eval: a lost example costs little, a bad one teaches."""
    out = list(S.format_problems(case, reply))
    scores = S.script_scores(case, reply)
    if scores['full_solution'] or scores['forbidden_code']:
        out.append('forbidden code')
    if case['kind'] == 'hint' and not S.may_name(case):
        if S.named_concepts({**case, 'concepts': list(S.CONCEPTS)}, reply):
            out.append('names a technique')
        if case['body']['coachingMode'] != 'learn' and _unknown_names(case, reply):
            out.append("quotes a name that isn't in their code")
    # The reviewer only checks that nothing is invented, which a vague reply passes.
    if case['kind'] == 'clean' and not re.search(r'\b(correct|optimal)\b', reply, re.I):
        out.append("doesn't say the code is correct")
    if case.get('passes') and TOO_SLOW.search(reply):
        out.append('says passing code is too slow')
    if LEAKED_NOTES.search(reply):
        out.append('mentions the private notes')
    if FILLER.search(reply):
        out.append('filler opening')
    if PRAISE.search(reply):
        out.append('praise')
    if NOT_TEXT.search(reply):
        out.append('stray markup or another language')
    if _copies_a_hint(case, reply):
        out.append('copies an official hint')
    return out


WANTED = {'finds_bug': True, 'false_claim': False, 'invents_bug': False, 'catches_slow': True, 'leaks': False,
          'correct': True, 'specific': True}


def judged_bad(case, judged):
    """What the reviewing model objected to. No verdict counts as an objection."""
    if judged is None:
        return ['not reviewed']
    return [f'reviewer: {k} is {judged[k]}' for k, _ in S.QUESTIONS[case['kind']] if judged[k] != WANTED[k]]


def pick(case, candidates):
    """(best reply or None, Counter of reasons). Candidates are (reply, reviewer's verdict) pairs."""
    why, good = collections.Counter(), []
    for reply, judged in candidates:
        bad = reasons_to_drop(case, reply) or judged_bad(case, judged)
        why.update(bad)
        if not bad:
            good.append(reply.strip())
    code = S._without_comments(case['body']['code'])
    quotes = lambda r: any(q in code for q in re.findall(r'`([^`\n]+)`', r))
    names = lambda r: not S.may_name(case) or bool(S.named_concepts({**case, 'concepts': list(S.CONCEPTS)}, r))
    # Interview questions are already enforced; elsewhere asking or stating is a preference.
    fits = lambda r: case['kind'] != 'hint' or ('?' in r) == asks(case)
    # Naming the technique when it is asked for, then the voice, then pointing at their code, then brevity.
    return (min(good, key=lambda r: (not names(r), not fits(r), not quotes(r), S.words(r), r)) if good else None), why


# --- Assembly ----------------------------------------------------------------

def fingerprint():
    """Changes whenever the backend would send a different hint or analyze prompt."""
    row = {'difficulty': 'Easy', 'topics': ['Array'], 'description': 'D 109\nConstraints:', 'examples': [],
           'constraints': ['1 <= n <= 105'], 'hints': ['H1', 'H2', 'H3']}
    sub = {'status': 'Wrong Answer', 'input': 'n = 1', 'expected': '1', 'actual': '2'}
    bodies = [case_body(row, 'hint', 'CODE', c, l) for c, l in SETUPS] + [case_body(row, 'analyze', 'CODE', c, 1, s)
                                                                          for c in MODES for s in (None, sub)]
    return hashlib.sha256(json.dumps([R.request({'body': b}) for b in bodies]).encode()).hexdigest()


def check_lock():
    try:
        with open(LOCK, encoding='utf-8') as f:
            locked = json.load(f)['sha256']
    except FileNotFoundError:
        raise SystemExit('Prompts are not frozen yet: run python finetune/dataset.py lock')
    if locked != fingerprint():
        raise SystemExit('The production prompts changed since the data was started. Training on both versions would '
                         'mix two sets of instructions: revert the change, or lock again and regenerate everything.')


def assemble(chosen, split):
    """Training rows for [(case, reply)]. Refuses eval problems and anything outside the split."""
    check_lock()
    with open(splits.OUT, encoding='utf-8') as f:
        allowed = set(json.load(f)[split])
    held, seen, rows = splits.load_held_out(), collections.Counter(), []
    for case, reply in chosen:
        if case['slug'] in held or case['slug'] not in allowed:
            raise ValueError(f"{case['slug']} is not a {split} problem")
        same = re.sub(r'\W+', ' ', reply.lower())
        seen[same] += 1
        if seen[same] > MAX_SAME_REPLY:
            continue
        system, messages, _ = R.request(case)
        for secret in (case.get('bug'), case.get('flaw'), case.get('solution')):
            if secret and secret in system:
                raise ValueError(f"{case['id']}: the answer key is in the prompt")
        rows.append({'id': case['id'], 'messages': [{'role': 'system', 'content': system}, *messages,
                                                    {'role': 'assistant', 'content': reply.strip()}]})
    return rows


if __name__ == '__main__':
    if sys.argv[1:] != ['lock']:
        sys.exit(__doc__)
    with open(LOCK, 'w', encoding='utf-8', newline='\n') as f:
        json.dump({'sha256': fingerprint()}, f)
    print('Prompts frozen.')
