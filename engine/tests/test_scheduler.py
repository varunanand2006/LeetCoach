"""The rules about who runs and who waits. Breaking these keeps replies correct but makes
them slow or unfair, so comparing replies can't catch it."""
from conftest import TINY
from engine.cache import BlockPool
from engine.scheduler import Request, Scheduler


def scheduler(blocks):
    return Scheduler(BlockPool(TINY, blocks), max_batch=16, max_prefill_tokens=2048)


def add(s, tokens):
    request = Request([1] * tokens, max_new_tokens=16)
    s.add(request)
    return request


def admitted(s):
    return [request for group in s.admit() for request in group]


def generate_one(s):
    """What the engine does to every running request in a step."""
    for request in s.running:
        request.cached = len(request.tokens)
        request.tokens.append(1)


def test_newest_is_paused_and_resumes_first():
    s = scheduler(5)
    old, new = add(s, 16), add(s, 16)
    assert admitted(s) == [old, new]
    later = add(s, 16)
    s.pool.allocate(2)  # leaves one free block for two requests that each need one
    generate_one(s)
    assert s.grow() == [old]
    assert list(s.waiting) == [new, later], "a paused request must stay ahead of ones that never started"
    assert (new.blocks, new.cached, len(new.output)) == ([], 0, 1), "a paused request keeps its text"


def test_newcomers_wait_for_spare_memory():
    s = scheduler(4)
    add(s, 10)
    newcomer = add(s, 20)
    admitted(s)
    # It would fit, but with one block left for two growing requests, one would soon be paused.
    assert list(s.waiting) == [newcomer]


def test_lone_request_may_use_everything():
    s = scheduler(2)
    alone = add(s, 17)
    assert admitted(s) == [alone]


def test_prefill_limit():
    s = scheduler(100)
    s.max_prefill_tokens = 50
    first, second, third = add(s, 40), add(s, 20), add(s, 20)
    assert [admitted(s), admitted(s)] == [[first], [second, third]]


def test_first_come_first_served():
    s = scheduler(6)
    add(s, 16)
    admitted(s)
    big, small = add(s, 64), add(s, 1)
    assert admitted(s) == [] and list(s.waiting) == [big, small], "small requests must not starve big ones"
