"""Local embedding model. Loaded once, on first use; downloaded on the first run."""
import numpy as np

from . import config

_model = None


def _get():
    global _model
    if _model is None:
        from fastembed import TextEmbedding
        _model = TextEmbedding(config.EMBED_MODEL)
    return _model


def many(texts):
    """Unit-length vectors, one row per text."""
    if not texts:
        return np.zeros((0, 384), dtype=np.float32)
    vectors = np.array(list(_get().embed(list(texts))), dtype=np.float32)
    return vectors / np.linalg.norm(vectors, axis=1, keepdims=True)


def one(text):
    return many([text])[0]


def memory_text(text, hint):
    """A memory is embedded as its fact and its relevance hint together."""
    return f"{text}. Relevant when: {hint}" if hint else text
