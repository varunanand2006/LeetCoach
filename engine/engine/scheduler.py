import hashlib
from array import array
from collections import deque

from engine.cache import BLOCK_SIZE, blocks_for


class Request:
    """One prompt and its reply.

    The first shared_length tokens are public, like the rules and the problem, and any request
    may reuse them. Later tokens can hold someone's code, so only requests with the same owner
    reuse those. Reuse is visible from outside, because it makes a reply start sooner: sharing
    code between users would let one person test whether another had written something.
    """

    def __init__(self, prompt_ids, max_new_tokens, stop_ids=(), shared_length=0, owner=None,
                 temperature=0.0, top_p=1.0):
        self.tokens = list(prompt_ids)
        self.prompt_length = len(self.tokens)
        self.max_new_tokens = max_new_tokens
        self.stop_ids = frozenset(stop_ids)
        self.temperature = temperature
        self.top_p = top_p
        self.blocks = []
        # How many of self.tokens have their keys and values in self.blocks.
        self.cached = 0
        # How many of those have been offered to other requests.
        self.registered = 0
        # How many prompt tokens the prefix cache saved.
        self.reused = 0
        self.shared_length = shared_length
        self._owner = None if owner is None else hashlib.sha256(owner.encode()).digest()
        self._block_keys = []
        # None while unfinished, then "stop", "length" or "cancelled".
        self.finish_reason = None

    @property
    def output(self):
        return self.tokens[self.prompt_length:]

    def block_key(self, index):
        """Identifies the contents of a full block, or None if nobody may reuse it.

        Each key includes the one before it, because a token's keys and values depend on
        everything that came earlier. Equal keys mean the whole text up to there is equal.
        """
        while len(self._block_keys) <= index:
            i = len(self._block_keys)
            end = (i + 1) * BLOCK_SIZE
            scope = b"public" if end <= self.shared_length else self._owner
            if scope is None:
                return None
            tokens = array("q", self.tokens[end - BLOCK_SIZE:end]).tobytes()
            parent = self._block_keys[-1] if i else b""
            self._block_keys.append(hashlib.sha256(parent + scope + tokens).digest())
        return self._block_keys[index]


class Scheduler:
    """Decides who runs, who waits, and who holds which blocks. Never touches the model.

    First come, first served. Requests take memory as they grow instead of reserving their
    worst case, so more fit at once. The price is that memory can run out mid-reply. Then
    the newest request gives its blocks up and is recomputed later, which costs time but
    never changes its answer.
    """

    def __init__(self, pool, max_batch, max_prefill_tokens, prefix_cache=True):
        self.pool = pool
        self.max_batch = max_batch
        self.max_prefill_tokens = max_prefill_tokens
        self.prefix_cache = prefix_cache
        self.waiting = deque()
        self.running = []  # oldest first
        self.preemptions = 0

    def add(self, request):
        if not request.tokens or request.max_new_tokens < 1:
            raise ValueError("a request needs a prompt and at least one new token")
        # The final token is never fed back in, so it needs no room.
        most = blocks_for(request.prompt_length + request.max_new_tokens - 1)
        available = self.pool.num_blocks - len(self.pool.pinned)
        if most > available:
            raise ValueError(f"request could need {most} blocks, the cache only has {available}")
        self.waiting.append(request)

    def grow(self):
        """Give every running request room for its next token. Returns those still running."""
        for request in list(self.running):
            missing = blocks_for(len(request.tokens)) - len(request.blocks)
            while request in self.running and self.pool.free_blocks < missing:
                self._preempt(self.running[-1])
            if request in self.running:
                request.blocks += self.pool.allocate(missing)
        return list(self.running)

    def admit(self):
        """Yield waiting requests as they join the batch, while there is room.

        Run each one before asking for the next. Then requests that arrive together can
        already reuse what the first of them computed.
        """
        first, budget = True, self.max_prefill_tokens
        while self.waiting and len(self.running) < self.max_batch:
            request = self.waiting[0]
            # The last token always has to run, because its output picks the next token.
            reused = self.find_prefix(request, len(request.tokens) - 1)
            cached = len(reused) * BLOCK_SIZE
            needed = blocks_for(len(request.tokens)) - len(reused)
            # Leave everyone a spare block to grow into, or the newcomer would soon be preempted.
            spare = len(self.running) + 1 if self.running else 0
            # Reading prompts holds up everyone else's replies, so limit it per step.
            too_long = not first and len(request.tokens) - cached > budget
            if self.pool.free_blocks < needed + spare or too_long:
                self.pool.release(reused)
                return
            first = False
            budget -= len(request.tokens) - cached
            self.waiting.popleft()
            request.blocks = reused + self.pool.allocate(needed)
            request.cached = request.registered = cached
            if not request.output:
                request.reused = cached
            self.running.append(request)
            yield request

    def find_prefix(self, request, limit):
        """Hold and return the blocks already computed for the start of a request."""
        blocks = []
        while self.prefix_cache and (len(blocks) + 1) * BLOCK_SIZE <= limit:
            key = request.block_key(len(blocks))
            block = None if key is None else self.pool.acquire(key)
            if block is None:
                break
            blocks.append(block)
        return blocks

    def register(self, request):
        """Let others reuse the blocks this request has filled since last time."""
        while self.prefix_cache and request.registered + BLOCK_SIZE <= request.cached:
            index = request.registered // BLOCK_SIZE
            key = request.block_key(index)
            if key is None:
                break
            self.pool.register(request.blocks[index], key)
            request.registered += BLOCK_SIZE

    def finish(self, request, reason):
        if request in self.running:
            self.running.remove(request)
        else:
            self.waiting.remove(request)
        self._release(request)
        request.finish_reason = reason

    def _preempt(self, request):
        self.running.remove(request)
        self._release(request)
        # Ahead of everyone who hasn't started yet.
        self.waiting.appendleft(request)
        self.preemptions += 1

    def _release(self, request):
        self.pool.release(request.blocks)
        request.blocks = []
        request.cached = request.registered = 0
