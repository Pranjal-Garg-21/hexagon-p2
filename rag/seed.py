"""One place that fixes every source of randomness (the submission requires fixed seeds).

Seed 7 (override with RAG_SEED). Where randomness actually exists in this project:
  * audit-sample selection in scripts/eval_generation.py  -> random.seed
  * embedding / numpy / torch ops                          -> deterministic on CPU, seeded anyway
  * LLM sampling                                           -> temperature 0 for generation and judging;
    the injection test samples at temperature 0.7 on purpose (independent repeats). Set LLM_SEED to ask the
    API for seeded sampling (best effort: hosted APIs do not guarantee bit-identical replies).
"""
import os
import random

SEED = int(os.environ.get("RAG_SEED", "7"))


def set_seed(seed=SEED):
    os.environ.setdefault("PYTHONHASHSEED", str(seed))
    random.seed(seed)
    try:
        import numpy as np
        np.random.seed(seed)
    except ImportError:
        pass
    try:
        import torch
        torch.manual_seed(seed)
    except ImportError:
        pass
    return seed
