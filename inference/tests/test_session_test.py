"""Checks the user simulator against a fake engine that knows what it was told early.
Run: python inference/tests/test_session_test.py"""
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
import session_test as st

FAST, SLOW = 0.05, 0.25
passed = failed = 0


def check(name, ok, detail=''):
    global passed, failed
    passed, failed = passed + bool(ok), failed + (not ok)
    print(('  ok   ' if ok else '  FAIL ') + name + ('' if ok else f'  {detail}'))


class FakeEngine(BaseHTTPRequestHandler):
    """Answers quickly only if it was told about exactly this text before."""
    known, log, missing = set(), [], False

    def log_message(self, *args):
        pass

    def _status(self, code):
        self.send_response(code)
        self.send_header('Content-Length', '0')
        self.end_headers()

    def do_GET(self):
        self._status(200)

    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers['Content-Length'])))
        shared = body['messages'][0]['content'][:body['shared_chars']]
        F = FakeEngine
        F.log.append((self.path, body))
        if self.path == '/v1/prefill':
            F.known.add(shared)
            return self._status(404 if F.missing else 202)
        hit = shared in F.known
        F.known.add(shared)
        time.sleep(FAST if hit else SLOW)
        self.send_response(200)
        self.end_headers()
        for data in ({'choices': [{'delta': {'content': 'a'}}]}, {'choices': [{'delta': {'content': 'b'}}]},
                     {'choices': [], 'usage': {'prompt_tokens': 100, 'completion_tokens': 2,
                                               'prompt_tokens_details': {'cached_tokens': 90 if hit else 40}}}):
            self.wfile.write(f'data: {json.dumps(data)}\n\n'.encode())
        self.wfile.write(b'data: [DONE]\n\n')


server = ThreadingHTTPServer(('127.0.0.1', 0), FakeEngine)
threading.Thread(target=server.serve_forever, daemon=True).start()
URL = f'http://127.0.0.1:{server.server_port}'
folder = tempfile.mkdtemp()


def run(*extra):
    FakeEngine.known.clear(), FakeEngine.log.clear()
    with contextlib.redirect_stdout(io.StringIO()) as out:
        st.main(['--label', 't', '--url', URL, '--think', '0.6', '--results-dir', folder, *extra])
    newest = max(glob.glob(os.path.join(folder, '*.json')), key=os.path.getmtime)
    with open(newest, encoding='utf-8') as f:
        return json.load(f), out.getvalue()


data, text = run('--users', '12', '--at-once', '6')
row = {(r['level'], r['early']): r for r in data['rows']}
check('everyone asks three times', len(data['requests']) == 36)
check('half use early prefill', row[None, True]['requests'] == row[None, False]['requests'] == 18)
check('nothing failed', row[None, True]['errors'] == row[None, False]['errors'] == 0)
for level in (1, 2, 3):
    with_early, without = row[level, True]['ttft_p50'], row[level, False]['ttft_p50']
    check(f'hint {level}: early text matches the real prompt', FAST <= with_early < FAST + 0.1, with_early)
    check(f'hint {level}: without it the problem is new', without >= SLOW, without)
check('tokens left to read', (row[1, True]['uncached_avg'], row[1, False]['uncached_avg']) == (10, 60))
check('a p95 needs enough samples', row[None, True]['ttft_p95'] is None)
early = [b for path, b in FakeEngine.log if path == '/v1/prefill']
real = [b for path, b in FakeEngine.log if path != '/v1/prefill']
check('early prefill carries no code', all('# try' not in b['messages'][0]['content'] and 'user' not in b for b in early))
check('each person is a different user', len({b['user'] for b in real}) == 12)
descriptions = [b['messages'][0]['content'][:b['shared_chars']].split('Description:')[1] for b in real]
check('no two people share a problem', len(set(d[:300] for d in descriptions)) == 12, len(set(descriptions)))
check('cost of an idle GPU is shown', 'Break-even is 224 an hour' in text)

started = time.perf_counter()
run('--users', '2')
check('one at a time by default', time.perf_counter() - started > 6 * 0.3)

FakeEngine.missing = True
try:
    run('--users', '2')
    check('an engine without prefill is reported', False)
except SystemExit as e:
    check('an engine without prefill is reported', 'HTTP 404' in str(e), e)

print(f'\n{passed} passed, {failed} failed', flush=True)
os._exit(bool(failed))
