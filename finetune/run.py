"""Collect replies, judge them and report.

    python finetune/run.py generate --system haiku
    python finetune/run.py generate --system qwen4b --url http://localhost:8000 --model Qwen/Qwen3-4B
    python finetune/run.py judge --system haiku --judge <bedrock model id>
    python finetune/run.py label                 # writes 50 blind replies for hand-labelling
    python finetune/run.py agreement             # judge vs your labels
    python finetune/run.py report

Bedrock calls cost money, so generate and judge only print what they would do until --yes is added.
Finished replies are kept, so a stopped run picks up where it left off.
"""
import argparse, collections, concurrent.futures, csv, json, os, random, sys, types, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
RESULTS = os.path.join(HERE, 'results')
os.environ.setdefault('AWS_DEFAULT_REGION', 'us-east-1')
sys.path[:0] = [HERE, os.path.join(os.path.dirname(HERE), 'backend')]
_rc = types.ModuleType('runtime_client')
_rc.post_invocation_result = lambda *a, **k: None
sys.modules.setdefault('runtime_client', _rc)

import lambda_function as L
import score as S

BEDROCK = {'haiku': L.HAIKU_MODEL_ID, 'sonnet': L.SONNET_MODEL_ID}
LABELS = os.path.join(RESULTS, 'labels.csv')
LABEL_KEY = os.path.join(RESULTS, 'labels_key.json')


def load_cases():
    with open(os.path.join(HERE, 'data', 'eval_cases.jsonl'), encoding='utf-8') as f:
        return {c['id']: c for c in map(json.loads, f)}


def path(kind, system):
    return os.path.join(RESULTS, f'{kind}-{system}.jsonl')


def load(kind, system):
    try:
        with open(path(kind, system), encoding='utf-8') as f:
            return {r['id']: r for r in map(json.loads, f)}
    except FileNotFoundError:
        return {}


def request(case):
    """Exactly what production would send."""
    body = json.loads(json.dumps(case['body']))
    context = body.pop('problemContext')
    L.validate_and_sanitize_body(body)
    body['problemContext'] = context
    system, max_tokens = L.build_prompt_for_mode(body['mode'], body)
    return system, L.build_messages(body), max_tokens


def bedrock_caller(model_id, insecure):
    import boto3
    from botocore.config import Config
    client = boto3.client('bedrock-runtime', region_name='us-east-1', verify=not insecure,
                          config=Config(retries={'max_attempts': 8, 'mode': 'adaptive'}))

    def call(system, messages, max_tokens, **extra):
        r = client.invoke_model(modelId=model_id, body=json.dumps({
            'anthropic_version': 'bedrock-2023-05-31', 'max_tokens': max_tokens, 'system': system,
            'messages': messages, **L._thinking_params(model_id), **extra}))
        data = json.loads(r['body'].read())
        return ''.join(b.get('text', '') for b in data['content'])
    return call


def openai_caller(url, model, key):
    def call(system, messages, max_tokens, **extra):
        req = urllib.request.Request(f'{url.rstrip("/")}/v1/chat/completions', data=json.dumps({
            'model': model, 'messages': [{'role': 'system', 'content': system}, *messages],
            'max_tokens': max_tokens, 'chat_template_kwargs': {'enable_thinking': False}, **extra}).encode(),
            headers={'Content-Type': 'application/json', 'Authorization': f'Bearer {key}'})
        with urllib.request.urlopen(req, timeout=120) as r:
            return json.loads(r.read())['choices'][0]['message']['content'] or ''
    return call


def collect(jobs, work, out, workers):
    """Run jobs in parallel, saving each result as it lands. Returns how many failed."""
    os.makedirs(RESULTS, exist_ok=True)
    failed = 0
    with open(out, 'a', encoding='utf-8', newline='\n') as f, \
            concurrent.futures.ThreadPoolExecutor(workers) as pool:
        for fut in concurrent.futures.as_completed([pool.submit(work, j) for j in jobs]):
            try:
                row = fut.result()
            except Exception as e:
                failed += 1
                print(f'failed: {type(e).__name__}: {e}', file=sys.stderr)
                continue
            f.write(json.dumps(row, ensure_ascii=False) + '\n')
            f.flush()
    return failed


