import torch

from engine.engine import Engine


def generate(model, prompt_ids, max_new_tokens, stop_ids=(), use_cache=True):
    """Yield one reply's token IDs as they are made, always taking the highest-scoring token.

    Stops after max_new_tokens, or on any ID in stop_ids, which is not yielded.

    use_cache=False reruns the model on the whole sequence for every token. It is the
    simplest correct version, for checking the engine and measuring what it saves.
    """
    if not use_cache:
        yield from _generate_uncached(model, prompt_ids, max_new_tokens, stop_ids)
        return
    engine = Engine(model, cache_tokens=len(prompt_ids) + max_new_tokens)
    engine.submit(prompt_ids, max_new_tokens, stop_ids)
    while not engine.idle:
        for _, token in engine.step():
            yield token


def _generate_uncached(model, prompt_ids, max_new_tokens, stop_ids):
    ids = list(prompt_ids)
    for _ in range(max_new_tokens):
        with torch.inference_mode():
            inputs = torch.tensor([ids], device=model.embed_tokens.weight.device)
            token = model(inputs, last_only=True)[0, -1].argmax().item()
        if token in stop_ids:
            return
        yield token
        ids.append(token)
