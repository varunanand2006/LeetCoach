"""Batched prompts and the recorded token step. Both pad, and padding must never show."""
import contextlib
import random

import pytest
import torch

import engine.decode
from conftest import TINY
from engine.engine import Engine
from engine.generate import generate


def tokens(seed, count):
    rng = random.Random(seed)
    return [rng.randrange(TINY.vocab_size) for _ in range(count)]


def alone(model, prompt, count):
    return list(generate(model, prompt, count, use_cache=False))


@contextlib.contextmanager
def passes(model):
    """Collects the (batch, tokens) shape of every forward pass."""
    shapes = []
    hook = model.register_forward_hook(lambda module, args, output: shapes.append(tuple(args[0].shape)))
    yield shapes
    hook.remove()


def drain(engine):
    while not engine.idle:
        engine.step()


@pytest.mark.parametrize("record", [False, True])
def test_uneven_prompts_are_read_together(ours, record):
    engine = Engine(ours, cache_tokens=2000, record_decode=record)
    prompts = [tokens(i, n) for i, n in enumerate([3, 47, 16, 33, 1])]
    requests = [engine.submit(p, 12) for p in prompts]
    with passes(ours) as shapes:
        engine.step()
    assert shapes == [(5, 47)]
    drain(engine)
    assert [r.output for r in requests] == [alone(ours, p, 12) for p in prompts]


@pytest.mark.parametrize("record", [False, True])
def test_padding_never_touches_other_blocks(ours, record):
    """Any block outside the batch could hold someone else's text."""
    engine = Engine(ours, cache_tokens=1000, record_decode=record)
    engine.pool.keys.fill_(7)
    engine.pool.values.fill_(7)
    for i, n in enumerate([3, 47, 20]):  # three rows, so a recorded step adds an empty fourth
        engine.submit(tokens(i, n), 40)
    used = set()
    for _ in range(30):
        engine.step()
        used.update(b for r in engine.scheduler.running for b in r.blocks)
        others = [b for b in range(engine.pool.num_blocks) if b not in used]
        assert (engine.pool.keys[:, others] == 7).all() and (engine.pool.values[:, others] == 7).all()
    assert len(others) > 40


def test_same_missing_text_is_only_read_once(ours):
    engine = Engine(ours, cache_tokens=2000)
    problem = tokens(1, 40)
    prompts = [problem + tokens(i, 10) for i in range(2, 5)] + [tokens(9, 50)]
    requests = [engine.submit(p, 5, shared_length=40) for p in prompts]
    with passes(ours) as shapes:
        engine.step()
    assert shapes == [(1, 50), (3, 50)]  # the others then need 18 new tokens, but the last needs all 50
    assert [r.reused for r in requests] == [0, 32, 32, 0]
    drain(engine)
    assert engine.pool.free_blocks == engine.pool.num_blocks
    assert [r.output for r in requests] == [alone(ours, p, 5) for p in prompts]


def test_padding_is_limited(ours):
    engine = Engine(ours, cache_tokens=4000, max_group_tokens=300)
    for i, n in enumerate([10, 10, 200, 10]):
        engine.submit(tokens(i, n), 2)
    with passes(ours) as shapes:
        engine.step()
    assert shapes == [(2, 10), (1, 200), (1, 10)]


def test_first_tokens_do_not_wait_for_other_prompts(ours):
    engine = Engine(ours, cache_tokens=4000, max_group_tokens=300)
    first, second = engine.submit(tokens(1, 10), 5), engine.submit(tokens(2, 200), 5)
    step = engine.advance()
    assert [r for r, _ in next(step)] == [first] and not second.output
    assert [r for r, _ in next(step)] == [second]


def test_recorded_batches_are_padded_to_fixed_sizes(ours):
    engine = Engine(ours, cache_tokens=4000, max_batch=6, record_decode=True)
    requests = [engine.submit(tokens(i, 10 * i + 5), 4 + i) for i in range(5)]
    with passes(ours) as shapes:
        drain(engine)
    # Reading the prompt gives each its first token, so they need 3 to 7 more.
    assert shapes[1:] == [(6, 1)] * 3 + [(4, 1), (4, 1), (2, 1), (1, 1)]
    assert [r.output for r in requests] == [alone(ours, tokens(i, 10 * i + 5), 4 + i) for i in range(5)]


def test_long_requests_skip_the_recording(ours, monkeypatch):
    monkeypatch.setattr(engine.decode, "WIDTHS", (2, 3))
    e = Engine(ours, cache_tokens=2000, record_decode=True)
    prompt = tokens(1, 40)
    request = e.submit(prompt, 20)
    with passes(ours) as shapes:
        drain(e)
    assert request.output == alone(ours, prompt, 20) and shapes == [(1, 40)] + [(1, 1)] * 19


def test_replaying(ours, monkeypatch):
    """Stands in for the GPU. Like the real thing, a replay reads and writes fixed memory."""
    made = []

    class Graph:
        def __init__(self):
            made.append(self)

        def replay(self):
            inputs, scores = next(r[1:] for r in decode._recordings.values() if r[0] is self)
            scores.copy_(decode._forward(inputs))

    monkeypatch.setattr(torch.cuda, "CUDAGraph", Graph)
    monkeypatch.setattr(torch.cuda, "graph", lambda graph, pool: contextlib.nullcontext())
    e = Engine(ours, cache_tokens=6000, max_batch=4, record_decode=True)
    decode = e.decode
    decode.on_gpu = True
    decode.record_all()
    assert len(made) == 3 * len(engine.decode.WIDTHS) and e.pool.free_blocks == e.pool.num_blocks
    prompts = [tokens(i, n) for i, n in enumerate([20, 600, 35, 5, 900, 60])]
    requests = [e.submit(p, 8 + i) for i, p in enumerate(prompts)]
    drain(e)
    assert [r.output for r in requests] == [alone(ours, p, 8 + i) for i, p in enumerate(prompts)]
    assert len(made) == 3 * len(engine.decode.WIDTHS), "nothing should be recorded during traffic"
