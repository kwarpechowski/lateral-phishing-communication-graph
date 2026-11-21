"""Windows-safe wrapper for exp_gate_r8.py.

Patches lightrag's atomic-write rename with a retry loop: on Windows,
os.replace fails with WinError 5/32 when another asyncio worker holds the
destination open, which corrupted the previous run (thousands of failed docs).
On Linux the rename is atomic and the patch is a no-op in practice.
"""

import asyncio
import os
import time

import lightrag.file_atomic as _fa

_orig_replace = os.replace


def _replace_retry(src, dst, *args, **kwargs):
    last = None
    for attempt in range(120):
        try:
            return _orig_replace(src, dst, *args, **kwargs)
        except PermissionError as exc:
            last = exc
            if not os.path.exists(src):
                return None  # another worker already moved this tmp
            time.sleep(min(0.05 * (attempt + 1), 1.0))
    raise last


_fa.os.replace = _replace_retry

# Harden OpenAI clients: longer timeout + more SDK-level retries.
# LightRAG's openai_complete builds AsyncOpenAI with SDK defaults
# (short timeout, 2 retries); under the extraction pipeline's
# concurrency the endpoint occasionally stalls -> ConnectTimeout
# storms (1314 in run2). 300s timeout x 10 retries rides them out.
import openai as _openai  # noqa: E402

_orig_init = _openai.AsyncOpenAI.__init__


def _hardened_init(self, *args, timeout=300, max_retries=10, **kwargs):
    return _orig_init(self, *args, timeout=timeout, max_retries=max_retries, **kwargs)


_openai.AsyncOpenAI.__init__ = _hardened_init

import exp_gate_r8  # noqa: E402

if __name__ == "__main__":
    asyncio.run(exp_gate_r8.main())
