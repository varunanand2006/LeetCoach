"""Qwen3's forward pass.

Layer and parameter names match Qwen's weight files, so don't rename them.

Shapes: B = batch, T = tokens, H = hidden_size, D = head_dim,
        N = num_attention_heads, K = num_key_value_heads
"""
import torch
import torch.nn.functional as F
from torch import nn

from engine.config import ModelConfig


class RMSNorm(nn.Module):
    def __init__(self, size, eps):
        super().__init__()
        self.weight = nn.Parameter(torch.ones(size))
        self.eps = eps

    def forward(self, x):
        """Scale the last dimension to a root mean square of 1, then multiply by weight."""
        # Works in float32 inside, which matters: squaring loses too much in bfloat16. Written
        # out by hand this is eight operations, and on a GPU this one call is a single one.
        return F.rms_norm(x, self.weight.shape, self.weight, self.eps)


class MLP(nn.Module):
    def __init__(self, config: ModelConfig):
        super().__init__()
        self.gate_proj = nn.Linear(config.hidden_size, config.intermediate_size, bias=False)
        self.up_proj = nn.Linear(config.hidden_size, config.intermediate_size, bias=False)
        self.down_proj = nn.Linear(config.intermediate_size, config.hidden_size, bias=False)

    def forward(self, x):
        """SwiGLU: the SiLU of one projection gates the other. (B, T, H) -> (B, T, H)"""
        return self.down_proj(F.silu(self.gate_proj(x)) * self.up_proj(x))


def rope(config: ModelConfig, positions):
    """Cosines and sines for rotary position encoding. (..., T) -> two of (..., T, D / 2)

    positions is an argument, rather than always 0..T-1, because with a KV cache the new
    token sits at position 500, not 0, and at a different position in every row of a batch.
    """
    exponents = torch.arange(0, config.head_dim, 2, device=positions.device).float() / config.head_dim
    # Early pairs turn quickly with position and late ones slowly, like the hands of a clock.
    angles = positions.float()[..., None] / config.rope_theta ** exponents
    return angles.cos(), angles.sin()


def apply_rope(x, cos, sin):
    """Rotate queries or keys by position. (B, heads, T, D) -> same shape.

    Qwen rotates element i together with element i + D/2. The original RoPE paper pairs
    neighbours (2i, 2i + 1), which gives wrong output with these weights.
    """
    first, second = x.chunk(2, dim=-1)
    # Matching dtypes keeps a half-precision model from being promoted to float32.
    cos, sin = cos.to(x.dtype), sin.to(x.dtype)
    # addcmul multiplies and adds in one operation.
    return torch.cat((torch.addcmul(first * cos, second, sin, value=-1),
                      torch.addcmul(second * cos, first, sin)), dim=-1)


def causal_mask(positions, span):
    """Which of the first `span` positions each token may see: itself and earlier ones.

    positions is (B, T), the result (B, 1, T, span). In a padded batch this hides the padding
    too, because padding always comes after a row's newest token.
    """
    return (torch.arange(span, device=positions.device) <= positions[..., None])[:, None]


