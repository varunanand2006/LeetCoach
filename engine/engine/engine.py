import torch

from engine.cache import BLOCK_SIZE, BatchView, BlockPool, blocks_for
from engine.sampling import pick_tokens
from engine.scheduler import Request, Scheduler


class Engine:
    """Runs many requests at once. Submit requests, then call step() until idle.

    Batching is continuous: requests join and leave between any two tokens, so a short
    reply never waits for a long one that started with it. Not thread safe.
    """

    def __init__(self, model, cache_tokens, max_batch=16, max_prefill_tokens=2048, prefix_cache=True):
        weight = model.embed_tokens.weight
        self.model, self.device = model, weight.device
        self.pool = BlockPool(model.config, blocks_for(cache_tokens), weight.dtype, weight.device)
        self.random = torch.Generator(weight.device)
        self.random.seed()
        self.scheduler = Scheduler(self.pool, max_batch, max_prefill_tokens, prefix_cache)

    def submit(self, prompt_ids, max_new_tokens, stop_ids=(), shared_length=0, owner=None,
               temperature=0.0, top_p=1.0):
        """Queue a prompt. See Request for shared_length and owner, which decide who may reuse it."""
        request = Request(prompt_ids, max_new_tokens, stop_ids, shared_length, owner, temperature, top_p)
        self.scheduler.add(request)
        return request

    def cancel(self, request):
        if request.finish_reason is None:
            self.scheduler.finish(request, "cancelled")

    @torch.inference_mode()
    def pin(self, prefix_ids):
        """Compute a public prefix now and keep it forever, so even its first user is fast.

        Only whole blocks are kept. Pin at startup, before any requests.
        """
        if not self.idle:
            raise RuntimeError("pin prefixes before submitting requests")
        whole = len(prefix_ids) // BLOCK_SIZE * BLOCK_SIZE
        request = Request(prefix_ids[:whole], 1, shared_length=whole)
        request.blocks = self.scheduler.find_prefix(request, whole)
        request.cached = request.registered = len(request.blocks) * BLOCK_SIZE
        if request.cached < whole:
            request.blocks += self.pool.allocate(blocks_for(whole - request.cached))
            self._forward([request])
        self.pool.pin(request.blocks)

    @property
    def idle(self):
        return not self.scheduler.waiting and not self.scheduler.running

    @torch.inference_mode()
    def step(self):
        """Advance every active request by at most one token. Returns [(request, token), ...].

        A request that hits a stop token finishes without producing one, so check
        finish_reason to see who is done.
        """
        produced = []
        running = self.scheduler.grow()
        if running:
            produced += self._run(running)
        # Prompts differ in length, so each is read alone rather than padded to the longest.
        for request in self.scheduler.admit():
            produced += self._run([request])
        return produced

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

    def _forward(self, requests):
        """Process the tokens these requests haven't cached yet. Returns each one's next token."""
        inputs = [r.tokens[r.cached:] for r in requests]
        new_tokens = len(inputs[0])
        view = BatchView(self.pool, [r.blocks for r in requests], [r.cached for r in requests], new_tokens)
        scores = self.model(torch.tensor(inputs, device=self.device), view, last_only=True)
        for request in requests:
            request.cached += new_tokens
            self.scheduler.register(request)
        return pick_tokens(scores[:, -1], requests, self.random)
