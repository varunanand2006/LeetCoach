import torch


def pick_tokens(scores, requests, generator):
    """Choose each row's next token from its scores, (B, vocab_size). Returns a list of IDs.

    Temperature 0 always takes the best token. Above that, tokens are drawn at random, with
    top_p limiting the draw to the likeliest ones that together make up that much probability.
    """
    tokens = scores.argmax(-1)
    rows = [i for i, r in enumerate(requests) if r.temperature > 0]
    if rows:
        def column(name):
            return torch.tensor([[getattr(requests[i], name)] for i in rows], device=scores.device)

        odds = torch.softmax(scores[rows].float() / column("temperature"), dim=-1)
        odds, order = odds.sort(dim=-1, descending=True)
        # Drop a token if those ahead of it already reach top_p. The best one always stays.
        ahead = odds.cumsum(-1) - odds
        odds[ahead >= column("top_p")] = 0
        choice = torch.multinomial(odds, 1, generator=generator)
        tokens[rows] = order.gather(1, choice).squeeze(1)
    return tokens.tolist()
