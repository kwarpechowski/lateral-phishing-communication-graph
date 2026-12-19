"""Load the NASK GLM-5.2 endpoint credentials from the local opencode
config (~/.config/opencode/opencode.jsonc, provider nask-glm) into the
environment variables used by the layer-2 harness (LLM_BASE_URL,
LLM_API_KEY, LLM_MODEL). Credentials stay in env -- never in the repo.
"""

import json
import os
import re


def load_env(model_key="glm-5-2"):
    path = os.path.expanduser("~/.config/opencode/opencode.jsonc")
    raw = open(path, encoding="utf-8").read()
    # tolerant parse: strip // and /* */ comments, then find the nask-glm block
    block = re.search(r'"nask-glm"\s*:\s*\{', raw)
    if not block:
        raise RuntimeError("nask-glm provider not found in opencode.jsonc")
    seg = raw[block.end() :]
    # cut at the matching closing brace (next provider at depth 0)
    depth, end = 1, 0
    for i, ch in enumerate(seg):
        if ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth == 0:
                end = i
                break
    seg = seg[:end]
    # strip line comments only when not part of a URL (://) or a string
    seg = re.sub(r"(?<![:\w])//[^\n]*", "", seg)
    cfg = json.loads("{" + seg + "}")
    opts = cfg["options"]
    base = opts["baseURL"].rstrip("/")
    auth = opts["headers"]["Authorization"]
    # opencode supports {file:path} references — resolve them
    m = re.search(r"\{file:([^}]+)\}", auth)
    if m:
        path = os.path.expanduser(m.group(1))
        auth = "Bearer " + open(path, encoding="utf-8").read().strip()
    token = auth.replace("Bearer ", "").strip()
    # the literal token in opencode.jsonc can be stale; prefer the
    # rotated key file if present
    keyfile = os.path.expanduser("~/.secrets/nask-api-key")
    if os.path.exists(keyfile):
        token = open(keyfile, encoding="utf-8").read().strip()
    os.environ["LLM_BASE_URL"] = base
    os.environ["LLM_API_KEY"] = token
    os.environ["LLM_MODEL"] = model_key
    return base, model_key, ("***" + token[-6:] if token else "EMPTY")


if __name__ == "__main__":
    print(load_env())
