"""Downloads Qwen3 and loads its weights into our model."""
import glob
import os

import torch
import truststore
from huggingface_hub import snapshot_download
from safetensors.torch import load_file

from engine.config import ModelConfig
from engine.model import Qwen3

truststore.inject_into_ssl()

DEV_MODEL = "Qwen/Qwen3-0.6B"
# Pinned so that test results and benchmarks can't change underneath us.
REVISIONS = {
    DEV_MODEL: "c1899de289a04d12100db370d81485cdf75e47ca",
    "Qwen/Qwen3-4B": "1cfa9a7208912126459214e8b04321603b3df60c",
}


def download(name=DEV_MODEL):
    """Local folder with the model's files. Only downloads the first time."""
    return snapshot_download(
        name, revision=REVISIONS.get(name),
        allow_patterns=["*.safetensors", "config.json", "tokenizer.json", "tokenizer_config.json"],
    )


def load_model(folder, dtype=torch.float32, device="cpu"):
    config = ModelConfig.from_file(os.path.join(folder, "config.json"))
    state = {}
    for path in sorted(glob.glob(os.path.join(folder, "*.safetensors"))):
        for name, tensor in load_file(path).items():
            state[name.removeprefix("model.")] = tensor.to(device, dtype)
    if config.tie_word_embeddings:
        state.pop("lm_head.weight", None)
    # Built without memory, then handed the real tensors, so weights are never held twice.
    with torch.device("meta"):
        model = Qwen3(config)
    model.load_state_dict(state, strict=True, assign=True)
    return model.eval()
