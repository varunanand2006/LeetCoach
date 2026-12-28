"""Cluster routing, Bedrock fallback and prompt layout, against a real local HTTP
server standing in for vLLM.

Run from anywhere:  python backend/tests/test_inference_routing.py
No AWS credentials, GPU or network needed.
"""
import io, json, os, sys, threading, time, types, urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

os.environ.setdefault('AWS_DEFAULT_REGION', 'us-east-1')
os.environ['GOOGLE_CLIENT_ID'] = 'test-client'
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
_rc = types.ModuleType('runtime_client')
_rc.post_invocation_result = lambda *a, **k: None
sys.modules['runtime_client'] = _rc

import inference as I
import lambda_function as L

results = []


def check(name, got, want=True):
    ok = got == want
    results.append(ok)
    print(f"{'PASS' if ok else 'FAIL'}  {name}" + ('' if ok else f"\n        got={got!r} want={want!r}"))


class FakeVLLM(BaseHTTPRequestHandler):
    behaviour, health, hits, probes, last, seen = 'ok', 200, 0, 0, None, []

    def log_message(self, *a):
        pass

    def do_GET(self):
        FakeVLLM.probes += 1
        self.send_response(FakeVLLM.health)
        self.end_headers()

    def do_POST(self):
        F = FakeVLLM
        F.hits += 1
        body = json.loads(self.rfile.read(int(self.headers['Content-Length'])))
        F.last = {'path': self.path, 'auth': self.headers['Authorization'], 'body': body}
        F.seen.append(F.last)
        if F.behaviour in ('500', '400'):
            self.send_response(int(F.behaviour))
            self.end_headers()
            return
        self.send_response(200)
        self.end_headers()

        def send(obj):
            self.wfile.write(f'data: {obj if isinstance(obj, str) else json.dumps(obj)}\n\n'.encode())
            self.wfile.flush()

        delta = lambda **d: {'choices': [{'delta': d}]}
        try:
            send(delta(role='assistant', content=''))
            if F.behaviour == 'hang':
                time.sleep(1.2)
            if F.behaviour == 'empty':
                return send('[DONE]')
            send(delta(content='clus'))
            if F.behaviour == 'drop':
                return
            if F.behaviour == 'error':
                return send({'error': {'message': 'boom'}})
            if F.behaviour == 'slow':
                for _ in range(20):
                    time.sleep(0.05)
                    send(delta(content='.'))
            send(delta(content='ter é'))
            send('[DONE]')
        except OSError:
            pass  # the client gave up, which is what several cases test


server = ThreadingHTTPServer(('127.0.0.1', 0), FakeVLLM)
threading.Thread(target=server.serve_forever, daemon=True).start()


class FakeBedrock:
    calls = []

    def invoke_model_with_response_stream(self, modelId, body):
        self.calls.append((modelId, json.loads(body)))
        event = {'type': 'content_block_delta', 'delta': {'type': 'text_delta', 'text': 'bedrock'}}
        return {'body': [{'chunk': {'bytes': json.dumps(event).encode()}}]}


refunds, sent = [], []


def fake_stream(invoke_id, chunks):
    for c in chunks:
        sent.append(c)


L.bedrock = FakeBedrock()
L._stream_to_runtime = fake_stream
L.check_and_update_usage = lambda user, cost=1: L.BUCKET_FREE
L.refund_usage = lambda *a: refunds.append(a)
L.get_problem_context = lambda slug: {'hints': ['OFFICIAL'], 'constraints': ['n <= 10^5']}

_real_urlopen = urllib.request.urlopen


def fake_urlopen(req, *a, **k):
    if 'oauth2.googleapis.com' in getattr(req, 'full_url', str(req)):
        return io.BytesIO(json.dumps({'aud': 'test-client', 'sub': '1'}).encode())
    return _real_urlopen(req, *a, **k)


urllib.request.urlopen = fake_urlopen


def reset(behaviour='ok', health=200, enabled=True):
    FakeVLLM.behaviour, FakeVLLM.health = behaviour, health
    FakeVLLM.hits = FakeVLLM.probes = 0
    FakeBedrock.calls.clear()
    I.URL, I.API_KEY, I.ENABLED = f'http://127.0.0.1:{server.server_port}', 'k', enabled
    I.HEALTH_TIMEOUT, I.READ_TIMEOUT, I.TOTAL_TIMEOUT = 1, 0.6, 40
    I._health.update(up=False, until=0.0)


