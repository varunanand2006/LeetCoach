from collections import deque

import torch

from engine.cache import BLOCK_SIZE, BatchView, BlockPool, blocks_for
from engine.decode import RecordedDecode
from engine.sampling import pick_tokens
from engine.scheduler import Request, Scheduler


# How much of an early prompt to read at once. A real request can arrive while it runs, so this
# is the longest it could be held up by one: about 60 ms on an L4.
PREFILL_CHUNK = 256


class Engine:
    """Runs many requests at once. Submit requests, then call step() until idle.

    Batching is continuous: requests join and leave between any two tokens, so a short
    reply never waits for a long one that started with it. Not thread safe.
    """

    def __init__(self, model, cache_tokens, max_batch=16, max_prefill_tokens=2048, prefix_cache=True,
                 record_decode=False, max_group_tokens=512):
        weight = model.embed_tokens.weight
        self.model, self.device = model, weight.device
        self.pool = BlockPool(model.config, blocks_for(cache_tokens), weight.dtype, weight.device)
        self.random = torch.Generator(weight.device)
        self.random.seed()
        self.scheduler = Scheduler(self.pool, max_batch, max_prefill_tokens, prefix_cache, max_group_tokens)
        # Off by default: on an L4 it saves 1 ms per token for one request but costs 10 ms at 16.
        self.decode = RecordedDecode(model, self.pool, max_batch) if record_decode else None

        # Only the newest few. Whoever asked for an older one has probably moved on.
        self.prefills = deque(maxlen=16)
        self.prefilled_tokens = 0

    def submit(self, prompt_ids, max_new_tokens, stop_ids=(), shared_length=0, owner=None,
               temperature=0.0, top_p=1.0):
        """Queue a prompt. See Request for shared_length and owner, which decide who may reuse it."""
        request = Request(prompt_ids, max_new_tokens, stop_ids, shared_length, owner, temperature, top_p)
        self.scheduler.add(request)
        return request

    def cancel(self, request):
        if request.finish_reason is None:
            self.scheduler.finish(request, "cancelled")

    def pin(self, prefix_ids):
        """Compute a public prefix now and keep it forever, so even its first user is fast.

        Only whole blocks are kept. Pin at startup, before any requests.
        """
        if self.busy:
            raise RuntimeError("pin prefixes before submitting requests")
        whole = len(prefix_ids) // BLOCK_SIZE * BLOCK_SIZE
        request = Request(prefix_ids[:whole], 1, shared_length=whole)
        request.blocks = self.scheduler.find_prefix(request, whole)
        request.cached = request.registered = len(request.blocks) * BLOCK_SIZE
        if request.cached < whole:
            request.blocks += self.pool.allocate(blocks_for(whole - request.cached))
            self._forward([request])
        self.pool.pin(request.blocks)

    def prefill(self, prefix_ids):
        """Read a public prefix that someone will probably need soon, once there's nothing else to do.

        This is only a head start. The result sits in the prefix cache like any other text, holds
        no memory, and is evicted first come first served, so it can't slow down a real request.
        """
        whole = len(prefix_ids) // BLOCK_SIZE * BLOCK_SIZE
        if whole and self.scheduler.prefix_cache:
            self.prefills.append(Request(prefix_ids[:whole], 1, shared_length=whole))

    @property
    def busy(self):
        """Whether anyone is waiting for a reply. Early prompts don't count."""
        return bool(self.scheduler.waiting or self.scheduler.running)

    @property
    def idle(self):
        return not self.busy and not self.prefills

    def step(self):
        """Advance every active request by at most one token. Returns [(request, token), ...].

        A request that hits a stop token finishes without producing one, so check
        finish_reason to see who is done.
        """
        return [pair for produced in self.advance() for pair in produced]

    def advance(self):
        """One step, yielding tokens after each forward pass so none waits for the others."""
        if not self.busy:
            if self.prefills:
                self._prefill_chunk()
            return
        running = self.scheduler.grow()
        if running:
            yield self._run(running)
        for group in self.scheduler.admit():
            yield self._run(group)

    def _prefill_chunk(self):
        """Read the next piece of the newest early prompt.

        Nothing is held between pieces. Each one finds the last through the prefix cache, so a
        real request that arrives in between can take the memory, or reuse what's done so far.
        """
        request = self.prefills[-1]
        total = len(request.tokens)
        blocks = self.scheduler.find_prefix(request, total)
        cached = len(blocks) * BLOCK_SIZE
        count = min(PREFILL_CHUNK, total - cached)
        if not count or self.pool.free_blocks < blocks_for(count):
            self.prefills.pop()  # finished, or there's no room for it
        else:
            request.blocks = blocks = blocks + self.pool.allocate(blocks_for(count))
            request.cached = request.registered = cached
            self._forward([request], count)
            self.prefilled_tokens += count
        self.pool.release(blocks)

    def _run(self, requests):
        """Pick each request's next token and finish the ones that are done."""
        produced = []
        for request, token in zip(requests, self._forward(requests)):
            if token in request.stop_ids:
                self.scheduler.finish(request, "stop")
                continue
            request.tokens.append(token)
            produced.append((request, token))
            if len(request.output) == request.max_new_tokens:
                self.scheduler.finish(request, "length")
        return produced

    @torch.inference_mode()
    def _forward(self, requests, limit=None):
        """Process the tokens these requests haven't cached yet. Returns each one's next token.

        limit stops after that many tokens, when only the cache matters.
        """
        inputs = [r.tokens[r.cached:][:limit] for r in requests]
        blocks, lengths = [r.blocks for r in requests], [r.cached for r in requests]
        counts = [len(tokens) for tokens in inputs]
        if self.decode and max(counts) == 1 and self.decode.fits(blocks):
            scores = self.decode.run([tokens[0] for tokens in inputs], blocks, lengths)
        else:
            view = BatchView.of(self.pool, blocks, lengths, counts)
            padded = [tokens + [0] * (max(counts) - len(tokens)) for tokens in inputs]
            scores = self.model(torch.tensor(padded, device=self.device), view, last_only=True)[:, -1]
        for request, count in zip(requests, counts):
            request.cached += count
            self.scheduler.register(request)
        return pick_tokens(scores, requests, self.random)
