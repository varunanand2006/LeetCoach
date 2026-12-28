from types import SimpleNamespace

import torch

from engine.engine import Engine
from engine.sampling import pick_tokens
from engine.tokenizer import TextStream


def draw(odds, temperature, top_p, count=20_000):
    scores = torch.tensor(odds).log().repeat(count, 1)
    request = SimpleNamespace(temperature=temperature, top_p=top_p)
    tokens = pick_tokens(scores, [request] * count, torch.Generator().manual_seed(0))
    return torch.bincount(torch.tensor(tokens), minlength=len(odds)) / count


def test_temperature_zero_is_greedy():
    assert draw([0.2, 0.5, 0.3], 0, 1).tolist() == [0, 1, 0]


def test_draws_follow_the_odds():
    assert torch.allclose(draw([0.2, 0.5, 0.3], 1, 1), torch.tensor([0.2, 0.5, 0.3]), atol=0.02)


def test_temperature_sharpens():
    # At 0.5 the odds are squared: 4 : 25 : 9
    assert torch.allclose(draw([0.2, 0.5, 0.3], 0.5, 1), torch.tensor([4, 25, 9]) / 38, atol=0.02)


def test_top_p_drops_the_tail():
    assert torch.allclose(draw([0.1, 0.5, 0.15, 0.25], 1, 0.7), torch.tensor([0, 2 / 3, 0, 1 / 3]), atol=0.02)
    assert draw([0.4, 0.6], 1, 0.01).tolist() == [0, 1], "the best token always stays"


def test_each_row_uses_its_own_settings():
    scores = torch.tensor([[1.0, 1.1]]).repeat(400, 1)
    requests = [SimpleNamespace(temperature=t, top_p=1) for t in [0, 1] * 200]
    tokens = torch.tensor(pick_tokens(scores, requests, torch.Generator().manual_seed(0)))
    assert (tokens[::2] == 1).all() and 40 < (tokens[1::2] == 0).sum() < 160


def test_engine_samples(ours):
    engine = Engine(ours, cache_tokens=4000)
    greedy = [engine.submit([1, 2, 3], 20) for _ in range(2)]
    # The tiny model is nearly certain of every token, so it takes a lot of heat to vary.
    varied = [engine.submit([1, 2, 3], 20, temperature=50) for _ in range(2)]
    while not engine.idle:
        engine.step()
    assert greedy[0].output == greedy[1].output
    assert varied[0].output != varied[1].output


def test_split_characters_are_held_back():
    class ByteTokenizer:
        def decode(self, ids):
            return bytes(ids).decode("utf-8", errors="replace")

    stream = TextStream(ByteTokenizer())
    pieces = [stream.add(b) for b in "a🙂b".encode()]
    assert pieces == ["a", "", "", "", "🙂", "b"]
    assert stream.finish() == ""
    stream.add("🙂".encode()[0])
    assert stream.finish() == "\ufffd"
