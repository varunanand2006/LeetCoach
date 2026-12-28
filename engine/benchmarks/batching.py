"""What continuous batching gains: uv run python benchmarks/batching.py"""
import statistics
import time

from engine.engine import Engine
from engine.weights import download, load_model

REQUESTS, PROMPT, REPLY = 8, 100, 24
BATCHES, ROUNDS = (1, 4, 8), 3


def measure(model, max_batch):
    """Eight requests arrive together. Returns tokens per second and each one's wait for its first token."""
    engine = Engine(model, cache_tokens=REQUESTS * (PROMPT + REPLY + 16), max_batch=max_batch)
    requests = [engine.submit([(i * 7919 + n) % 50_000 for i in range(PROMPT)], REPLY) for n in range(REQUESTS)]
    first, started = {}, time.perf_counter()
    while not engine.idle:
        for request, _ in engine.step():
            first.setdefault(id(request), time.perf_counter() - started)
    seconds = time.perf_counter() - started
    assert all(len(r.output) == REPLY for r in requests) and not engine.scheduler.preemptions
    return REQUESTS * REPLY / seconds, sorted(first.values())


def main():
    model = load_model(download())
    measure(model, REQUESTS)
    # Alternating rounds, because a laptop's speed drifts as it warms up.
    results = {batch: [] for batch in BATCHES}
    for _ in range(ROUNDS):
        for batch in BATCHES:
            results[batch].append(measure(model, batch))
    print(f"{REQUESTS} requests at once, {PROMPT}-token prompts, {REPLY}-token replies, median of {ROUNDS} rounds")
    print(f"{'batch':>6} {'tokens/s':>9} {'(range)':>13} {'first token, median':>20} {'slowest':>8}")
    for batch, runs in results.items():
        rates = sorted(rate for rate, _ in runs)
        middle = statistics.median(statistics.median(waits) for _, waits in runs)
        slowest = statistics.median(waits[-1] for _, waits in runs)
        print(f"{batch:>6} {statistics.median(rates):>9.1f} {f'{rates[0]:.1f}-{rates[-1]:.1f}':>13} {middle:>19.1f}s {slowest:>7.1f}s")


if __name__ == "__main__":
    main()
