import torch

from conftest import TINY
from engine.generate import generate


def expected_tokens(reference, prompt, count):
    ids = list(prompt)
    with torch.inference_mode():
        for _ in range(count):
            ids.append(reference.model(torch.tensor([ids]), use_cache=False).logits[0, -1].argmax().item())
    return ids[len(prompt):]


def test_7_generate(ours, reference):
    prompt = reference.token_ids[0].tolist()
    assert list(generate(ours, prompt, 12)) == expected_tokens(reference, prompt, 12)
    assert prompt == reference.token_ids[0].tolist(), "generate changed the caller's prompt"


def test_7_generate_stops(ours, reference):
    prompt = reference.token_ids[0].tolist()
    expected = expected_tokens(reference, prompt, 12)
    stop = expected[5]
    assert list(generate(ours, prompt, 12, stop_ids={stop})) == expected[:expected.index(stop)]


def test_7_generate_streams(ours, reference):
    """Tokens must come out as they are made, not all at the end."""
    calls = []
    hook = ours.register_forward_hook(lambda *_: calls.append(1))
    try:
        next(iter(generate(ours, reference.token_ids[0].tolist(), 12)))
    finally:
        hook.remove()
    assert len(calls) == 1
