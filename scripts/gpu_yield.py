"""GPU sizing for the measuring scripts.

The original run shared its GPU with another job and stepped aside for it; this public copy assumes a
dedicated GPU, so yielding and waiting do nothing. The constants are what babel_strip.py and enrich.py
batch and plan by.
"""

BATCH = 25  # windows per GPU batch (about 40 s of Qwen on an RTX A4000)
# Peak GPU memory per model, measured on an RTX A4000 (MiB, including the CUDA context).
QWEN_INT8_MIB = 10743
WHISPER_MIB = 3500


def yield_gpu(free_models=None):
    """Step aside for another job on the GPU. A dedicated GPU never has one: returns False."""
    return False


def wait_for_memory(model_mib):
    """Wait until model_mib fits in free GPU memory. A dedicated GPU always has room."""
    return None
