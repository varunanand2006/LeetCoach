"""Reuse must never change a reply, and must never cross from one user's code to another's."""
import random

import pytest
import torch

from conftest import TINY
from engine.cache import BLOCK_SIZE, BlockPool
from engine.engine import Engine
from engine.generate import generate


def tokens(seed, count):
    rng = random.Random(seed)
    return [rng.randrange(TINY.vocab_size) for _ in range(count)]


def alone(model, prompt, count):
    return list(generate(model, prompt, count, use_cache=False))


def finish(engine, *requests):
    while not engine.idle:
        engine.step()
    return requests[0] if len(requests) == 1 else requests


RULES, CODE_A, CODE_B = tokens(1, 50), tokens(2, 40), tokens(3, 40)


def test_shared_rules_are_reused(ours):
    engine = Engine(ours, cache_tokens=2000)
    first = finish(engine, engine.submit(RULES + CODE_A, 10, shared_length=50))
    second = finish(engine, engine.submit(RULES + CODE_B, 10, shared_length=50))
    assert (first.reused, second.reused) == (0, 48)  # three whole blocks of the 50 tokens
    assert first.output == alone(ours, RULES + CODE_A, 10)
    assert second.output == alone(ours, RULES + CODE_B, 10)
    assert engine.pool.free_blocks == engine.pool.num_blocks


def test_reused_tokens_are_not_recomputed(ours):
    engine = Engine(ours, cache_tokens=2000)
    finish(engine, engine.submit(RULES + CODE_A, 1, shared_length=50))
    sizes = []
    hook = ours.register_forward_hook(lambda module, args, output: sizes.append(args[0].shape[1]))
    try:
        finish(engine, engine.submit(RULES + CODE_B, 1, shared_length=50))
    finally:
        hook.remove()
    assert sizes == [90 - 48]


def test_requests_arriving_together_share(ours):
    engine = Engine(ours, cache_tokens=2000)
    requests = [engine.submit(RULES + tokens(i, 20), 5, shared_length=50) for i in range(4)]
    engine.step()
    assert [r.reused for r in requests] == [0, 48, 48, 48]
    # Four requests, but the rules are only stored once.
    assert len({b for r in requests for b in r.blocks[:3]}) == 3
    finish(engine)
    assert all(r.output == alone(ours, RULES + tokens(i, 20), 5) for i, r in enumerate(requests))


@pytest.mark.parametrize("first, second, reused", [
    ("ana", "ben", 48),   # another user's code is never reused, even when it is identical
    ("ana", "ana", 80),   # your own is
    (None, None, 48),     # without an owner, nobody can be matched
    ("ana", None, 48),
])
def test_code_stays_private(ours, first, second, reused):
    engine = Engine(ours, cache_tokens=2000)
    finish(engine, engine.submit(RULES + CODE_A, 3, shared_length=50, owner=first))
    again = finish(engine, engine.submit(RULES + CODE_A, 3, shared_length=50, owner=second))
    assert again.reused == reused
    assert again.output == alone(ours, RULES + CODE_A, 3)


def test_nothing_is_shared_by_default(ours):
    engine = Engine(ours, cache_tokens=2000)
    finish(engine, engine.submit(RULES, 3))
    assert finish(engine, engine.submit(RULES, 3)).reused == 0


def test_a_block_straddling_the_boundary_is_private(ours):
    engine = Engine(ours, cache_tokens=2000)
    finish(engine, engine.submit(RULES + CODE_A, 1, shared_length=47, owner="ana"))
    assert finish(engine, engine.submit(RULES + CODE_A, 1, shared_length=47, owner="ben")).reused == 32


def test_same_text_after_a_different_start_is_not_reused(ours):
    """The second block's tokens match, but its keys and values depend on the first block."""
    engine = Engine(ours, cache_tokens=2000)
    middle = tokens(5, 16)
    finish(engine, engine.submit(tokens(6, 16) + middle + [1], 1, shared_length=33))
    prompt = tokens(7, 16) + middle + [1]
    request = finish(engine, engine.submit(prompt, 5, shared_length=33))
    assert request.reused == 0 and request.output == alone(ours, prompt, 5)


@pytest.mark.parametrize("length", [31, 32, 33])
def test_identical_prompt_still_runs_its_last_token(ours, length):
    engine = Engine(ours, cache_tokens=2000)
    prompt = tokens(8, length)
    finish(engine, engine.submit(prompt, 5, shared_length=length))
    again = finish(engine, engine.submit(prompt, 5, shared_length=length))
    assert again.reused == (length - 1) // BLOCK_SIZE * BLOCK_SIZE
    assert again.output == alone(ours, prompt, 5)


def test_pinned_prefix_is_ready_and_survives_pressure(ours):
    engine = Engine(ours, cache_tokens=20 * BLOCK_SIZE)
    engine.pin(RULES)
    engine.pin(RULES[:32] + tokens(9, 16))  # overlaps the first pin
    assert len(engine.pool.pinned) == 4
    assert engine.pool.free_blocks == 16
    for seed in range(10):
        finish(engine, engine.submit(tokens(100 + seed, 200), 5, shared_length=200))
    request = finish(engine, engine.submit(RULES + CODE_A, 5, shared_length=50))
    assert request.reused == 48 and request.output == alone(ours, RULES + CODE_A, 5)
    assert engine.pool.free_blocks == 16


