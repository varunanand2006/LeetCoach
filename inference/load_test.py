"""Load tester for the vLLM cluster. Standard library only, plus the AWS CLI.

    python inference/load_test.py --label baseline-1gpu

Each level keeps a fixed number of requests in flight for a while and measures what
users would feel (time to first token, streaming speed) and what the GPU delivers
(tokens per second). It never starts or stops a GPU.

Prompts come from the real prompt builders and dataset. Two things are deliberately
unlike production, so that runs can be compared with each other:
  - Every reply is exactly --output-tokens long. Otherwise a configuration that happens
    to produce shorter replies looks faster.
  - Every request's code is unique, so a cache hit only ever comes from the shared rules
    or a repeated problem, never from an identical earlier request.
"""
import argparse
import datetime
import json
import os
import random
import re
import ssl
import subprocess
import sys
import threading
import time
import types
import urllib.error
import urllib.parse
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REGION = 'us-east-1'
PROBLEM_POOL = 200
REQUEST_TIMEOUT = 60
# Below this many samples a p95 is just the slowest request, so it isn't printed.
MIN_P95_SAMPLES = 20


# ---------------------------------------------------------------------------
# Workload
# ---------------------------------------------------------------------------

def load_backend():
    # runtime_client only exists inside Lambda.
    runtime = types.ModuleType('runtime_client')
    runtime.post_invocation_result = lambda *a, **k: None
    sys.modules.setdefault('runtime_client', runtime)
    os.environ.setdefault('AWS_DEFAULT_REGION', REGION)
    sys.dont_write_bytecode = True
    sys.path.insert(0, os.path.join(ROOT, 'backend'))
    import inference
    import lambda_function
    return lambda_function, inference


class Workload:
    """Turns a request index into a chat request. The same seed gives the same problems
    and modes in the same order, so two runs send comparable traffic."""

    def __init__(self, backend, seed, layout, run_id, languages=('Python3',)):
        # The rules name the language, so each one is a separate prefix to the cache.
        self.languages = languages
        self.backend, self.seed, self.layout, self.run_id = backend, seed, layout, run_id
        with open(os.path.join(ROOT, 'scripts', 'leetcode_dataset.json'), encoding='utf-8') as f:
            problems = [q for q in json.load(f)['questions'] if q.get('description')]
        self.problems = random.Random(seed).sample(problems, PROBLEM_POOL)

    @staticmethod
    def _code(problem):
        blocks = re.findall(r'```python3?\n(.*?)```', problem.get('solution') or '', re.S | re.I)
        snippets = problem.get('code_snippets') or {}
        return max(blocks, key=len)[:3000] if blocks else snippets.get('python3') or 'class Solution:\n    pass'

    def messages(self, index):
        rng = random.Random(f'{self.seed}-{index}')
        problem = rng.choice(self.problems)
        mode = rng.choice(['hint', 'dsa', 'feedback'])
        # dsa only exists in Learn and feedback only in Interview.
        coaching = {'dsa': 'learn', 'feedback': 'interview'}.get(mode) or rng.choice(['learn', 'practice', 'interview'])
        body = {
            'mode': mode,
            'coachingMode': coaching,
            'hintLevel': rng.randint(1, 3),
            'language': self.languages[index % len(self.languages)],
            'code': f'# attempt {self.run_id}-{index}\n{self._code(problem)}',
            'problem': {
                'difficulty': problem.get('difficulty'),
                'tags': problem.get('topics') or [],
                'description': problem['description'],
            },
            'problemContext': {'hints': problem.get('hints') or [], 'constraints': problem.get('constraints') or []},
        }
        system = self._system_prompt(mode, body)
        messages = [{'role': 'system', 'content': system}, *self.backend.build_messages(body)]
        # Every request is a different user, so only the rules and problems can be reused.
        return mode, messages, {'shared_chars': self.backend.public_chars(system), 'user': f'{self.run_id}-{index}'}

    def _system_prompt(self, mode, body):
        system, _ = self.backend.build_prompt_for_mode(mode, body)
        if self.layout == 'rules-first':
            return system
        # The order used before the cluster work: problem and code above the rules.
        start = system.index('\n---\nCurrent problem:\n')
        reminder = self.backend.CODE_POLICY_REMINDER['interview' if mode == 'feedback' else body['coachingMode']]
        coaching = self.backend.COACHING_REMINDER.get(body['coachingMode'], '') if mode == 'hint' else ''
        tail = coaching + reminder
        assert system.endswith(tail), 'prompt layout changed, update _system_prompt'
        end = len(system) - len(tail)
        return system[start:end] + system[:start] + tail


