"""CPU query inference for the cached all-MiniLM-L6-v2 reference snapshot.

Only this revision is supported. Its pipeline is a six-layer BERT encoder,
mean pooling and L2 normalization. Use the original tokenizer and float32
weights. Each query is unpadded, so no attention mask is needed.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import numpy as np

MODEL = "sentence-transformers/all-MiniLM-L6-v2"
_REVISION = "1110a243fdf4706b3f48f1d95db1a4f5529b4d41"


def load_cached() -> MiniLM | None:
    """Follow the locally selected revision without downloading or repinning it."""
    from huggingface_hub import try_to_load_from_cache

    weights = try_to_load_from_cache(MODEL, "model.safetensors")
    if not isinstance(weights, str) or Path(weights).parent.name != _REVISION:
        return None
    return MiniLM(Path(weights))


def _gelu(x: np.ndarray) -> np.ndarray:
    # Abramowitz & Stegun 7.1.26 for erf(x / sqrt(2)), avoiding a SciPy
    # import on the first query. Maximum formula error in erf is 1.5e-7.
    z = np.abs(x) * (2 ** -0.5)
    t = 1 / (1 + 0.3275911 * z)
    poly = ((((1.061405429 * t - 1.453152027) * t + 1.421413741) * t
             - 0.284496736) * t + 0.254829592) * t
    return 0.5 * x * (1 + np.copysign(1 - poly * np.exp(-z * z), x))


class MiniLM:
    def __init__(self, weights: Path):
        from safetensors import safe_open
        from tokenizers import Tokenizer

        # The tokenizer API differs between 0.x and 1.x; support both.
        tokenizer: Any = Tokenizer.from_file(str(weights.with_name("tokenizer.json")))
        if hasattr(tokenizer, "compile"):  # tokenizers 1.x
            from tokenizers import Truncation

            tokenizer.truncation = Truncation(max_length=256)
            tokenizer.padding = None
            self.tokenizer = tokenizer.compile()
        else:
            tokenizer.enable_truncation(max_length=256)
            tokenizer.no_padding()
            self.tokenizer = tokenizer
        with safe_open(str(weights), framework="np") as tensors:
            names = tensors.keys()
            self.weights = {key: tensors.get_tensor(key) for key in names}
        # Detect incomplete weight sets before caching this backend.
        if not np.isfinite(self._encode("")).all():
            raise ValueError("non-finite MiniLM output")

    def _norm(self, x: np.ndarray, name: str) -> np.ndarray:
        centered = x - x.mean(axis=-1, keepdims=True)
        scale = np.sqrt((centered * centered).mean(axis=-1, keepdims=True) + 1e-12)
        return centered / scale * self.weights[name + ".weight"] + self.weights[name + ".bias"]

    def _dense(self, x: np.ndarray, name: str) -> np.ndarray:
        return x @ self.weights[name + ".weight"].T + self.weights[name + ".bias"]

    def _attention(self, x: np.ndarray, prefix: str) -> np.ndarray:
        # Each of 12 heads has 32 channels. Normalize each row independently.
        length = len(x)
        query, key, value = (
            self._dense(x, prefix + "self." + name).reshape(length, 12, 32).transpose(1, 0, 2)
            for name in ("query", "key", "value")
        )
        logits = (query @ key.transpose(0, 2, 1)) * (32 ** -0.5)
        weights = np.exp(logits - logits.max(axis=-1, keepdims=True))
        attended = (weights / weights.sum(axis=-1, keepdims=True)) @ value
        merged = attended.transpose(1, 0, 2).reshape(length, 384)
        return self._norm(x + self._dense(merged, prefix + "output.dense"), prefix + "output.LayerNorm")

    def _encode(self, text: str) -> np.ndarray:
        ids = self.tokenizer.encode(text.strip()).ids
        x = self._norm(
            self.weights["embeddings.word_embeddings.weight"][ids]
            + self.weights["embeddings.token_type_embeddings.weight"][0]
            + self.weights["embeddings.position_embeddings.weight"][:len(ids)],
            "embeddings.LayerNorm",
        )
        for layer in range(6):
            prefix = f"encoder.layer.{layer}."
            x = self._attention(x, prefix + "attention.")
            hidden = _gelu(self._dense(x, prefix + "intermediate.dense"))
            x = self._norm(x + self._dense(hidden, prefix + "output.dense"), prefix + "output.LayerNorm")
        return x.mean(axis=0)

    def encode(self, texts: list[str], *, normalize_embeddings: bool, show_progress_bar: bool) -> np.ndarray:
        if not texts:
            return np.empty((0, 384), dtype=np.float32)
        output = np.stack([self._encode(text) for text in texts])
        # The reference model includes its own Normalize module.
        return output / np.linalg.norm(output, axis=1, keepdims=True)
