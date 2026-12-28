"""Early prefill: reading a problem before anyone asks about it. It may only ever save time."""
import random

import pytest
import torch

import engine.engine
from conftest import TINY
from engine.cache import BLOCK_SIZE
from engine.engine import Engine
from engine.generate import generate
from test_overhead import passes, tokens


def alone(model, prompt, count):
    return list(generate(model, prompt, count, use_cache=False))


def drain(e):
    while not e.idle:
        e.step()


@pytest.fixture(autouse=True)
def small_chunks(monkeypatch):
    monkeypatch.setattr(engine.engine, "PREFILL_CHUNK", 32)


def test_the_real_request_finds_it_done(ours):
    e = Engine(ours, cache_tokens=2000)
    problem, code = tokens(1, 100), tokens(2, 20)
    e.prefill(problem)
    with passes(ours) as shapes:
        drain(e)
    assert shapes == [(1, 32)] * 3  # 96 of 100 tokens, because only whole blocks are reusable
    assert e.pool.free_blocks == e.pool.num_blocks and e.prefilled_tokens == 96
    request = e.submit(problem + code, 10, shared_length=100, owner="ana")
    drain(e)
    assert request.reused == 96 and request.output == alone(ours, problem + code, 10)


def test_already_cached_text_is_not_read_again(ours):
    e = Engine(ours, cache_tokens=2000)
    rules, problem = tokens(1, 48), tokens(2, 48)
    e.pin(rules)
    e.prefill(rules + problem)
    e.prefill(rules + problem)
    drain(e)
    assert e.prefilled_tokens == 48


def test_real_requests_go_first(ours):
    e = Engine(ours, cache_tokens=2000)
    e.prefill(tokens(1, 96))
    request = e.submit(tokens(2, 20), 5)
    while e.busy:
        e.step()
        assert e.prefilled_tokens == 0
    assert request.finish_reason == "length" and not e.idle
    drain(e)
    assert e.prefilled_tokens == 96


def test_a_click_in_the_middle_waits_for_one_piece_and_keeps_it(ours):
    e = Engine(ours, cache_tokens=2000)
    problem = tokens(1, 96)
    e.prefill(problem)
    e.step()
    request = e.submit(problem + [5], 3, shared_length=96)
    e.step()
    assert len(request.output) == 1 and request.reused == 32 and e.prefilled_tokens == 32
    drain(e)
    assert request.output == alone(ours, problem + [5], 3)
    assert e.prefilled_tokens == 32, "the click already read the rest"


def test_never_takes_memory_from_a_reply(ours):
    e = Engine(ours, cache_tokens=8 * BLOCK_SIZE)
    e.prefill(tokens(1, 200))  # more than fits
    drain(e)
    assert e.pool.free_blocks == 8
    e.prefill(tokens(2, 96))
    e.step()
    prompt = tokens(3, 100)
    request = e.submit(prompt, 20)  # needs all of it
    drain(e)
    assert request.output == alone(ours, prompt, 20) and e.scheduler.preemptions == 0


def test_newest_first(ours):
    """Someone flicking through problems needs the one they stopped on."""
    e = Engine(ours, cache_tokens=2000)
    old, new = tokens(1, 32), tokens(2, 32)
    e.prefill(old)
    e.prefill(new)
    e.step()
    first, second = (e.submit(p + [1], 1, shared_length=32) for p in (new, old))
    while e.busy:
        e.step()
    assert (first.reused, second.reused) == (32, 0)


def test_only_the_newest_are_kept(ours):
    e = Engine(ours, cache_tokens=4000)
    prompts = [tokens(i, 32) for i in range(20)]
    for p in prompts:
        e.prefill(p)
    e.step()
    assert e.submit(prompts[-1] + [1], 1, shared_length=32) and len(e.prefills) == 16
    drain(e)
    first, last = (e.submit(p + [1], 1, shared_length=32) for p in (prompts[0], prompts[1 + 3]))
    drain(e)
    assert (first.reused, last.reused) == (0, 32)


def test_without_a_prefix_cache_nothing_happens(ours):
    e = Engine(ours, cache_tokens=2000, prefix_cache=False)
    e.prefill(tokens(1, 96))
    assert e.idle


@pytest.mark.parametrize("seed", range(6))
def test_random_traffic(ours, seed):
    """Prefills mixed into busy, memory-starved traffic never change a reply."""
    rng = random.Random(seed)
    e = Engine(ours, cache_tokens=rng.choice([160, 400]), max_batch=3)
    problems = [tokens(100 + i, rng.randint(20, 70)) for i in range(4)]
    requests = []
    for i in range(40):
        action = rng.random()
        if action < 0.25:
            e.prefill(rng.choice(problems))
        elif action < 0.4:
            problem = rng.choice(problems)
            prompt = problem + tokens(i, rng.randint(1, 20))
            requests.append((prompt, e.submit(prompt, 6, shared_length=len(problem), owner=str(i % 2))))
        e.step()
    drain(e)
    assert e.pool.free_blocks == e.pool.num_blocks and requests
    for prompt, request in requests:
        assert request.output == alone(ours, prompt, 6)