def finish(failed):
    print(f'{failed} failed; run the same command again to retry them' if failed else 'done')
    return 1 if failed else 0


def generate(a):
    if a.system not in BEDROCK and not (a.url and a.model):
        sys.exit('A system other than haiku or sonnet needs --url and --model')
    cases, have = load_cases(), load('replies', a.system)
    todo = [c for c in cases.values() if c['id'] not in have and a.mode in (None, c['body']['mode'])]
    reqs = {c['id']: request(c) for c in todo}
    chars = sum(len(s) + sum(len(m['content']) for m in ms) for s, ms, _ in reqs.values())
    print(f'{len(todo)} replies to collect from {a.system}, about {chars // 4:,} input tokens')
    if a.system in BEDROCK and not a.yes:
        print('Dry run: these are paid Bedrock calls. Add --yes to make them.')
        return 0
    call = (bedrock_caller(BEDROCK[a.system], a.insecure) if a.system in BEDROCK
            else openai_caller(a.url, a.model, os.environ.get('EVAL_API_KEY', '')))
    return finish(collect(todo, lambda c: {'id': c['id'], 'reply': call(*reqs[c['id']])},
                          path('replies', a.system), a.workers))


def judge(a):
    cases, replies, have = load_cases(), load('replies', a.system), load('judged', a.system)
    todo = [i for i in replies if i in cases and i not in have]
    chars = sum(len(S.judge_prompt(cases[i], replies[i]['reply'])) for i in todo)
    print(f'{len(todo)} replies to judge, about {chars // 4:,} input tokens')
    if not a.yes:
        print('Dry run: these are paid Bedrock calls. Add --yes to make them.')
        return 0
    call = bedrock_caller(a.judge, a.insecure)

    def work(i):
        msg = [{'role': 'user', 'content': S.judge_prompt(cases[i], replies[i]['reply'])}]
        for _ in range(2):
            scores = S.parse_judgement(cases[i], call(S.JUDGE_SYSTEM, msg, 300))
            if scores:
                return {'id': i, 'judge': a.judge, **scores}
        raise ValueError(f'unreadable judgement for {i}')
    return finish(collect(todo, work, path('judged', a.system), a.workers))


def systems(kind):
    names = os.listdir(RESULTS) if os.path.isdir(RESULTS) else []
    return sorted(n[len(kind) + 1:-6] for n in names if n.startswith(kind + '-') and n.endswith('.jsonl'))


def label(a):
    """50 replies across systems and case kinds, without saying which system wrote them."""
    if os.path.exists(LABELS):
        sys.exit(f'{LABELS} already exists; move it first so your labels are not overwritten')
    cases, rng = load_cases(), random.Random(0)
    pools = collections.defaultdict(list)
    for s in systems('replies'):
        for i, r in load('replies', s).items():
            if i in cases:
                pools[cases[i]['kind']].append((s, i, r['reply']))
    if not pools:
        sys.exit('No replies yet: run generate first')
    # Hints rotate through their three questions, because each one decides a ship rule.
    want = {'bug': 12, 'clean': 5, 'slow': 6, 'hint': 27}
    picked = [(*x, S.QUESTIONS[k][n % 3 if k == 'hint' else 0]) for k, count in want.items()
              for n, x in enumerate(rng.sample(pools[k], min(count, len(pools[k]))))]
    rng.shuffle(picked)
    with open(LABELS, 'w', encoding='utf-8-sig', newline='') as f:
        w = csv.writer(f)
        w.writerow(['row', 'question', 'your_answer (y/n)', 'reply', 'facts and code'])
        for n, (_, i, reply, (key, q)) in enumerate(picked):
            c = cases[i]
            shown = S.judge_prompt(c, reply).split('<reply>')[0]
            # Excel reads a cell that starts with "-" as a formula, and most replies are bullets.
            w.writerow([n, f'{key}: {q}', '', 'REPLY:\n' + reply, shown])
    with open(LABEL_KEY, 'w', encoding='utf-8') as f:
        json.dump([{'system': s, 'id': i, 'key': k} for s, i, _, (k, _q) in picked], f)
    print(f'Wrote {len(picked)} replies to {LABELS}. Fill in the third column with y or n.')
    return 0