def ask(mode='hint', **body):
    refunds.clear()
    sent.clear()
    L.handler(
        {'headers': {'authorization': 'Bearer t'},
         'body': json.dumps({'mode': mode, 'code': 'x = 1', 'problem': {'description': 'P'}, **body})},
        types.SimpleNamespace(aws_request_id='r'))
    return ''.join(sent)


# --- Routing ----------------------------------------------------------------
for mode in ('hint', 'dsa', 'feedback'):
    reset()
    check(f'{mode}: healthy cluster answers', ask(mode), 'cluster é')
    check(f'{mode}: Bedrock not called', FakeBedrock.calls, [])
req = FakeVLLM.last
check('request path', req['path'], '/v1/chat/completions')
check('API key sent', req['auth'], 'Bearer k')
check('roles', [m['role'] for m in req['body']['messages']], ['system', 'user'])

for mode in ('chat', 'analyze', 'optimize', 'review'):
    reset()
    check(f'{mode}: stays on Bedrock', (ask(mode), FakeVLLM.hits, FakeVLLM.probes), ('bedrock', 0, 0))
reset()
check('diagram: stays on Bedrock', (ask('hint', wantsDiagram=True), FakeVLLM.hits), ('bedrock', 0))
reset(enabled=False)
check('flag off: no contact with cluster', (ask(), FakeVLLM.probes), ('bedrock', 0))

# --- Fallback before the first token ----------------------------------------
reset(health=503)
check('scaled to zero -> Bedrock', (ask(), FakeVLLM.hits, refunds), ('bedrock', 0, []))
ask()
check('down result is cached', FakeVLLM.probes, 1)
FakeVLLM.health = 200
I._health['until'] = 0
check('recovers once the cache expires', ask(), 'cluster é')

for behaviour in ('500', 'hang', 'empty'):
    reset(behaviour)
    check(f'{behaviour} -> Bedrock, no refund', (ask(), refunds), ('bedrock', []))
    check(f'{behaviour} marks the cluster down', I._health['up'], False)
reset('400')
check('400 -> Bedrock', ask(), 'bedrock')
check('400 leaves the cluster up', I._health['up'], True)
reset()
I.URL = 'http://127.0.0.1:1'
check('unreachable -> Bedrock', ask(), 'bedrock')

# --- Failure after the first token ------------------------------------------
for behaviour in ('drop', 'error'):
    reset(behaviour)
    out = ask()
    check(f'{behaviour}: partial then error', (out.startswith('clus'), 'internal_error' in out), (True, True))
    check(f'{behaviour}: refunded once', refunds, [('1', 1, L.BUCKET_FREE)])
    check(f'{behaviour}: not re-answered by Bedrock', FakeBedrock.calls, [])
reset('slow')
I.TOTAL_TIMEOUT = 0.3
ask()
check('total time limit refunds', len(refunds), 1)

# --- What the engine may reuse ----------------------------------------------
reset()
ask(code='SECRET', problem={'description': 'PUBLIC'}, submissionResult={'status': 'Wrong Answer', 'input': 'MINE'})
body = FakeVLLM.last['body']
system = body['messages'][0]['content']
shared, private = system[:body['shared_chars']], system[body['shared_chars']:]
check('rules, problem and official hints are shared',
      all(x in shared for x in (L.PROMPT_INTRO, 'PUBLIC', 'OFFICIAL')))
check('code and submission are private', [x in shared for x in ('SECRET', 'MINE')], [False, False])
check('the private part starts at the code', private.startswith(L.CODE_MARKER) and 'SECRET' in private)

ask(code='SECRET', problem={'description': f'before {L.CODE_MARKER} after'})
body = FakeVLLM.last['body']
check('an imitated marker only shares less',
      body['messages'][0]['content'][:body['shared_chars']].endswith('before '))
check('a prompt without the marker shares nothing', L.public_chars('anything'), 0)


def sent_user(user_id):
    list(I.try_stream('hint', 's', [], 5, 1, user_id))
    return FakeVLLM.last['body'].get('user')


ana = sent_user('118260042345')
check('user ID is scrambled', ana and '118260042345' not in json.dumps(FakeVLLM.last['body']))
check('same user, same ID', sent_user('118260042345'), ana)
check('users are told apart', sent_user('118260042346') != ana)
check('no user, no ID', sent_user(None), None)
I.API_KEY = 'other'
check('the scramble depends on the key', sent_user('118260042345') != ana)
I.API_KEY = 'k'

