from collections import OrderedDict

import torch

BLOCK_SIZE = 16


def blocks_for(tokens):
    return -(-tokens // BLOCK_SIZE)


class BlockPool:
    """All of the KV cache's memory, split into blocks of 16 tokens.

    A request holds a list of blocks that can sit anywhere in the pool, and takes another
    only when it fills the last one. So it never holds more than 15 tokens of unused room,
    and freed blocks fit any other request.

    A full block can be registered under a key that identifies its contents. Requests with
    the same key share the block. When nobody holds it any more its contents stay findable,
    until the memory is needed and it is the least recently used.
    """

    def __init__(self, config, num_blocks, dtype=torch.float32, device="cpu"):
        # One extra block that no request ever gets, for writes that don't matter.
        self.scratch = num_blocks
        shape = (config.num_hidden_layers, num_blocks + 1, BLOCK_SIZE, config.num_key_value_heads, config.head_dim)
        self.keys = torch.zeros(shape, dtype=dtype, device=device)
        self.values = torch.zeros(shape, dtype=dtype, device=device)
        self.num_blocks = num_blocks
        self.pinned = set()
        self._holders = [0] * num_blocks
        self._empty = list(range(num_blocks))
        self._reusable = OrderedDict()  # registered but unheld, least recently used first
        self._block_of = {}
        self._key_of = {}

    @property
    def bytes(self):
        return self.keys.nbytes + self.values.nbytes

    @property
    def free_blocks(self):
        return len(self._empty) + len(self._reusable)

    def allocate(self, count):
        if count > self.free_blocks:
            raise RuntimeError(f"{count} blocks needed, {self.free_blocks} free")
        blocks = []
        for _ in range(count):
            if self._empty:
                block = self._empty.pop()
            else:
                block, _ = self._reusable.popitem(last=False)
                del self._block_of[self._key_of.pop(block)]
            self._holders[block] = 1
            blocks.append(block)
        return blocks

    def release(self, blocks):
        # Last block first, so that a sequence is evicted from its end. Without its
        # beginning, the rest could never be found again.
        for block in reversed(blocks):
            # Two requests writing to one block would silently corrupt both replies.
            if not self._holders[block]:
                raise RuntimeError(f"block {block} released twice")
            self._holders[block] -= 1
            if not self._holders[block]:
                if block in self._key_of:
                    self._reusable[block] = None
                else:
                    self._empty.append(block)

    def register(self, block, key):
        """Make a full block findable. Its contents must never change afterwards."""
        # Two requests may have computed the same thing at once. The first one stays.
        if key not in self._block_of:
            self._block_of[key] = block
            self._key_of[block] = key

    def acquire(self, key):
        """Hold the block registered under key and return it, or None if there isn't one."""
        block = self._block_of.get(key)
        if block is not None:
            self._holders[block] += 1
            self._reusable.pop(block, None)
        return block

    def pin(self, blocks):
        """Turn the caller's hold on these blocks into a permanent one."""
        self.pinned.update(blocks)


class BatchView:
    """Lets the model read and write several requests' blocks as one padded batch.

    Made fresh for every forward pass. Row i of table lists that request's blocks, and row i of
    positions says where its new tokens go.
    """

    def __init__(self, pool, table, positions, newest=None):
        self.pool, self.table, self.positions = pool, table, positions
        self.newest = newest  # which new token is each row's last real one, or None if all are real
        self.span = table.shape[1] * BLOCK_SIZE
        self.write_block = table.gather(1, positions // BLOCK_SIZE)
        self.write_offset = positions % BLOCK_SIZE

    @classmethod
    def of(cls, pool, block_lists, lengths, new_tokens):
        """Row i has lengths[i] tokens cached in block_lists[i] and adds new_tokens[i] more.

        Short rows are padded at the end, both in blocks and in new tokens. Padding is never
        read, because the causal mask hides everything after a row's own newest token. It is
        written, though, so it goes to the scratch block or to a row's own unused room.
        """
        device, longest = pool.keys.device, max(new_tokens)
        width = blocks_for(max(lengths) + longest)
        table = torch.tensor([blocks + [pool.scratch] * (width - len(blocks)) for blocks in block_lists], device=device)
        positions = torch.tensor(lengths, device=device)[:, None] + torch.arange(longest, device=device)
        newest = None if min(new_tokens) == longest else torch.tensor([n - 1 for n in new_tokens], device=device)
        return cls(pool, table, positions, newest)

    def append(self, layer, keys, values):
        """Store one layer's new (B, K, T, D) and return the full history, (B, K, span, D)."""
        return self._append(self.pool.keys[layer], keys), self._append(self.pool.values[layer], values)

    def _append(self, blocks, new):
        blocks[self.write_block, self.write_offset] = new.transpose(1, 2)
        # Copies the batch's blocks side by side. vLLM avoids this copy with GPU code that
        # reads scattered blocks directly.
        return blocks[self.table].flatten(1, 2).transpose(1, 2)
