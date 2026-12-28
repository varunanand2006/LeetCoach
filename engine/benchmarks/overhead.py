"""What each way of cutting overhead saves, on the GPU machine itself.

Also runs against versions of the engine from before those options existed, for comparison:

    PYTHONPATH=<old engine folder> python benchmarks/overhead.py --settings old
"""
import argparse
import random
import statistics
import time

import torch

from engine.engine import Engine
from engine.weights import DEV_MODEL, download, load_model

SETTINGS = {
    "old": {},
    "one-by-one-launches": {"record_decode": False, "max_group_tokens": 512},
    "recorded-group-1": {"record_decode": True, "max_group_tokens": 1},
    "recorded-group-512": {"record_decode": True, "max_group_tokens": 512},
    "recorded-group-1024": {"record_decode": True, "max_group_tokens": 1024},
    "recorded-group-2048": {"record_decode": True, "max_group_tokens": 2048},
}


def passes(engine):
    """Run to the end, yielding the tokens made by each forward pass (each step, in old versions)."""
    while not engine.idle:
        yield from engine.advance() if hasattr(engine, "advance") else [engine.step()]


def submit(engine, rules, seed, count, new_tokens):
    rng = random.Random(seed)
    prompts = [rules + [rng.randrange(1000, 90000) for _ in range(rng.randint(150, 300))] for _ in range(count)]
    return [engine.submit(p, new_tokens, shared_length=len(rules)) for p in prompts]


def token_step(engine, rules, count, steps):
    """Median milliseconds to give each of `count` running requests one more token."""
    requests = submit(engine, rules, count, count, steps + 5)
    while not all(r.output for r in requests):
        engine.step()
    times = []
    while not engine.idle:
        start = time.perf_counter()
        engine.step()
        times.append(time.perf_counter() - start)
    return 1000 * statistics.median(times), [r.output for r in requests]


def first_tokens(engine, rules, count, rounds):
    """Median and slowest wait, in milliseconds, when `count` prompts arrive together."""
    middle, last = [], []
    for seed in range(rounds):
        submit(engine, rules, 100 + seed, count, 1)
        start, waits = time.perf_counter(), []
        for produced in passes(engine):
            waits += [time.perf_counter() - start] * len(produced)
        middle.append(statistics.median(waits))
        last.append(max(waits))
    return 1000 * statistics.median(middle), 1000 * statistics.median(last)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", default=DEV_MODEL)
    parser.add_argument("--settings", nargs="+", choices=SETTINGS, default=list(SETTINGS)[1:])
    parser.add_argument("--steps", type=int, default=100)
    parser.add_argument("--rounds", type=int, default=9)
    parser.add_argument("--batches", type=int, nargs="+", default=[1, 4, 8, 16])
    args = parser.parse_args()
    device = "cuda" if torch.cuda.is_available() else "cpu"
    model = load_model(download(args.model), torch.bfloat16 if device == "cuda" else torch.float32, device)
    rng = random.Random(0)
    rules = [rng.randrange(1000, 90000) for _ in range(432)]
    reference = None
    for name in args.settings:
        engine = Engine(model, 24_000, **SETTINGS[name])
        engine.pin(rules)
        if getattr(engine, "decode", None):
            start = time.perf_counter()
            engine.decode.record_all()
            print(f"{name}: recorded in {time.perf_counter() - start:.1f} s")
        first_tokens(engine, rules, 2, 1)  # warm up
        steps = [token_step(engine, rules, n, args.steps) for n in args.batches]
        waits = [first_tokens(engine, rules, n, args.rounds) for n in args.batches]
        outputs = [output for _, made in steps for output in made]
        reference = reference or outputs
        same = sum(a == b for a, b in zip(outputs, reference))
        memory = torch.cuda.memory_reserved() / 1e9 if device == "cuda" else 0
        for n, (ms, _), (middle, last) in zip(args.batches, steps, waits):
            print(f"{name}: {n:>2} at once: {ms:6.1f} ms per token | first token {middle:5.0f} ms median, {last:5.0f} ms last")
        print(f"{name}: {same} of {len(outputs)} replies the same as the first setting's, {memory:.1f} GB used", flush=True)
        del engine
        if device == "cuda":
            torch.cuda.empty_cache()


if __name__ == "__main__":
    main()
