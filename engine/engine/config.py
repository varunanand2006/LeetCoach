import json
from dataclasses import dataclass, fields


@dataclass(frozen=True)
class ModelConfig:
    """The parts of a Qwen3 config.json that change the math."""

    vocab_size: int
    hidden_size: int
    intermediate_size: int
    num_hidden_layers: int
    num_attention_heads: int
    num_key_value_heads: int
    # Not always hidden_size / num_attention_heads: Qwen3-0.6B has 128, not 64.
    head_dim: int
    rms_norm_eps: float
    rope_theta: float
    tie_word_embeddings: bool

    @classmethod
    def from_file(cls, path):
        with open(path, encoding="utf-8") as f:
            raw = json.load(f)
        if raw.get("model_type") != "qwen3":
            raise ValueError(f"only Qwen3 is supported, not {raw.get('model_type')}")
        return cls(**{field.name: raw[field.name] for field in fields(cls)})