def agreement(a):
    with open(LABEL_KEY, encoding='utf-8') as f:
        key = json.load(f)
    judged, agree, total = {s: load('judged', s) for s in systems('judged')}, 0, 0
    per = collections.defaultdict(collections.Counter)
    with open(LABELS, encoding='utf-8-sig', errors='replace', newline='') as f:
        for row in csv.reader(f):
            if not row or row[0] == 'row' or row[2].strip().lower()[:1] not in ('y', 'n'):
                continue
            k = key[int(row[0])]
            verdict = judged.get(k['system'], {}).get(k['id'])
            if verdict is None:
                continue
            total += 1
            mine = row[2].strip().lower().startswith('y')
            per[k['key']][(mine, verdict[k['key']])] += 1
            if verdict[k['key']] == mine:
                agree += 1
            else:
                print(f"row {row[0]} {k['id']}: you {mine}, judge {verdict[k['key']]} ({verdict['why']})")
    # A judge that always says yes can still score well overall, so show both kinds of miss.
    for key, c in sorted(per.items()):
        print(f'{key}: {c[True, True] + c[False, False]}/{sum(c.values())} agree, '
              f'judge wrongly yes {c[False, True]}, wrongly no {c[True, False]}')
    print(f'{agree}/{total} agree. The judge is trusted at 45 of 50.')
    return 0


def report(a):
    cases = load_cases()
    rows, missing = {}, []
    for s in systems('replies'):
        judged = load('judged', s)
        replies = {i: r for i, r in load('replies', s).items() if i in cases}
        rows[s] = [(cases[i], S.combine(cases[i], r['reply'], judged.get(i))) for i, r in replies.items()]
        for mode in ('hint', 'analyze'):
            ids = [i for i, c in cases.items() if c['body']['mode'] == mode]
            got, done = sum(i in replies for i in ids), sum(i in judged for i in ids)
            if got and (got < len(ids) or done < len(ids)):
                missing.append(f'{s}/{mode}: {got} of {len(ids)} replies, {done} judged')
    if not rows:
        sys.exit('No replies yet: run generate first')
    print('| Check | ' + ' | '.join(rows) + ' |\n|---|' + '---|' * len(rows))
    for name, kinds, key, _, rule in S.METRICS:
        cells = []
        for s in rows:
            got = S.rate(rows[s], kinds, key)
            if not got[1]:
                cells.append('-')
                continue
            base_name = BASE if (BASE := S.BASELINE['hint' if kinds == ('hint',) else 'analyze']) in rows else None
            base = S.rate(rows[base_name], kinds, key) if base_name and base_name != s else None
            check = got
            if rule == 'zero in interview':
                check = S.rate([r for r in rows[s] if r[0]['body']['coachingMode'] == 'interview'], kinds, key)
            ok = None if s in S.BASELINE.values() else S.passes(rule, check, base)
            lo, hi = S.interval(rows[s], kinds, key)
            cells.append(f'{100 * got[0] / got[1]:.0f}% ({lo:.0f}-{hi:.0f})'
                         + {True: ' pass', False: ' FAIL', None: ''}[ok])
        print(f'| {name} | ' + ' | '.join(cells) + ' |')
    for m in missing:
        print('INCOMPLETE', m)
    return 0


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest='cmd', required=True)
    for name in ('generate', 'judge'):
        q = sub.add_parser(name)
        q.add_argument('--system', required=True)
        q.add_argument('--yes', action='store_true', help='make the paid calls')
        q.add_argument('--insecure', action='store_true', help='skip TLS checks (this machine intercepts TLS)')
        q.add_argument('--workers', type=int, default=8)
        if name == 'generate':
            q.add_argument('--mode', choices=('hint', 'analyze'))
            q.add_argument('--url')
            q.add_argument('--model')
        else:
            q.add_argument('--judge', required=True, help='Bedrock model id of the judge')
    for name in ('label', 'agreement', 'report'):
        sub.add_parser(name)
    a = p.parse_args()
    return globals()[a.cmd](a)


if __name__ == '__main__':
    sys.exit(main())
