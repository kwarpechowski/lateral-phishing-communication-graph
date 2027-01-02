#!/usr/bin/env python3
"""Sklada pakiet Zenodo pracy G z plikow zatwierdzonych w repozytorium. Publikuje autor.
python make_zenodo.py  ->  zenodo/G_data_and_code_v1.zip"""
import gzip
import hashlib
import re
import subprocess
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
SKIP = re.compile(r"^(INSTRUKCJA.*|UZYCIE_AI\.md|\.gitignore|.*\.sh|make_zenodo\.py|zenodo/.*|paper/(main\.tex|main\.pdf|supplement\.tex|supplement\.pdf|bibliography\.bib|SUBMISSION_TIFS\.md))$")
PRIVATE = re.compile(rb"/Users/|kamil@|sat\.poznan|\.nask\.pl|sk-or-v1-|sk-[A-Za-z0-9]{24}|Bearer [A-Za-z0-9]{12}")
FOREIGN = re.compile(r"datasets_local|_local_(train|test)_dataset|emb_.*\.npz|lektura_")


def main():
    files = subprocess.run(["git", "ls-files", "-z"], cwd=HERE, capture_output=True, check=True).stdout.decode().split("\0")
    data = {f: (HERE / f).read_bytes() for f in sorted(files) if f and not SKIP.match(f)}
    bad = [f for f, b in data.items() if FOREIGN.search(f) or PRIVATE.search(gzip.decompress(b) if f.endswith(".gz") else b)]
    if bad:
        raise SystemExit(f"tego nie wolno publikowac: {bad}")
    data["README.md"] = data.pop("README-ZENODO.md")
    data["LICENSE"] = b"Copyright (c) 2026-2027 Kamil Warpechowski, Pawel Kuras, Bogdan Ksiezopolski\n\nCreative Commons Attribution 4.0 International (CC BY 4.0)\nhttps://creativecommons.org/licenses/by/4.0/legalcode\n\nThird-party material listed in README.md is not covered and remains under its own terms.\n"
    data["MANIFEST.sha256"] = "".join(f"{hashlib.sha256(b).hexdigest()}  {f}\n" for f, b in sorted(data.items())).encode()
    out = HERE / "zenodo" / "G_data_and_code_v1.zip"
    out.parent.mkdir(exist_ok=True)
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        for f, b in sorted(data.items()):
            i = zipfile.ZipInfo(f, (2027, 1, 2, 0, 0, 0))
            i.compress_type = zipfile.ZIP_STORED if f.endswith(".gz") else zipfile.ZIP_DEFLATED
            i.external_attr = 0o644 << 16
            z.writestr(i, b)
    print(f"{out.name}: {len(data)} plikow, {out.stat().st_size / 1e6:.1f} MB")


if __name__ == "__main__":
    main()