# --- Bedrock parameters -----------------------------------------------------
reset(enabled=False)
ask()
check('Haiku 4.5: no thinking field', 'thinking' in FakeBedrock.calls[-1][1], False)
saved, L.HAIKU_MODEL_ID = L.HAIKU_MODEL_ID, 'us.anthropic.claude-haiku-5-5'
ask()
check('Haiku 5.5: thinking off', FakeBedrock.calls[-1][1].get('thinking'), {'type': 'disabled'})
L.HAIKU_MODEL_ID = saved

# --- Early prefill: reading the problem when the panel opens -----------------
charges = []
L.check_and_update_usage = lambda user, cost=1: charges.append(cost) or L.BUCKET_FREE
PROBLEM = {'difficulty': 'Easy', 'tags': ['Array'], 'description': 'Sum two numbers. n <= 105'}
for coaching, modes in (('learn', ['hint', 'dsa']), ('practice', ['hint']), ('interview', ['hint', 'feedback'])):
    same = {'problem': PROBLEM, 'language': 'Python3', 'slug': 'two-sum', 'coachingMode': coaching, 'hintLevel': 2}
    reset()
    FakeVLLM.seen.clear()
    check(f'prefill/{coaching}: accepted', ask('prefill', **same), '{"prefill": true}')
    early = [r['body'] for r in FakeVLLM.seen]
    check(f'prefill/{coaching}: only the prefill endpoint', {r['path'] for r in FakeVLLM.seen}, {'/v1/prefill'})
    check(f'prefill/{coaching}: one per button', len(early), len(modes))
    check(f'prefill/{coaching}: free, and never Bedrock', (charges, FakeBedrock.calls), ([], []))
    for mode, sent_early in zip(modes, early):
        ask(mode, code='SECRET', submissionResult={'status': 'Wrong Answer', 'input': 'MINE'}, **same)
        real, n = FakeVLLM.last['body'], sent_early['shared_chars']
        check(f'prefill/{coaching}/{mode}: exactly the text the click needs',
              (n, sent_early['messages'][0]['content'][:n]), (real['shared_chars'], real['messages'][0]['content'][:n]))
    charges.clear()
reset(enabled=False)
check('prefill: off with the cluster', (ask('prefill', **same), FakeVLLM.hits, FakeVLLM.probes), ('{"prefill": false}', 0, 0))
reset(health=503)
check('prefill: cluster down', (ask('prefill', **same), FakeVLLM.hits), ('{"prefill": false}', 0))
reset('500')
check('prefill: failing leaves the cluster up', (ask('prefill', **same), I._health['up']), ('{"prefill": false}', True))
reset()
check('prefill: nothing to read without a problem', (ask('prefill', problem=None), FakeVLLM.hits), ('{"prefill": false}', 0))
L.check_and_update_usage = lambda user, cost=1: L.BUCKET_FREE

# --- Prompt layout: rules -> problem -> code --------------------------------
for mode in ('hint', 'analyze', 'dsa', 'optimize', 'feedback', 'review', 'chat'):
    def build(desc='DESC', code='CODE', **kw):
        return L.build_prompt_for_mode(mode, {
            'problem': {'description': desc}, 'code': code, 'hintLevel': 1, 'language': 'Python',
            'coachingMode': 'learn', 'problemContext': {'hints': ['OFFICIAL'], 'constraints': ['LIMITS']},
            **kw})[0]
    p = build()
    where = [p.index(x) for x in ('---\nCurrent problem', 'DESC', 'CODE')]
    check(f'{mode}: problem then code', where, sorted(where))
    shared = os.path.commonprefix([p, build('OTHER', 'ELSE')])
    check(f'{mode}: every rule is in the shared prefix', shared.endswith('- Description: '))
    check(f'{mode}: code edits keep the problem cached',
          'DESC' in os.path.commonprefix([p, build(code='ELSE')]))
    check(f'{mode}: official hints only in hint mode', 'OFFICIAL' in p, mode == 'hint')
    check(f'{mode}: no placeholders left', '{language}' in p or '{hint_level}' in p, False)
    if mode != 'review':
        for cm in ('learn', 'practice', 'interview'):
            q = build(coachingMode=cm, wantsDiagram=True)
            policy = 'interview' if mode == 'feedback' else cm
            check(f'{mode}/{cm}: policy present and restated last',
                  L.CODE_POLICY[policy] in q and q.endswith(L.CODE_POLICY_REMINDER[policy]))
            coached = mode in ('hint', 'analyze', 'chat') and cm != 'learn'
            check(f'{mode}/{cm}: coaching mode restated only where it applies',
                  any(r in q for r in L.COACHING_REMINDER.values()), coached)

server.shutdown()
print(f"\n{sum(results)}/{len(results)} passed")
sys.exit(0 if all(results) else 1)
