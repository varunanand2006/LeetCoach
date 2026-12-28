import torch

from engine.cache import BLOCK_SIZE, BatchView

# Longest cache a recording covers, in blocks: 512, 768, 1024, 1536 and 2048 tokens.
WIDTHS = (32, 48, 64, 96, 128)


class RecordedDecode:
    """The pass that gives every running request one more token, recorded and replayed.

    Normally the CPU launches each of the pass's couple of thousand GPU operations, which takes
    longer than some of them run. A CUDA graph records them once, then launches them all with
    one command.

    A recording only fits one shape, so batches are padded up to a few fixed sizes. Padding
    rows write to the pool's scratch block and are thrown away. Without a GPU nothing is
    recorded, but everything else is the same, so the CPU tests cover all but the replay.
    """

    def __init__(self, model, pool, max_batch):
        self.model, self.pool = model, pool
        self.batches = [size for size in (1, 2, 4, 8, 16, 32) if size < max_batch] + [max_batch]
        self.on_gpu = pool.keys.device.type == "cuda"
        self._recordings = {}
        self._memory = torch.cuda.graph_pool_handle() if self.on_gpu else None

    def fits(self, block_lists):
        return max(map(len, block_lists)) <= WIDTHS[-1]

    def run(self, tokens, block_lists, lengths):
        """Scores for the next token of each row, (B, vocab_size). Valid until the next run."""
        batch = next(size for size in self.batches if size >= len(tokens))
        width = next(size for size in WIDTHS if size >= max(map(len, block_lists)))
        scratch = self.pool.scratch
        rows = [[token, length, *blocks, *[scratch] * (width - len(blocks))]
                for token, length, blocks in zip(tokens, lengths, block_lists)]
        rows += [[0, 0, *[scratch] * width]] * (batch - len(rows))
        return self._replay(batch, width, torch.tensor(rows))[:len(tokens)]

    def record_all(self):
        """Make every recording now, so no request has to wait for one."""
        for batch in self.batches:
            for width in WIDTHS:
                self.run([0] * batch, [[self.pool.scratch] * width] * batch, [0] * batch)

    @torch.inference_mode()
    def _replay(self, batch, width, rows):
        if not self.on_gpu:
            return self._forward(rows)
        if (batch, width) not in self._recordings:
            inputs = rows.to(self.pool.keys.device)
            self._forward(inputs)  # PyTorch does some one-time setup that must not be recorded
            graph = torch.cuda.CUDAGraph()
            with torch.cuda.graph(graph, pool=self._memory):
                scores = self._forward(inputs)
            self._recordings[batch, width] = graph, inputs, scores
        graph, inputs, scores = self._recordings[batch, width]
        # The recording always reads and writes the same memory, so refill its inputs in place.
        inputs.copy_(rows)
        graph.replay()
        return scores

    def _forward(self, rows):
        view = BatchView(self.pool, rows[:, 2:], rows[:, 1:2])
        return self.model(rows[:, :1], view, last_only=True)[:, -1]
