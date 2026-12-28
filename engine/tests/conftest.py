"""Runs Hugging Face's Qwen3 and records what goes in and out of every layer, so each
piece of our model can be checked alone."""
import pytest
import torch

from engine.config import ModelConfig
from engine.model import Qwen3

# Every size is different, and head_dim isn't hidden_size / heads, so that mixing up two
# dimensions fails loudly instead of happening to work.
TINY = ModelConfig(
    vocab_size=211, hidden_size=48, intermediate_size=112, num_hidden_layers=3,
    num_attention_heads=6, num_key_value_heads=2, head_dim=20,
    rms_norm_eps=1e-6, rope_theta=1_000_000, tie_word_embeddings=True,
)


def pytest_addoption(parser):
    parser.addoption("--real", action="store_true", help="also test the real Qwen3-0.6B (1.5 GB download)")


def pytest_collection_modifyitems(config, items):
    if not config.getoption("--real"):
        for item in items:
            if "real" in item.keywords:
                item.add_marker(pytest.mark.skip(reason="needs --real"))


def close(ours, theirs, tolerance=1e-4):
    assert ours.shape == theirs.shape, f"shape {tuple(ours.shape)}, expected {tuple(theirs.shape)}"
    worst = (ours - theirs).abs().max().item()
    assert worst <= tolerance, f"largest difference {worst:.2e}, allowed {tolerance:.0e}"


class Reference:
    def __init__(self):
        from transformers import Qwen3Config, Qwen3ForCausalLM

        torch.manual_seed(0)
        self.model = Qwen3ForCausalLM(Qwen3Config(
            vocab_size=TINY.vocab_size, hidden_size=TINY.hidden_size,
            intermediate_size=TINY.intermediate_size, num_hidden_layers=TINY.num_hidden_layers,
            num_attention_heads=TINY.num_attention_heads, num_key_value_heads=TINY.num_key_value_heads,
            head_dim=TINY.head_dim, rms_norm_eps=TINY.rms_norm_eps,
            rope_parameters={"rope_type": "default", "rope_theta": TINY.rope_theta},
            tie_word_embeddings=TINY.tie_word_embeddings,
            bos_token_id=None, eos_token_id=None, pad_token_id=None,
        )).eval()
        with torch.no_grad():
            for p in self.model.parameters():
                # Default weights are tiny, which would hide mistakes below the tolerance.
                p.copy_(torch.randn_like(p) * 0.3 + (1.0 if p.dim() == 1 else 0.0))
        self.token_ids = torch.randint(0, TINY.vocab_size, (2, 17))
        self.inputs, self.outputs = {}, {}
        hooks = [m.register_forward_hook(self._record(n), with_kwargs=True)
                 for n, m in self.model.model.named_modules() if n]
        with torch.inference_mode():
            self.logits = self.model(self.token_ids, use_cache=False).logits
        for hook in hooks:
            hook.remove()

    def _record(self, name):
        def hook(module, args, kwargs, output):
            self.inputs[name] = args[0] if args else kwargs.get("hidden_states")
            self.outputs[name] = output[0] if isinstance(output, tuple) else output
        return hook


@pytest.fixture(scope="session")
def reference():
    return Reference()


@pytest.fixture(scope="session")
def ours(reference):
    """Our model, holding exactly the reference's weights."""
    model = Qwen3(TINY)
    state = {k.removeprefix("model."): v for k, v in reference.model.state_dict().items()}
    state.pop("lm_head.weight", None)
    model.load_state_dict(state, strict=True)
    return model.eval()
