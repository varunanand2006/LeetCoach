"""Acts like real LeetCoach users, to measure quiet traffic and early prefill.

    python inference/session_test.py --label sparse --at-once 1
    python inference/session_test.py --label busy --at-once 8

load_test.py asks how much the GPU can take. This asks what one person feels. Each simulated
user opens a problem nobody has opened yet, thinks, then asks for hint 1, 2 and 3 while editing
their code. Every other user's panel announces the problem early, so both kinds run under the same
conditions, and each is compared with the other rather than with an earlier run.

Thinking time is a few seconds instead of minutes. That changes nothing for the engine, whose
cache has no time limit. It does hide what long gaps do outside it, like a Lambda going cold.
Times are from this computer to the engine, so they include the network. Never starts a GPU.
"""
import argparse
import datetime
import json
import os
import random
import threading
import time
import urllib.error

import load_test as lt

GPU_PER_HOUR = 0.85
BEDROCK_PER_PROMPT = 0.0038
ENGINE_READS = 0.3  # seconds the engine needs, at most, to read a problem early on a GPU


class User:
    """One person on one problem, in one coaching mode."""

    def __init__(self, workload, index):
        self.backend, self.id = workload.backend, f'{workload.run_id}-{index}'
        self.rng = random.Random(f'{workload.seed}-user-{index}')
        # Pairs of users, one of each kind, share a mode but never a problem.
        problem = workload.problems[index % len(workload.problems)]
        self.code = workload._code(problem)
        self.body = {
            'mode': 'hint', 'language': 'Python3', 'coachingMode': ('learn', 'practice', 'interview')[index // 2 % 3],
            'problem': {'difficulty': problem.get('difficulty'), 'tags': problem.get('topics') or [],
                        'description': problem['description']},
            'problemContext': {'hints': problem.get('hints') or [], 'constraints': problem.get('constraints') or []},
        }

    def _prompt(self, level, code):
        body = {**self.body, 'hintLevel': level, 'code': code}
        system, _ = self.backend.build_prompt_for_mode('hint', body)
        return [{'role': 'system', 'content': system}, *self.backend.build_messages(body)], self.backend.public_chars(system)

    def early(self, level):
        messages, shared = self._prompt(level, '')
        return {'messages': messages[:1], 'shared_chars': shared}

    def hint(self, level):
        # An edit near the end, so asking again reuses most of their own code.
        messages, shared = self._prompt(level, f'# {self.id}\n{self.code}\n# try {level}')
        return messages, {'shared_chars': shared, 'user': self.id}


def session(client, user, early, think, stop):
    """Open the panel, then ask for three hints. Returns one result per hint."""
    results = []
    for level in (1, 2, 3):
        # The panel announces the problem when it opens, and the next level after each hint.
        if early:
            try:
                client._open('/v1/prefill', user.early(level), timeout=10).close()
            except urllib.error.HTTPError as e:
                raise SystemExit(f'early prefill was refused with HTTP {e.code}. Is this our engine, and up to date?')
        if stop.wait(user.rng.uniform(0.5, 1.5) * think):
            break
        result = client.send('hint', *user.hint(level))
        results.append({**result, 'level': level, 'early': early})
    return results


def run(client, workload, at_once, users, think):
    """`at_once` people at a time, until `users` have come and gone."""
    lock, results, waiting, stop, failures = threading.Lock(), [], list(range(users))[::-1], threading.Event(), []

    def seat():
        while not stop.is_set():
            with lock:
                if not waiting:
                    return
                index = waiting.pop()
            try:
                made = session(client, User(workload, index), index % 2 == 1, think, stop)
            except BaseException as e:
                failures.append(e)
                stop.set()
                return
            with lock:
                results.extend(made)

    threads = [threading.Thread(target=seat, daemon=True) for _ in range(at_once)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    if failures:
        raise failures[0]
    return results


def summarize(results):
    rows = []
    for level in (1, 2, 3, None):
        for early in (False, True):
            group = [r for r in results if r['early'] == early and level in (None, r['level'])]
            good = [r for r in group if not r['error']]
            prompt = sum(r['prompt_tokens'] for r in good)
            rows.append({
                'level': level, 'early': early, 'requests': len(group), 'errors': len(group) - len(good),
                'ttft_p50': lt.percentile([r['ttft'] for r in good], 50),
                'ttft_p95': lt.percentile([r['ttft'] for r in good], 95) if len(good) >= lt.MIN_P95_SAMPLES else None,
                'total_p50': lt.percentile([r['total'] for r in good], 50),
                'uncached_avg': (prompt - sum(r['cached_tokens'] for r in good)) / len(good) if good else None,
            })
    return rows


def show(rows, round_trip):
    def cell(value, form, scale=1):
        return '-' if value is None else form.format(value * scale)
    print(f"{'hint':>5} {'early':>6} {'requests':>9} {'errors':>7} {'left to read':>13} {'first word':>11} {'p95':>8} {'whole reply':>12}")
    for r in rows:
        print(f"{r['level'] or 'all':>5} {'yes' if r['early'] else 'no':>6} {r['requests']:>9} {r['errors']:>7} "
              f"{cell(r['uncached_avg'], '{:.0f} tok'):>13} {cell(r['ttft_p50'], '{:.0f} ms', 1000):>11} "
              f"{cell(r['ttft_p95'], '{:.0f} ms', 1000):>8} {cell(r['total_p50'], '{:.2f} s'):>12}")
    print(f'\nThe network is about {round_trip * 1000:.0f} ms of every first word.')


def cost_table():
    """What a hint costs when the GPU stays on all hour, however few people use it."""
    print(f'\nCost per prompt with the GPU always on (${GPU_PER_HOUR}/hour), against ${BEDROCK_PER_PROMPT} on Bedrock:')
    for per_hour in (1, 10, 100, 1000):
        print(f'  {per_hour:>5} an hour: ${GPU_PER_HOUR / per_hour:.4f}')
    print(f'  Break-even is {GPU_PER_HOUR / BEDROCK_PER_PROMPT:.0f} an hour.')


def main(argv=None):
    parser = argparse.ArgumentParser(description='Simulate LeetCoach users, with and without early prefill.')
    parser.add_argument('--label', required=True)
    parser.add_argument('--at-once', type=int, default=1, help='people using it at the same time')
    parser.add_argument('--users', type=int, default=20, help='people in total, half with early prefill')
    parser.add_argument('--think', type=float, default=2, help='average seconds before each hint')
    parser.add_argument('--output-tokens', type=int, default=32, help='an average hint is 30')
    parser.add_argument('--seed', type=int, default=1)
    parser.add_argument('--stack', default='leetcoach-inference')
    parser.add_argument('--url', help='skip AWS and test this URL, with the key in CLUSTER_API_KEY')
    parser.add_argument('--insecure', action='store_true', help="don't verify TLS (this machine intercepts it)")
    parser.add_argument('--results-dir', default=os.path.join(lt.ROOT, 'inference', 'results'))
    args = parser.parse_args(argv)
    if args.users < 2 or args.users > lt.PROBLEM_POOL or not 1 <= args.at_once <= 64:
        parser.error(f'--users must be 2 to {lt.PROBLEM_POOL} and --at-once 1 to 64')
    if args.think < 2 * ENGINE_READS:
        parser.error(f'--think under {2 * ENGINE_READS} s leaves no time to read early')
    if args.url:
        url, key, cluster = args.url, os.environ.get('CLUSTER_API_KEY', ''), {}
    else:
        url, key, cluster = lt.find_cluster(args.stack, args.insecure)
    client = lt.Client(url, key, args.output_tokens, args.insecure)
    try:
        round_trip = client.round_trip()
    except Exception as e:
        raise SystemExit(f'The engine is not answering its health check ({e}). Is a GPU running?')

    backend, _ = lt.load_backend()
    started = datetime.datetime.now()
    # The seed changes the problems, and the time makes every user new. Problems must be new to the
    # engine too, or the first run would warm the cache for the second: use another seed to repeat.
    workload = lt.Workload(backend, args.seed, 'rules-first', started.strftime('%Y%m%d-%H%M%S'))
    print(f'{args.label}: {args.users} people, {args.at_once} at once, seed {args.seed}, {cluster or url}\n')
    results = run(client, workload, args.at_once, args.users, args.think)
    rows = summarize(results)
    show(rows, round_trip)
    cost_table()

    os.makedirs(args.results_dir, exist_ok=True)
    path = os.path.join(args.results_dir, f'{args.label}-{workload.run_id}.json')
    with open(path, 'w', encoding='utf-8') as f:
        json.dump({'label': args.label, 'started': started.isoformat(timespec='seconds'), 'cluster': cluster,
                   'round_trip': round_trip,
                   'settings': {k: getattr(args, k) for k in ('at_once', 'users', 'think', 'output_tokens', 'seed')},
                   'rows': rows,
                   'requests': [{k: v for k, v in r.items() if k not in ('arrivals', 'start', 'end')} for r in results]},
                  f, indent=1)
    print(f'\nSaved {path}')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