class Attention(nn.Module):
    def __init__(self, config: ModelConfig, layer):
        super().__init__()
        self.layer = layer
        self.num_heads = config.num_attention_heads
        self.num_kv_heads = config.num_key_value_heads
        self.head_dim = config.head_dim
        hidden, dim = config.hidden_size, config.head_dim
        self.q_proj = nn.Linear(hidden, self.num_heads * dim, bias=False)
        self.k_proj = nn.Linear(hidden, self.num_kv_heads * dim, bias=False)
        self.v_proj = nn.Linear(hidden, self.num_kv_heads * dim, bias=False)
        self.o_proj = nn.Linear(self.num_heads * dim, hidden, bias=False)
        # New in Qwen3: queries and keys are normalized per head, before the rotation.
        self.q_norm = RMSNorm(dim, config.rms_norm_eps)
        self.k_norm = RMSNorm(dim, config.rms_norm_eps)

    def forward(self, x, cos, sin, mask, cache=None):
        """Causal grouped-query attention. (B, T, H) -> (B, T, H)

        With a cache, x holds only the new tokens, and they also attend to the cached ones.

        There are fewer key/value heads than query heads, so N / K query heads share each
        one. A token may attend to itself and earlier tokens, never later ones.
        """
        batch, tokens, _ = x.shape

        def split_heads(projected):
            return projected.view(batch, tokens, -1, self.head_dim)

        q = self.q_norm(split_heads(self.q_proj(x))).transpose(1, 2)
        k = self.k_norm(split_heads(self.k_proj(x))).transpose(1, 2)
        v = split_heads(self.v_proj(x)).transpose(1, 2)
        # Together, because one large operation costs a GPU less than two small ones.
        q, k = apply_rope(torch.cat((q, k), dim=1), cos, sin).split((self.num_heads, self.num_kv_heads), dim=1)

        if cache is not None:
            k, v = cache.append(self.layer, k, v)

        # Neighbouring query heads share a key/value head. Instead of copying keys and values
        # once per query head, line those heads' queries up as extra rows of one shared head.
        shared_by = self.num_heads // self.num_kv_heads
        q = q.reshape(batch, self.num_kv_heads, shared_by * tokens, self.head_dim)
        if tokens > 1:  # a single token's mask already fits every row
            mask = mask.repeat(1, 1, shared_by, 1)
        out = F.scaled_dot_product_attention(q, k, v, attn_mask=mask)
        out = out.reshape(batch, self.num_heads, tokens, self.head_dim)
        return self.o_proj(out.transpose(1, 2).reshape(batch, tokens, -1))


class Block(nn.Module):
    def __init__(self, config: ModelConfig, layer):
        super().__init__()
        self.input_layernorm = RMSNorm(config.hidden_size, config.rms_norm_eps)
        self.self_attn = Attention(config, layer)
        self.post_attention_layernorm = RMSNorm(config.hidden_size, config.rms_norm_eps)
        self.mlp = MLP(config)

    def forward(self, x, cos, sin, mask, cache=None):
        """Attention, then the MLP. Each gets a normalized input and adds to a residual."""
        x = x + self.self_attn(self.input_layernorm(x), cos, sin, mask, cache)
        return x + self.mlp(self.post_attention_layernorm(x))


class Qwen3(nn.Module):
    def __init__(self, config: ModelConfig):
        super().__init__()
        self.config = config
        self.embed_tokens = nn.Embedding(config.vocab_size, config.hidden_size)
        self.layers = nn.ModuleList(Block(config, layer) for layer in range(config.num_hidden_layers))
        self.norm = RMSNorm(config.hidden_size, config.rms_norm_eps)
        # Small Qwen3 models have no output matrix. They reuse embed_tokens.weight.
        self.lm_head = (
            None if config.tie_word_embeddings
            else nn.Linear(config.hidden_size, config.vocab_size, bias=False)
        )

    def forward(self, token_ids, cache=None, last_only=False):
        """Token IDs (B, T) -> a score for every possible next token (B, T, vocab_size).

        cache is a BatchView. With one, token_ids holds only the tokens it doesn't have yet.
        last_only scores just each row's newest token, which is all that generating needs.
        """
        if cache is None:
            span = token_ids.shape[1]
            positions = torch.arange(span, device=token_ids.device)[None]
        else:
            span, positions = cache.span, cache.positions
        mask = causal_mask(positions, span)
        x = self.embed_tokens(token_ids)
        # Prepared once here rather than in every layer. The rotation is the same for every head.
        cos, sin = (part[:, None].to(x.dtype) for part in rope(self.config, positions))
        mask = torch.zeros((), dtype=x.dtype, device=x.device).masked_fill(~mask, float("-inf"))
        for layer in self.layers:
            x = layer(x, cos, sin, mask, cache)
        if last_only:
            x = x[:, -1:] if cache is None or cache.newest is None else x.gather(
                1, cache.newest[:, None, None].expand(-1, 1, x.shape[-1]))
        x = self.norm(x)
        if self.lm_head is None:
            return F.linear(x, self.embed_tokens.weight)
        return self.lm_head(x)
