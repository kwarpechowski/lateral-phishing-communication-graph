"""Endpoint settings of the live layer. The harness reads them from the environment:

    LLM_BASE_URL   OpenAI-compatible endpoint, with or without a trailing /v1
    LLM_API_KEY    key for that endpoint
    LLM_MODEL      model name (default here: glm-5-2, the endpoint alias of all live runs; it routed to GLM-5.3)

Set them before a live run; never write a key into the repository. Until 2026-12-26 this file read them from
the author's local configuration; only that lookup was removed, the harness is unchanged.
"""

import os


def load_env(model_key="glm-5-2"):
    os.environ.setdefault("LLM_MODEL", model_key)
    missing = [v for v in ("LLM_BASE_URL", "LLM_API_KEY") if not os.environ.get(v)]
    if missing:
        raise RuntimeError("Set " + " and ".join(missing) + " in the environment (see load_env.py), or use --mock.")
    return os.environ["LLM_BASE_URL"], os.environ["LLM_MODEL"], "key set"


if __name__ == "__main__":
    print(load_env()[1:])
