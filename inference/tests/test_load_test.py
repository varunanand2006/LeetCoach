"""Checks the load tester's numbers against a fake vLLM whose timings are known.
Run: python inference/tests/test_load_test.py"""
import contextlib
import glob
import io
import json
import os
import sys
import tempfile
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import load_test as lt

TTFT, GAP, CHUNKS, TOKENS_PER_CHUNK = 0.2, 0.02, 20, 2
passed = failed = 0


def check(name, ok, detail=''):
    global passed, failed
    passed, failed = passed + bool(ok), failed + (not ok)
    print(('  ok   ' if ok else '  FAIL ') + name + ('' if ok else f'  {detail}'))


class FakeVllm(BaseHTTPRequestHandler):
    protocol_version = 'HTTP/1.1'
    behaviour, seen = 'normal', []

    def log_message(self, *a):
        pass

    def _reply(self, code):
        self.send_response(code)
        self.send_header('Content-Length', '0')
        self.end_headers()

    def do_GET(self):
        self._reply(200)

    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers['Content-Length'])))
        FakeVllm.seen.append((self.headers.get('Authorization'), body))
        if FakeVllm.behaviour == 'http500':
            return self._reply(500)
        self.send_response(200)
        self.send_header('Connection', 'close')
        self.end_headers()
        self.close_connection = True

        def event(data):
            self.wfile.write(f'data: {data if isinstance(data, str) else json.dumps(data)}\n\n'.encode())
            self.wfile.flush()
        # Real vLLM opens with a role-only chunk. It must not count as the first token.
        event({'choices': [{'delta': {'role': 'assistant', 'content': ''}}]})
        time.sleep(TTFT)
        for i in range(CHUNKS):
            if i:
                time.sleep(GAP)
            if FakeVllm.behaviour == 'dropped' and i == 5:
                return
            event({'choices': [{'delta': {'content': 'ab'}}]})
        event({'choices': [], 'usage': {'prompt_tokens': 1000, 'completion_tokens': CHUNKS * TOKENS_PER_CHUNK,
                                        'prompt_tokens_details': {'cached_tokens': 600}}})
        event('[DONE]')


def near(value, target, tolerance):
    return value is not None and abs(value - target) <= tolerance * target


server = ThreadingHTTPServer(('127.0.0.1', 0), FakeVllm)
server.daemon_threads = True
threading.Thread(target=server.serve_forever, daemon=True).start()
URL = f'http://127.0.0.1:{server.server_port}'
os.environ['CLUSTER_API_KEY'] = 'test-key'
backend, router = lt.load_backend()


def run(*extra):
    FakeVllm.seen = []
    with tempfile.TemporaryDirectory() as folder, contextlib.redirect_stdout(io.StringIO()) as output:
        code = lt.main(['--label', 't', '--url', URL, '--results-dir', folder, *extra])
        with open(glob.glob(folder + '/*.json')[0], encoding='utf-8') as f:
            return code, json.load(f), output.getvalue()


print('Measurements')
code, result, _ = run('--concurrency', '1,8', '--seconds', '4', '--ramp', '1')
one, eight = result['levels']
# Sleeps overrun, so compare with the server's real pace: total time bounds throughput.
check('exits cleanly', code == 0)
check('no errors', one['errors'] == eight['errors'] == 0)
check('first token ignores the role-only chunk', TTFT <= one['ttft_p50'] <= TTFT + 0.1, one['ttft_p50'])
check('time per token divides by tokens, not chunks',
      near(one['tpot_p50'], (one['total_p50'] - one['ttft_p50']) / (CHUNKS * TOKENS_PER_CHUNK - 1), 0.05), one['tpot_p50'])
for level in (one, eight):
    n = level['concurrency']
    ideal = n * CHUNKS * TOKENS_PER_CHUNK / level['total_p50']
    check(f'throughput matches {n} in flight', near(level['output_tokens_per_second'], ideal, 0.15),
          (level['output_tokens_per_second'], ideal))
    check(f'request rate matches {n} in flight', near(level['requests_per_second'], n / level['total_p50'], 0.25),
          (level['requests_per_second'], n / level['total_p50']))
check('cached share', abs(one['cached_share'] - 0.6) < 1e-9)
check('nothing marked too slow', one['too_slow_share'] == 0)

print('Requests sent')
auth, body = FakeVllm.seen[0]
check('sends the key', auth == 'Bearer test-key')
check('fixed reply length', body['ignore_eos'] is True and body['max_tokens'] == 128)
check('asks for token counts', body['stream_options'] == {'include_usage': True})
prompts = [json.dumps(b['messages']) for _, b in FakeVllm.seen]
check('every prompt is unique', len(set(prompts)) == len(prompts))
check('result file has no prompts or key', 'messages' not in json.dumps(result) and 'test-key' not in json.dumps(result))

print('Prompt layouts')
rules = lt.Workload(backend, 1, 'rules-first', 'r')
code_first = lt.Workload(backend, 1, 'code-first', 'r')
same_text = code_starts = rules_start = same_problem = True
for i in range(150):
    (mode_a, a, _), (mode_b, b, _) = rules.messages(i), code_first.messages(i)
    a_system, b_system = a[0]['content'], b[0]['content']
    same_problem &= mode_a == mode_b and a[1:] == b[1:]
    same_text &= sorted(a_system) == sorted(b_system)
    rules_start &= a_system.startswith(backend.PROMPT_INTRO)
    code_starts &= b_system.startswith('\n---\nCurrent problem:')
check('same traffic in both layouts', same_problem)
check('same text, only reordered', same_text)
check('rules-first starts with the rules', rules_start)
check('code-first starts with the problem', code_starts)
check('same seed repeats', rules.messages(7) == lt.Workload(backend, 1, 'rules-first', 'r').messages(7))
check('covers all three modes', {rules.messages(i)[0] for i in range(60)} == {'hint', 'dsa', 'feedback'})

print('Failures')
FakeVllm.behaviour = 'dropped'
code, result, _ = run('--concurrency', '2', '--seconds', '1', '--ramp', '0')
level = result['levels'][0]
check('a dropped stream is an error, not a short reply', level['errors'] == level['requests'] > 0, level)
FakeVllm.behaviour = 'http500'
started = time.time()
code, result, output = run('--concurrency', '4,8', '--seconds', '20', '--ramp', '0')
check('stops early when most requests fail', code == 1 and result['aborted'] and len(result['levels']) == 1
      and time.time() - started < 10)
check('says why', 'HTTP 500' in output, output)
FakeVllm.behaviour = 'normal'


def refuses(*argv):
    try:
        with contextlib.redirect_stderr(io.StringIO()):
            lt.main(['--label', 't', *argv])
    except SystemExit as e:
        return bool(e.code)
    return False


check('refuses to send the key over http', refuses('--url', 'http://example.com'))
check('refuses a label with a path in it', refuses('--url', URL, '--label', '../x'))
check('says so when nothing is running', refuses('--url', 'http://127.0.0.1:9'))

print('Percentiles')
check('p50', lt.percentile([4, 1, 3, 2], 50) == 2.5)
check('p95', abs(lt.percentile(list(range(101)), 95) - 95) < 1e-9)
check('empty', lt.percentile([], 50) is None)

print(f'\n{passed} passed, {failed} failed')
sys.exit(1 if failed else 0)
