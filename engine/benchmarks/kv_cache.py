"""How much the KV cache saves: uv run python benchmarks/kv_cache.py"""
import time

from engine.generate import generate
from engine.weights import download, load_model

# Uncached tokens are slow and all cost about the same, so a few are enough.
RUNS = [("no cache", False, 5), ("KV cache", True, 40)]


def measure(model, prompt, use_cache, count):
    times = [time.perf_counter()]
    for _ in generate(model, prompt, count, use_cache=use_cache):
        times.append(time.perf_counter())
    return times[1] - times[0], (times[-1] - times[1]) / (len(times) - 2)


def main():
    model = load_model(download())
    # Speed doesn't depend on which tokens these are. 650 is an average LeetCoach prompt.
    print(f"{'prompt':>7} {'':>9} {'first token':>12} {'each token after':>17} {'tokens/s':>9}")
    for length in (100, 650):
        prompt = [(i * 7919) % 50_000 for i in range(length)]
        measure(model, prompt, True, 3)
        for name, use_cache, count in RUNS:
            first, rest = measure(model, prompt, use_cache, count)
            print(f"{length:>7} {name:>9} {first:>11.2f}s {rest * 1000:>14.0f} ms {1 / rest:>9.1f}", flush=True)


if __name__ == "__main__":
    main()