# ---------------------------------------------------------------------------
# Requests
# ---------------------------------------------------------------------------

class Client:
    def __init__(self, url, key, output_tokens, insecure):
        self.url, self.key, self.output_tokens = url.rstrip('/'), key, output_tokens
        self.context = ssl._create_unverified_context() if insecure else None

    def _open(self, path, body=None, timeout=REQUEST_TIMEOUT):
        request = urllib.request.Request(
            self.url + path,
            data=json.dumps(body).encode() if body else None,
            headers={'Content-Type': 'application/json', 'Authorization': f'Bearer {self.key}'},
        )
        return urllib.request.urlopen(request, timeout=timeout, context=self.context)

    def round_trip(self):
        """Median time for an empty request: the network's share of every TTFT."""
        times = []
        for _ in range(5):
            started = time.perf_counter()
            with self._open('/health', timeout=10) as response:
                response.read()
            times.append(time.perf_counter() - started)
        return sorted(times)[2]

    def send(self, mode, messages, reuse):
        started = time.perf_counter()
        result = {'mode': mode, 'start': started, 'error': None}
        arrivals, usage, finished = [], {}, False
        try:
            with self._open('/v1/chat/completions', {
                'model': 'leetcoach',
                'messages': messages,
                'max_tokens': self.output_tokens,
                'ignore_eos': True,
                'temperature': 0,
                'stream': True,
                'stream_options': {'include_usage': True},
                **reuse,
            }) as response:
                for raw in response:
                    now = time.perf_counter()
                    if now - started > REQUEST_TIMEOUT:
                        raise TimeoutError('request took too long')
                    line = raw.decode('utf-8').strip()
                    if not line.startswith('data:'):
                        continue
                    payload = line[5:].strip()
                    if payload == '[DONE]':
                        finished = True
                        break
                    data = json.loads(payload)
                    if data.get('error'):
                        raise RuntimeError('engine error mid-stream')
                    usage = data.get('usage') or usage
                    if any((c.get('delta') or {}).get('content') for c in data.get('choices') or []):
                        arrivals.append(now)
            if not finished:
                raise RuntimeError('stream ended early')
            if not arrivals or not usage:
                raise RuntimeError('reply had no text or no token counts')
        except urllib.error.HTTPError as e:
            result['error'] = f'HTTP {e.code}'
        except Exception as e:
            result['error'] = f'{type(e).__name__}: {e}'[:200]
        result['end'] = time.perf_counter()
        if result['error']:
            return result
        output = usage['completion_tokens']
        result.update(
            ttft=arrivals[0] - started,
            total=arrivals[-1] - started,
            # Per token, not per chunk: one chunk can carry several tokens.
            tpot=(arrivals[-1] - arrivals[0]) / max(output - 1, 1),
            prompt_tokens=usage['prompt_tokens'],
            cached_tokens=(usage.get('prompt_tokens_details') or {}).get('cached_tokens') or 0,
            output_tokens=output,
            arrivals=arrivals,
        )
        return result


