"""The cache may only change speed. Every answer has to match the uncached model."""
import pytest
import torch

from conftest import TINY, close
from engine.cache import BLOCK_SIZE, BatchView, BlockPool, blocks_for
from engine.config import ModelConfig

LENGTH = 40  # spans three blocks


@pytest.fixture(autouse=True)
def no_gradients():
    with torch.inference_mode():
        yield


def dirty_pool(blocks):
    """A pool full of junk, like one that has already served other requests."""
    pool = BlockPool(TINY, blocks)
    pool.keys.fill_(1e4)
    pool.values.fill_(1e4)
    return pool


@pytest.mark.parametrize("chunks", [
    [LENGTH],               # the whole prompt at once
    [1] * LENGTH,           # one token at a time
    [21] + [1] * 19,        # a prompt, then generation
    [5, 1, 14, 20],         # several tokens onto a cache that isn't empty, as prefix caching will do
], ids=lambda c: f"{len(c)}_chunks")
def test_cached_logits_match(ours, chunks):
    ids = torch.randint(0, TINY.vocab_size, (2, LENGTH), generator=torch.Generator().manual_seed(1))
    pool = dirty_pool(8)
    blocks = [[6, 1, 3], [0, 7, 2]]  # scattered and out of order
    done, scores = 0, []
    for piece in ids.split(chunks, dim=1):
        scores.append(ours(piece, BatchView.of(pool, blocks, [done, done], [piece.shape[1]] * 2)))
        done += piece.shape[1]
    close(torch.cat(scores, dim=1), ours(ids), 1e-2)


@pytest.mark.parametrize("new_tokens", [1, 5])
def test_rows_of_different_lengths(ours, new_tokens):
    """The heart of batching: each row must act as if it were alone."""
    lengths = [3, 30, 16, 15]
    rows = [torch.randint(0, TINY.vocab_size, (1, n + new_tokens), generator=torch.Generator().manual_seed(n))
            for n in lengths]
    pool = dirty_pool(16)
    blocks = [pool.allocate(blocks_for(n + new_tokens)) for n in lengths]
    for row, own, n in zip(rows, blocks, lengths):
        ours(row[:, :n], BatchView.of(pool, [own], [0], [n]))
    together = ours(torch.cat([row[:, n:] for row, n in zip(rows, lengths)]),
                    BatchView.of(pool, blocks, lengths, [new_tokens] * 4))
    for i, row in enumerate(rows):
        close(together[i:i + 1], ours(row)[:, -new_tokens:], 1e-2)


def test_last_only(ours, reference):
    close(ours(reference.token_ids, last_only=True), reference.logits[:, -1:], 1e-2)


def test_pool_bookkeeping():
    pool = BlockPool(TINY, 5)
    first, second = pool.allocate(2), pool.allocate(3)
    assert sorted(first + second) == [0, 1, 2, 3, 4] and pool.free_blocks == 0
    with pytest.raises(RuntimeError, match="1 blocks needed, 0 free"):
        pool.allocate(1)
    pool.release(first)
    assert pool.free_blocks == 2
    with pytest.raises(RuntimeError, match="twice"):
        pool.release(first)


def test_blocks_for():
    assert [blocks_for(n) for n in (0, 1, BLOCK_SIZE, BLOCK_SIZE + 1)] == [0, 1, 1, 2]


def test_size_on_the_gpu():
    """147,456 bytes per token for Qwen3-4B in bfloat16. This decides how many requests fit."""
    qwen3_4b = ModelConfig(
        vocab_size=151936, hidden_size=2560, intermediate_size=9728, num_hidden_layers=36,
        num_attention_heads=32, num_key_value_heads=8, head_dim=128, rms_norm_eps=1e-6,
        rope_theta=1_000_000, tie_word_embeddings=True)
    pool = BlockPool(qwen3_4b, 100, dtype=torch.bfloat16, device="meta")
    assert pool.bytes == 101 * BLOCK_SIZE * 147_456
