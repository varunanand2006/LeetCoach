"""Runs LeetCoach's real handler against the real engine, all on this computer:

    python inference/local_check.py

Needs engine/ set up with `uv sync`, or `--image NAME` to test a built container instead. AWS and Google are stand-ins, so nothing is deployed,
charged or sent anywhere.
"""
import argparse
import io
import json
import os
import re
import subprocess
import sys
import time
import types
import urllib.request

import export_rules
import load_test

ENGINE = os.path.join(load_test.ROOT, 'engine')
# Not rules.json, which holds the full set.
RULES = os.path.join(ENGINE, 'results', 'local_check_rules.json')
PORT, KEY = 8017, 'local-check'
URL = f'http://127.0.0.1:{PORT}'
failures = []

PROBLEM = {'difficulty': 'Easy', 'tags': ['Array', 'Hash Table'], 'description': (
    'Given an array of integers nums and an integer target, return indices of the two numbers such that they '
    'add up to target. You may assume that each input would have exactly one solution, and you may not use the '
    'same element twice. You can return the answer in any order.')}
CODE = '''class Solution:
    def twoSum(self, nums, target):
        for i in range(len(nums)):
            for j in range(i + 1, len(nums)):
                if nums[i] + nums[j] == target:
                    return [i, j]
'''


def check(name, ok):
    print(('  ok    ' if ok else '  FAIL  ') + name)
    if not ok:
        failures.append(name)


def metric(name):
    text = urllib.request.urlopen(f'{URL}/metrics').read().decode()
    return sum(float(v) for v in re.findall(rf'^{name}(?:{{.*}})? (\S+)$', text, re.M))


def start_container(image):
    subprocess.run(['docker', 'run', '--rm', '-d', '--name', 'leetcoach-local-check', '-p', f'127.0.0.1:{PORT}:8000',
                    '-e', f'ENGINE_API_KEY={KEY}', '-v', 'leetcoach-models:/models', image], check=True)
    while True:
        try:
            urllib.request.urlopen(f'{URL}/health', timeout=1)
            return lambda: subprocess.run(['docker', 'stop', '-t', '20', 'leetcoach-local-check'], check=True)
        except OSError:
            alive = subprocess.run(['docker', 'inspect', 'leetcoach-local-check'], capture_output=True)
            if alive.returncode:
                raise SystemExit('the container stopped before it was ready')
            time.sleep(1)


def start_engine():
    folder = ('Scripts', 'python.exe') if os.name == 'nt' else ('bin', 'python')
    command = [os.path.join(ENGINE, '.venv', *folder), '-m', 'engine.server', '--port', str(PORT), '--pin', RULES]
    process = subprocess.Popen(command, cwd=ENGINE, env={**os.environ, 'ENGINE_API_KEY': KEY})
    while True:
        try:
            urllib.request.urlopen(f'{URL}/health', timeout=1)
            return lambda: (process.terminate(), process.wait())
        except OSError:
            if process.poll() is not None:
                raise SystemExit('the engine failed to start')
            time.sleep(0.5)


class FakeBedrock:
    def invoke_model_with_response_stream(self, **request):
        event = {'type': 'content_block_delta', 'delta': {'type': 'text_delta', 'text': 'BEDROCK'}}
        return {'body': [{'chunk': {'bytes': json.dumps(event).encode()}}]}


def connect(backend, inference):
    """Point the handler at the engine, and replace everything that would leave this computer."""
    real_open = urllib.request.urlopen

    def fake_google(request, *args, **kwargs):
        address = getattr(request, 'full_url', request)
        if 'oauth2.googleapis.com' in address:
            # The test's token is the user's ID.
            token = address.split('=')[-1]
            return io.BytesIO(json.dumps({'aud': backend.GOOGLE_CLIENT_ID, 'sub': token}).encode())
        return real_open(request, *args, **kwargs)

    urllib.request.urlopen = fake_google
    backend.GOOGLE_CLIENT_ID = 'local'
    backend.bedrock = FakeBedrock()
    backend.check_and_update_usage = lambda user, cost=1: backend.BUCKET_FREE
    backend.refund_usage = lambda *args: failures.append('a prompt was refunded')
    backend.get_problem_context = lambda slug: {'hints': ['Look up what is missing.'], 'constraints': ['2 <= n <= 10^4']}
    # Set directly, because the environment setting only accepts https.
    inference.URL, inference.API_KEY, inference.ENABLED = URL, KEY, True
    # A CPU can need longer than production's 8 seconds to read a prompt it has nothing cached for.
    inference.READ_TIMEOUT = 30


