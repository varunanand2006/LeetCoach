"""Each test feeds our layer the exact input Hugging Face's layer received."""
import pytest
import torch

from conftest import TINY, close
from engine.model import Qwen3, RMSNorm, apply_rope, causal_mask, rope


def placement(tokens):
    """The position inputs a layer gets when a whole sequence is processed at once."""
    positions = torch.arange(tokens)
    return *rope(TINY, positions), causal_mask(positions[None], tokens)


@pytest.fixture(autouse=True)
def no_gradients():
    with torch.inference_mode():
        yield


def test_1_rms_norm(ours, reference):
    name = "layers.0.input_layernorm"
    close(ours.layers[0].input_layernorm(reference.inputs[name]), reference.outputs[name])


def test_1_rms_norm_half_precision(reference):
    from transformers.models.qwen3.modeling_qwen3 import Qwen3RMSNorm

    x = (torch.randn(4, 50, 48) * 30).to(torch.bfloat16)
    theirs, ours = (cls(48, 1e-6).to(torch.bfloat16) for cls in (Qwen3RMSNorm, RMSNorm))
    assert torch.equal(ours(x), theirs(x))


def test_1_rms_norm_of_zeros_is_zero(ours):
    zeros = torch.zeros(1, 1, TINY.hidden_size)
    close(ours.norm(zeros), zeros)


def test_2_mlp(ours, reference):
    close(ours.layers[0].mlp(reference.inputs["layers.0.mlp"]), reference.outputs["layers.0.mlp"])


@pytest.mark.parametrize("start", [0, 500])
def test_3_rope(reference, start):
    from transformers.models.qwen3.modeling_qwen3 import apply_rotary_pos_emb

    x = torch.randn(2, 6, 9, TINY.head_dim)
    positions = torch.arange(start, start + 9)
    cos, sin = reference.model.model.rotary_emb(x, positions[None])
    expected, _ = apply_rotary_pos_emb(x, x, cos, sin)
    close(apply_rope(x, *rope(TINY, positions)), expected)


@pytest.mark.parametrize("layer", range(TINY.num_hidden_layers))
def test_4_attention(ours, reference, layer):
    name = f"layers.{layer}.self_attn"
    x = reference.inputs[name]
    where = placement(x.shape[1])
    close(ours.layers[layer].self_attn(x, *where), reference.outputs[name])


def test_4_attention_cannot_see_later_tokens(ours, reference):
    x = reference.inputs["layers.0.self_attn"]
    where = placement(x.shape[1])
    changed = x.clone()
    changed[:, 10:] += 1
    attention = ours.layers[0].self_attn
    close(attention(changed, *where)[:, :10], attention(x, *where)[:, :10])


def test_5_block(ours, reference):
    x = reference.inputs["layers.0"]
    where = placement(x.shape[1])
    close(ours.layers[0](x, *where), reference.outputs["layers.0"], 1e-3)


def test_6_logits(ours, reference):
    close(ours(reference.token_ids), reference.logits, 1e-2)


def test_6_half_precision_stays_half(reference):
    """bfloat16 is what the GPU runs. One stray float32 would double the cache's memory."""
    model = Qwen3(TINY).to(torch.bfloat16)
    seen = set()
    for module in model.modules():
        module.register_forward_hook(lambda m, i, o: seen.add(o.dtype))
    model(reference.token_ids)
    assert seen == {torch.bfloat16}
