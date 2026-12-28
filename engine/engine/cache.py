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
        shape = (config.num_hidden_layers, num_blocks, BLOCK_SIZE, config.num_key_value_heads, config.head_dim)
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

    Made fresh for every forward pass. Row i already has lengths[i] tokens cached in
    block_lists[i], and every row adds the same number of new tokens.
    """

    def __init__(self, pool, block_lists, lengths, new_tokens):
        device = pool.keys.device
        self.pool = pool
        self.span = max(lengths) + new_tokens
        width = blocks_for(self.span)
        # Rows shorter than the longest are padded with block 0. Its contents don't matter:
        # the causal mask already hides every position after a row's own newest token.
        self.table = torch.tensor(
            [(blocks + [0] * width)[:width] for blocks in block_lists], device=device)
        self.positions = torch.tensor(lengths, device=device)[:, None] + torch.arange(new_tokens, device=device)
        self.write_block = self.table.gather(1, self.positions // BLOCK_SIZE)
        self.write_offset = self.positions % BLOCK_SIZE

    def append(self, layer, keys, values):
        """Store one layer's new (B, K, T, D) and return the full history, (B, K, span, D)."""
        return self._append(self.pool.keys[layer], keys), self._append(self.pool.values[layer], values)

    def _append(self, blocks, new):
        blocks[self.write_block, self.write_offset] = new.transpose(1, 2)
        # Copies the batch's blocks side by side. vLLM avoids this copy with GPU code that
        # reads scattered blocks directly.
        return blocks[self.table].flatten(1, 2)[:, :self.span].transpose(1, 2)