def test_pinned_memory_is_not_promised_to_requests(ours):
    engine = Engine(ours, cache_tokens=6 * BLOCK_SIZE)
    engine.pin(RULES)
    with pytest.raises(ValueError, match="only has 3"):
        engine.submit(tokens(1, 60), 5)


def test_resuming_after_a_pause_reuses_its_own_work(ours):
    engine = Engine(ours, cache_tokens=2000)
    request = engine.submit(CODE_A, 30, owner="ana")
    for _ in range(10):
        engine.step()
    engine.scheduler._preempt(request)
    engine.step()
    assert request.cached == 50 and engine.scheduler.preemptions == 1
    finish(engine)
    assert request.output == alone(ours, CODE_A, 30)
    assert request.reused == 0, "a resume is not a prompt cache hit"


def test_follow_up_reuses_the_reply_too(ours):
    engine = Engine(ours, cache_tokens=2000)
    first = finish(engine, engine.submit(CODE_A, 30, owner="ana"))
    prompt = first.tokens + tokens(4, 10)
    second = finish(engine, engine.submit(prompt, 5, owner="ana"))
    assert second.reused == 64  # 40 prompt tokens and 29 cached reply tokens, in whole blocks
    assert second.output == alone(ours, prompt, 5)


def test_prefill_limit_ignores_reused_tokens(ours):
    engine = Engine(ours, cache_tokens=2000, max_prefill_tokens=40)
    engine.pin(RULES)
    for seed in range(3):
        engine.submit(RULES + tokens(seed, 10), 5, shared_length=50)
    engine.step()
    assert len(engine.scheduler.running) == 3  # 12 new tokens each, though each prompt is 60


def test_switched_off(ours):
    engine = Engine(ours, cache_tokens=2000, prefix_cache=False)
    for _ in range(2):
        assert finish(engine, engine.submit(RULES, 3, shared_length=50, owner="ana")).reused == 0


def test_eviction_order():
    pool = BlockPool(TINY, 4)
    old, recent = pool.allocate(2), pool.allocate(2)
    for block, key in zip(old + recent, "abcd"):
        pool.register(block, key)
    pool.release(old)
    pool.release(recent)
    pool.release([pool.acquire("a")])  # used again, so now the most recent
    pool.allocate(1)
    assert pool.acquire("b") is None, "the least recently used goes first"
    pool.allocate(1)
    assert pool.acquire("d") is None, "a sequence is evicted from its end"
    assert pool.acquire("c") is not None and pool.acquire("a") is not None


def test_held_blocks_are_never_evicted():
    pool = BlockPool(TINY, 2)
    block, = pool.allocate(1)
    pool.register(block, "a")
    assert pool.acquire("a") == block
    pool.release([block])  # one of two holders left
    assert pool.free_blocks == 1
    with pytest.raises(RuntimeError):
        pool.allocate(2)


@pytest.mark.parametrize("seed", range(8))
def test_random_shared_traffic(ours, seed):
    """Few rules, few problems, several users, too little memory. Every reply checked."""
    rng = random.Random(seed)
    engine = Engine(ours, cache_tokens=rng.choice([20, 28, 60]) * BLOCK_SIZE, max_batch=rng.choice([2, 5, 16]),
                    max_prefill_tokens=rng.choice([1, 64, 2048]), record_decode=seed % 2 == 1,
                    max_group_tokens=rng.choice([1, 100, 2048]))
    rules = [tokens(i, 35) for i in range(2)]
    problems = [tokens(10 + i, 20) for i in range(3)]
    engine.pin(rules[0])
    pinned = len(engine.pool.pinned)
    jobs = []
    for _ in range(100):
        if rng.random() < 0.35:
            public = rng.choice(rules) + rng.choice(problems)
            prompt, count = public + tokens(20 + rng.randrange(3), rng.randint(1, 40)), rng.randint(1, 30)
            jobs.append((engine.submit(prompt, count, shared_length=len(public),
                                       owner=rng.choice(["ana", "ben", None])), prompt, count))
        if jobs and rng.random() < 0.05:
            engine.cancel(rng.choice(jobs)[0])
        engine.step()
        held = {b for r in engine.scheduler.running for b in r.blocks} | engine.pool.pinned
        assert len(held) + engine.pool.free_blocks == engine.pool.num_blocks, "a block went missing"
    finish(engine)
    assert engine.pool.free_blocks == engine.pool.num_blocks - pinned
    assert any(r.reused > 32 for r, _, _ in jobs)
    for request, prompt, count in jobs:
        expected = alone(ours, prompt, count)
        assert request.output == (expected[:len(request.output)] if request.finish_reason == "cancelled" else expected)
