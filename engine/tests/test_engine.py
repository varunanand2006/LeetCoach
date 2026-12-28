"""Whatever else is running, a request must get exactly the reply it would get alone."""
import random

import pytest
import torch

from conftest import TINY
from engine.engine import Engine
from engine.generate import generate


def alone(model, prompt, count, stop_ids=()):
    return list(generate(model, prompt, count, stop_ids, use_cache=False))


def random_prompt(rng, low, high):
    return [rng.randrange(TINY.vocab_size) for _ in range(rng.randint(low, high))]


def drain(engine, limit=2000):
    for _ in range(limit):
        if engine.idle:
            return
        engine.step()
    raise AssertionError("the engine never finished")


def test_batched_replies_match(ours):
    rng = random.Random(0)
    engine = Engine(ours, cache_tokens=2000)
    jobs = [(random_prompt(rng, 1, 60), rng.randint(1, 30)) for _ in range(12)]
    requests = [engine.submit(prompt, count) for prompt, count in jobs]
    drain(engine)
    for request, (prompt, count) in zip(requests, jobs):
        assert request.output == alone(ours, prompt, count)
        assert request.finish_reason == "length"
    assert engine.pool.free_blocks == engine.pool.num_blocks


def test_joining_and_leaving_mid_reply(ours):
    engine = Engine(ours, cache_tokens=1000)
    long = engine.submit([5, 6, 7], 40)
    for _ in range(10):
        engine.step()
    short = engine.submit([9, 8, 7, 6], 3)
    for _ in range(3):
        engine.step()
    # The point of continuous batching: the latecomer is done and the first is still going.
    assert short.finish_reason == "length" and long.finish_reason is None
    assert len(long.output) == 13
    drain(engine)
    assert long.output == alone(ours, [5, 6, 7], 40)
    assert short.output == alone(ours, [9, 8, 7, 6], 3)


def test_step_gives_each_request_one_token(ours):
    engine = Engine(ours, cache_tokens=1000)
    requests = [engine.submit([i + 1] * 5, 4) for i in range(3)]
    for _ in range(4):
        assert sorted(id(r) for r, _ in engine.step()) == sorted(id(r) for r in requests)
    assert engine.idle and engine.step() == []


def test_stop_token(ours):
    prompt = [3, 1, 4, 1, 5]
    expected = alone(ours, prompt, 20)
    stop = expected[7]
    engine = Engine(ours, cache_tokens=1000)
    stopping, other = engine.submit(prompt, 20, {stop}), engine.submit(prompt, 20)
    drain(engine)
    assert stopping.output == expected[:expected.index(stop)] and stopping.finish_reason == "stop"
    assert other.output == expected


def test_running_out_of_memory_does_not_change_replies(ours):
    rng = random.Random(3)
    # 160 tokens of cache for six requests that each grow to about 70.
    engine = Engine(ours, cache_tokens=160)
    jobs = [(random_prompt(rng, 20, 30), 45) for _ in range(6)]
    requests = [engine.submit(prompt, count) for prompt, count in jobs]
    drain(engine)
    assert engine.scheduler.preemptions > 0
    for request, (prompt, count) in zip(requests, jobs):
        assert request.output == alone(ours, prompt, count)
    # The oldest request is never the one that gets paused, so everything finishes in the end.
    assert engine.pool.free_blocks == engine.pool.num_blocks


def test_request_that_exactly_fills_the_cache(ours):
    engine = Engine(ours, cache_tokens=48)
    request = engine.submit(list(range(1, 31)), 19)
    drain(engine)
    assert request.output == alone(ours, list(range(1, 31)), 19)


def test_refuses_impossible_requests(ours):
    engine = Engine(ours, cache_tokens=48)
    for prompt, count, message in [([1] * 30, 20, "blocks"), ([], 5, "prompt"), ([1], 0, "at least one")]:
        with pytest.raises(ValueError, match=message):
            engine.submit(prompt, count)
    assert engine.idle


def test_limits(ours):
    engine = Engine(ours, cache_tokens=2000, max_batch=3, max_prefill_tokens=25)
    for _ in range(5):
        engine.submit([1] * 10, 30)
    counts = []
    for _ in range(4):
        engine.step()
        counts.append(len(engine.scheduler.running))
    assert counts == [2, 3, 3, 3]  # two prompts fit the prefill limit, then the batch limit applies
    # A prompt over the prefill limit still runs, just by itself.
    engine = Engine(ours, cache_tokens=2000, max_prefill_tokens=25)
    engine.submit([1] * 100, 2)
    drain(engine)


def test_cancel(ours):
    engine = Engine(ours, cache_tokens=1000, max_batch=1)
    running, waiting = engine.submit([1, 2, 3], 20), engine.submit([4, 5, 6], 20)
    engine.step()
    engine.cancel(running)
    engine.cancel(running)  # a second cancel does nothing
    assert engine.pool.free_blocks == engine.pool.num_blocks
    engine.cancel(waiting)
    assert engine.idle and {running.finish_reason, waiting.finish_reason} == {"cancelled"}


@pytest.mark.parametrize("seed", range(6))
def test_random_traffic(ours, seed):
    """Random arrivals, sizes and cancels with too little memory, checking the books every step."""
    rng = random.Random(seed)
    engine = Engine(ours, cache_tokens=rng.choice([160, 240, 400]), max_batch=rng.choice([2, 5, 16]),
                    max_prefill_tokens=rng.choice([1, 64, 2048]), record_decode=seed % 2 == 1,
                    max_group_tokens=rng.choice([1, 100, 2048]))
    jobs = []
    for _ in range(120):
        if rng.random() < 0.25:
            prompt, count = random_prompt(rng, 1, 60), rng.randint(1, 40)
            jobs.append((engine.submit(prompt, count), prompt, count))
        if jobs and rng.random() < 0.04:
            engine.cancel(rng.choice(jobs)[0])
        engine.step()
        held = [b for r in engine.scheduler.running for b in r.blocks]
        assert len(held) == len(set(held)), "two requests share a block"
        assert len(held) + engine.pool.free_blocks == engine.pool.num_blocks, "a block went missing"
        assert all(not r.blocks and r.cached == 0 for r in engine.scheduler.waiting)
    drain(engine)
    for request, prompt, count in jobs:
        expected = alone(ours, prompt, count)
        if request.finish_reason == "cancelled":
            assert request.output == expected[:len(request.output)]
        else:
            assert request.output == expected


def test_generate_matches_uncached(ours):
    rng = random.Random(1)
    for length in (1, 2, 30):
        prompt = random_prompt(rng, length, length)
        assert list(generate(ours, prompt, 25)) == alone(ours, prompt, 25)


def test_only_new_tokens_are_processed(ours):
    sizes = []
    hook = ours.register_forward_hook(lambda module, args, output: sizes.append(tuple(args[0].shape)))
    try:
        list(generate(ours, [3, 1, 4, 1, 5], 4))
    finally:
        hook.remove()
    assert sizes == [(1, 5), (1, 1), (1, 1), (1, 1)]
