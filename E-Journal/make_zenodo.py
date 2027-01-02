#!/usr/bin/env python3
"""Builds the Zenodo package of paper E from a whitelist of committed files. Upload is done by the authors.
Usage: python E-Journal/make_zenodo.py  ->  E-Journal/E_data_and_code_v1.zip"""
import hashlib
import pathlib
import re
import subprocess
import zipfile

HERE = pathlib.Path(__file__).resolve().parent
ROOTS = ("code", "results", "scripts", "tables", "figures", "make_tables.py", "PLAN.md", "PLAN_EN.md", "requirements.txt", "README-ZENODO.md")
EXCLUDE = re.compile(r"__pycache__|stageD_resume\.sh")
PRIVATE = re.compile(rb"/Users/|kamilwarpechowski/|ezd-spinacz|[a-z0-9.-]+\.nask\.pl|sk-[A-Za-z0-9]{20}")


def main():
    files = subprocess.run(["git", "ls-files", "-z", "--", *ROOTS], cwd=HERE, capture_output=True, check=True).stdout.decode().split("\0")
    files = sorted(f for f in files if f and not EXCLUDE.search(f))
    data = {f: (HERE / f).read_bytes() for f in files}
    data["LICENSE"] = (HERE.parent / "LICENSE").read_bytes()
    bad = [f for f, b in data.items() if PRIVATE.search(b)]
    if bad:
        raise SystemExit(f"private string in: {bad}")
    data["MANIFEST.sha256"] = "".join(f"{hashlib.sha256(b).hexdigest()}  {f}\n" for f, b in sorted(data.items())).encode()
    out = HERE / "E_data_and_code_v1.zip"
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        for f, b in sorted(data.items()):
            z.writestr(f, b)
    print(f"{out.name}: {len(data)} files, {out.stat().st_size / 1e6:.1f} MB")


if __name__ == "__main__":
    main()
