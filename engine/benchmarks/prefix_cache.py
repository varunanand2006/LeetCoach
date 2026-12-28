"""What prefix caching saves on LeetCoach's own prompts, built by inference/load_test.py.

    uv run --with boto3 python benchmarks/prefix_cache.py

boto3 is only needed to import LeetCoach's backend. Nothing here calls AWS.
"""
import dataclasses
import os
import statistics
import sys
import time

import torch

from engine.config import ModelConfig
from engine.engine import Engine
from engine.model import Qwen3
from engine.tokenizer import Tokenizer
from engine.weights import download, load_model

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
PROBLEM, CODE = "\n---\nCurrent problem:\n", "\nUser's current code"
CACHE_TOKENS = 80_000  # what fits beside Qwen3-4B on a 24 GB GPU


def load_traffic(tokenizer, count):
    """[(token IDs, how many are the rules, how many are public)]"""
    sys.path.insert(0, os.path.join(REPO, "inference"))
    import load_test
    backend, _ = load_test.load_backend()
    workload = load_test.Workload(backend, 1, "rules-first", "bench")
    traffic = []
    for i in range(count):
        messages = workload.messages(i)[1]
        system = messages[0]["content"]
        # The first match, so text that imitates the marker can only shrink what is shared.
        ids, rules = tokenizer.encode_shared(messages, system.index(PROBLEM))
        _, public = tokenizer.encode_shared(messages, system.index(CODE))
        traffic.append((ids, rules, public))
    return traffic


def pin_rules(engine, traffic):
    for prefix in {tuple(ids[:rules]) for ids, rules, _ in traffic}:
        engine.pin(list(prefix))


def run_one(engine, ids, public, owner):
    request = engine.submit(ids, 1, shared_length=public, owner=owner)
    started = time.perf_counter()
    while not engine.idle:
        engine.step()
    return time.perf_counter() - started, request


def hit_rate(folder, traffic):
    """Which tokens get reused doesn't depend on the model, so a tiny random one is enough."""
    config = dataclasses.replace(ModelConfig.from_file(os.path.join(folder, "config.json")), hidden_size=8,
                                 intermediate_size=8, num_hidden_layers=1, num_attention_heads=1,
                                 num_key_value_heads=1, head_dim=2)
    torch.manual_seed(0)
    engine = Engine(Qwen3(config).eval(), CACHE_TOKENS)
    pin_rules(engine, traffic)
    reused = sum(run_one(engine, ids, public, f"user {i}")[1].reused for i, (ids, _, public) in enumerate(traffic))
    return reused / sum(len(ids) for ids, _, _ in traffic), len(engine.pool.pinned)


def main():
    folder = download()
    traffic = load_traffic(Tokenizer(folder), 500)
    lengths = [len(ids) for ids, _, _ in traffic]
    print(f"{len(traffic)} requests, all from different users, {statistics.mean(lengths):.0f} prompt tokens on average")
    rate, pinned = hit_rate(folder, traffic)
    print(f"prompt tokens reused: {rate:.0%} ({pinned} blocks pinned, "
          f"{pinned * 16 / CACHE_TOKENS:.0%} of a {CACHE_TOKENS:,}-token cache)\n")

    model = load_model(folder)
    traffic = traffic[:12]
    engines = {name: Engine(model, 20_000, prefix_cache=name == "on") for name in ("off", "on")}
    pin_rules(engines["on"], traffic)
    waits = {name: [] for name in engines}
    run_one(engines["off"], traffic[0][0], 0, None)  # warm up
    # Each prompt runs both ways back to back, so drift in the laptop's speed affects both.
    for i, (ids, _, public) in enumerate(traffic):
        answers = set()
        for name, engine in engines.items():
            seconds, request = run_one(engine, ids, public, f"user {i}")
            waits[name].append(seconds)
            answers.add(tuple(request.output))
        assert len(answers) == 1, "caching changed an answer"
    print(f"time to first token over {len(traffic)} requests, one at a time")
    print(f"{'prefix cache':>13} {'median':>8} {'slowest':>8}")
    for name, seconds in waits.items():
        print(f"{name:>13} {statistics.median(seconds):>7.2f}s {max(seconds):>7.2f}s")


if __name__ == "__main__":
    main()