def ask(backend, user, mode='hint', code=CODE, language='Python3', **extra):
    """(reply, seconds to first token) from the same handler AWS runs."""
    started, first, chunks = time.perf_counter(), [], []

    def collect(_, stream):
        for chunk in stream:
            first.append(time.perf_counter() - started)
            chunks.append(chunk)

    backend._stream_to_runtime = collect
    backend.handler({'headers': {'authorization': f'Bearer {user}'}, 'body': json.dumps({
        'mode': mode, 'code': code, 'language': language, 'problem': PROBLEM, 'coachingMode': 'practice',
        'hintLevel': 1, 'slug': 'two-sum', **extra})}, types.SimpleNamespace(aws_request_id='local'))
    return ''.join(chunks), first[0]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--image', help='test this Docker image instead of the code in engine/')
    args = parser.parse_args()
    backend, inference = load_test.load_backend()
    os.makedirs(os.path.dirname(RULES), exist_ok=True)
    with open(RULES, 'w', encoding='utf-8') as f:
        # Only what the requests below use, to start faster.
        json.dump(export_rules.rules(backend, ['Python3', 'Java'], [('hint', 'practice', 1)]), f)
    started = time.perf_counter()
    stop_engine = start_container(args.image) if args.image else start_engine()
    print(f'engine ready in {time.perf_counter() - started:.0f}s\n')
    try:
        connect(backend, inference)
        edited = CODE.replace('return [i, j]', 'return [j, i]')
        steps = [('ana, first request ever', 'ana', {}), ('ben, same problem and code', 'ben', {}),
                 ('ana, after editing a line', 'ana', {'code': edited}), ('eve, in Java', 'eve', {'language': 'Java'}),
                 ('eve, in Rust (not preloaded)', 'eve', {'language': 'Rust'})]
        reused, early = [], -1
        print(f'{"request":<30} {"prompt":>6} {"reused":>6} {"first token":>12}')
        for name, user, extra in steps:
            before = metric('engine_prompt_tokens_total'), metric('engine_reused_tokens_total'), metric('engine_requests_total')
            reply, seconds = ask(backend, user, **extra)
            # The engine counts a request just after sending its last token.
            deadline = time.monotonic() + 3
            while metric('engine_requests_total') == before[2]:
                if time.monotonic() > deadline:
                    raise SystemExit(f'{name}: the engine never answered, the handler said {reply!r}')
                time.sleep(0.05)
            prompt = metric('engine_prompt_tokens_total') - before[0]
            reused.append(metric('engine_reused_tokens_total') - before[1])
            print(f'{name:<30} {prompt:>6.0f} {reused[-1]:>6.0f} {seconds:>11.2f}s   {reply[:70]!r}')
            check('answered by the engine', reply not in ('', 'BEDROCK'))
        print()
        ana, ben, ana_edited, java, _ = reused
        check('the very first request reuses the preloaded rules', ana > 0)
        check('another user also reuses the problem', ben > ana)
        check('editing code reuses your own unchanged lines', ana_edited > ben)
        check('Java rules were preloaded too', java > 0)
        # Someone opens a problem nobody has seen, then asks for a hint.
        other = {'difficulty': 'Easy', 'tags': ['String'], 'description': (
            'Given a string s containing just the characters of three kinds of brackets, determine if the input '
            'string is valid. Open brackets must be closed by the same type, and in the correct order. ' * 2)}
        check('opening the panel is accepted', ask(backend, 'zoe', 'prefill', problem=other)[0] == '{"prefill": true}')
        deadline = time.monotonic() + 20
        while metric('engine_prefilled_tokens_total') == 0 or metric('engine_prefilled_tokens_total') != early:
            early = metric('engine_prefilled_tokens_total')
            if time.monotonic() > deadline:
                raise SystemExit('the engine never read the problem early')
            time.sleep(1)
        before = metric('engine_reused_tokens_total'), metric('engine_requests_total')
        _, seconds = ask(backend, 'zoe', problem=other)
        while metric('engine_requests_total') == before[1]:
            time.sleep(0.05)
        gained = metric('engine_reused_tokens_total') - before[0]
        print(f'zoe, after opening the panel: {early:.0f} tokens read early, {gained:.0f} reused, {seconds:.2f}s')
        check('the first hint finds the problem already read', gained >= ana + early)
        served = metric('engine_requests_total')
        check('analyze stays on Bedrock', ask(backend, 'ana', 'analyze')[0] == 'BEDROCK')
        check('diagrams stay on Bedrock', ask(backend, 'ana', wantsDiagram=True)[0] == 'BEDROCK')
        check('the engine never saw those two', metric('engine_requests_total') == served)
        inference.ENABLED = False
        check('switched off, everything uses Bedrock', ask(backend, 'ana')[0] == 'BEDROCK')
        inference.ENABLED = True
        inference._health.update(up=True, until=time.monotonic() + 60)
    finally:
        stop_engine()
    # The router still believes the engine is up, like in the seconds after a real crash.
    reply, seconds = ask(backend, 'ana')
    check(f'engine gone, Bedrock answers instead ({seconds:.1f}s)', reply == 'BEDROCK')
    print('\nFAILED: ' + '; '.join(failures) if failures else '\nEverything passed.')
    sys.exit(bool(failures))


if __name__ == '__main__':
    main()