def run_level(client, workload, concurrency, seconds, ramp, first_index):
    """Closed loop: every worker sends its next request as soon as its last one ends."""
    lock, results, state = threading.Lock(), [], {'next': first_index, 'stop': False}
    began = time.perf_counter()
    window = (began + ramp, began + ramp + seconds)

    def worker():
        while True:
            with lock:
                if state['stop'] or time.perf_counter() >= window[1]:
                    return
                index = state['next']
                state['next'] += 1
            result = client.send(*workload.messages(index))
            with lock:
                results.append(result)
                failed = sum(1 for r in results if r['error'])
                if failed >= 10 and failed * 2 > len(results):
                    state['stop'] = True

    threads = [threading.Thread(target=worker, daemon=True) for _ in range(concurrency)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    return results, window, state['stop'], state['next']


# ---------------------------------------------------------------------------
# Results
# ---------------------------------------------------------------------------

def percentile(values, p):
    if not values:
        return None
    values = sorted(values)
    position = (len(values) - 1) * p / 100
    low = int(position)
    high = min(low + 1, len(values) - 1)
    return values[low] + (values[high] - values[low]) * (position - low)


def summarize(results, window, concurrency, give_up_after):
    start, end = window
    # Latency covers requests that began in the window. Throughput counts tokens that
    # arrived in it, so requests cut by either edge still contribute their share.
    measured = [r for r in results if start <= r['start'] < end]
    good = [r for r in measured if not r['error']]
    tokens = finished = 0
    for r in results:
        if r['error']:
            continue
        tokens += r['output_tokens'] * sum(start <= t < end for t in r['arrivals']) / len(r['arrivals'])
        finished += start <= r['end'] < end
    prompt = sum(r['prompt_tokens'] for r in good)

    def stat(key, p):
        return percentile([r[key] for r in good], p)

    return {
        'concurrency': concurrency,
        'requests': len(measured),
        'errors': len(measured) - len(good),
        'error_kinds': sorted({r['error'] for r in measured if r['error']}),
        'requests_per_second': finished / (end - start),
        'output_tokens_per_second': tokens / (end - start),
        'ttft_p50': stat('ttft', 50), 'ttft_p95': stat('ttft', 95),
        'tpot_p50': stat('tpot', 50), 'tpot_p95': stat('tpot', 95),
        'total_p50': stat('total', 50), 'total_p95': stat('total', 95),
        'prompt_tokens_avg': prompt / len(good) if good else None,
        'cached_share': sum(r['cached_tokens'] for r in good) / prompt if prompt else None,
        # The router gives up at this point and sends the request to Bedrock.
        'too_slow_share': sum(r['ttft'] > give_up_after for r in good) / len(good) if good else None,
    }


HEADER = (f"{'in flight':>9} {'requests':>8} {'errors':>6} {'req/s':>6} {'tok/s':>7} "
          f"{'TTFT p50':>9} {'p95':>7} {'ms/tok':>7} {'reply p50':>9} {'cached':>7} {'too slow':>8}")


def table_row(s):
    def show(value, form):
        return '-' if value is None else form.format(value)
    p95 = s['ttft_p95'] if s['requests'] - s['errors'] >= MIN_P95_SAMPLES else None
    return (f"{s['concurrency']:>9} {s['requests']:>8} {s['errors']:>6} {s['requests_per_second']:>6.2f} "
            f"{s['output_tokens_per_second']:>7.0f} {show(s['ttft_p50'], '{:.2f}s'):>9} {show(p95, '{:.2f}s'):>7} "
            f"{show(s['tpot_p50'] and s['tpot_p50'] * 1000, '{:.1f}'):>7} {show(s['total_p50'], '{:.2f}s'):>9} "
            f"{show(s['cached_share'], '{:.0%}'):>7} {show(s['too_slow_share'], '{:.0%}'):>8}")


# ---------------------------------------------------------------------------
# Finding the cluster
# ---------------------------------------------------------------------------

def aws(*args, insecure):
    command = ['aws', *args, '--region', REGION, '--output', 'json'] + (['--no-verify-ssl'] if insecure else [])
    done = subprocess.run(command, capture_output=True, text=True, encoding='utf-8')
    if done.returncode:
        raise SystemExit(f"aws {args[0]} {args[1]} failed: {done.stderr.strip().splitlines()[-1]}")
    return json.loads(done.stdout)


def find_cluster(stack, insecure):
    """URL, key and live configuration, read from AWS so a result can't be mislabelled."""
    details = aws('cloudformation', 'describe-stacks', '--stack-name', stack, insecure=insecure)['Stacks'][0]
    outputs = {o['OutputKey']: o['OutputValue'] for o in details['Outputs']}
    parameters = {p['ParameterKey']: p['ParameterValue'] for p in details['Parameters']}
    key = aws('secretsmanager', 'get-secret-value', '--secret-id', outputs['ApiKeySecretArn'], insecure=insecure)
    group = aws('cloudformation', 'describe-stack-resource', '--stack-name', stack,
                '--logical-resource-id', 'TargetGroup', insecure=insecure)
    targets = aws('elbv2', 'describe-target-health', '--target-group-arn',
                  group['StackResourceDetail']['PhysicalResourceId'], insecure=insecure)
    return outputs['ClusterUrl'], key['SecretString'], {
        'healthy_gpus': sum(t['TargetHealth']['State'] == 'healthy' for t in targets['TargetHealthDescriptions']),
        **{k: parameters.get(k) for k in ('ModelId', 'ModelRevision', 'VllmImage', 'PrefixCaching')},
    }


def parse_args(argv):
    parser = argparse.ArgumentParser(description='Load test the vLLM cluster.')
    parser.add_argument('--label', required=True, help='names the result file, e.g. baseline-1gpu')
    parser.add_argument('--concurrency', default='1,4,8,16,32', help='requests in flight at each level')
    parser.add_argument('--seconds', type=float, default=30, help='measured time per level')
    parser.add_argument('--ramp', type=float, default=5, help='time discarded at the start of each level')
    parser.add_argument('--output-tokens', type=int, default=128)
    parser.add_argument('--layout', choices=['rules-first', 'code-first'], default='rules-first',
                        help='code-first is the old prompt order, which the prefix cache cannot reuse')
    parser.add_argument('--seed', type=int, default=1)
    parser.add_argument('--stack', default='leetcoach-inference')
    parser.add_argument('--url', help='skip AWS and test this URL, with the key in CLUSTER_API_KEY')
    parser.add_argument('--insecure', action='store_true', help="don't verify TLS (this machine intercepts it)")
    parser.add_argument('--results-dir', default=os.path.join(ROOT, 'inference', 'results'))
    args = parser.parse_args(argv)
    if not re.fullmatch(r'[\w.-]+', args.label):
        parser.error('--label can only use letters, numbers, dots, dashes and underscores')
    try:
        args.levels = [int(c) for c in args.concurrency.split(',')]
    except ValueError:
        parser.error('--concurrency must be numbers separated by commas')
    if not all(1 <= c <= 128 for c in args.levels):
        parser.error('--concurrency levels must be between 1 and 128')
    if args.seconds <= 0 or args.ramp < 0 or args.output_tokens < 2:
        parser.error('--seconds must be positive, --ramp not negative, --output-tokens at least 2')
    if args.url and urllib.parse.urlparse(args.url).hostname not in ('localhost', '127.0.0.1') \
            and not args.url.startswith('https://'):
        parser.error('--url must be https, because requests carry the API key')
    return args


def main(argv=None):
    args = parse_args(argv)
    if args.url:
        url, key, cluster = args.url, os.environ.get('CLUSTER_API_KEY', ''), {}
    else:
        url, key, cluster = find_cluster(args.stack, args.insecure)
    client = Client(url, key, args.output_tokens, args.insecure)
    try:
        round_trip = client.round_trip()
    except Exception as e:
        raise SystemExit(f'The cluster is not answering its health check ({e}). Is a GPU running?')

    backend, router = load_backend()
    started = datetime.datetime.now()
    run_id = started.strftime('%Y%m%d-%H%M%S')
    workload = Workload(backend, args.seed, args.layout, run_id)
    print(f"{args.label}: {cluster or url}\nlayout {args.layout}, {args.output_tokens} tokens per reply, "
          f"network round trip {round_trip * 1000:.0f} ms, "
          f"about {len(args.levels) * (args.seconds + args.ramp) / 60:.1f} minutes\n\n{HEADER}")

    levels, raw, index, aborted = [], [], 0, False
    try:
        for concurrency in args.levels:
            results, window, aborted, index = run_level(
                client, workload, concurrency, args.seconds, args.ramp, index)
            summary = summarize(results, window, concurrency, router.READ_TIMEOUT)
            levels.append(summary)
            print(table_row(summary), flush=True)
            for r in results:
                raw.append({'concurrency': concurrency, 'start_offset': r['start'] - window[0],
                            **{k: v for k, v in r.items() if k not in ('arrivals', 'start', 'end')}})
            if aborted:
                kinds = sorted({r['error'] for r in results if r['error']})
                print(f"Stopped early, most requests are failing: {', '.join(kinds)}")
                break
    except KeyboardInterrupt:
        aborted = True
        print('Interrupted. Keeping the finished levels.')

    os.makedirs(args.results_dir, exist_ok=True)
    path = os.path.join(args.results_dir, f'{args.label}-{run_id}.json')
    with open(path, 'w', encoding='utf-8') as f:
        json.dump({
            'label': args.label, 'started': started.isoformat(timespec='seconds'), 'aborted': aborted,
            'cluster': cluster, 'round_trip': round_trip,
            'settings': {k: getattr(args, k) for k in ('layout', 'output_tokens', 'seconds', 'ramp', 'seed')},
            'levels': levels, 'requests': raw,
        }, f, indent=1)
    print(f'\nSaved {path}')
    if not args.url:
        print('Any GPU you started is still running. Set its capacity to 0 when you finish.')
    return 1 if aborted else 0


if __name__ == '__main__':
    sys.exit(main())
