"""Ch. 23: a checksum manifest for a reproducibility package. Build it once, verify it
on the reader's machine; any silently edited, missing or extra file is reported."""
import hashlib
import pathlib
import tempfile


def sha256(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def build(root):
    return {str(p.relative_to(root)): sha256(p)
            for p in sorted(root.rglob("*")) if p.is_file() and p.name != "MANIFEST"}


def verify(root, manifest):
    now = build(root)
    changed = [f for f in manifest if f in now and now[f] != manifest[f]]
    missing = [f for f in manifest if f not in now]
    extra = [f for f in now if f not in manifest]
    return changed, missing, extra


with tempfile.TemporaryDirectory() as d:
    root = pathlib.Path(d)
    (root / "results").mkdir()
    (root / "code").mkdir()
    (root / "results/exp_main.csv").write_text("detector,auc\nvolumetric,0.49\ncontext,0.61\n")
    (root / "code/gen_tables.py").write_text("print('tables')\n")
    (root / "README.md").write_text("How to reproduce\n")
    m = build(root)
    print(f"manifest: {len(m)} files, e.g. results/exp_main.csv {m['results/exp_main.csv'][:12]}...")
    print("fresh copy        ->", verify(root, m))
    (root / "results/exp_main.csv").write_text("detector,auc\nvolumetric,0.49\ncontext,0.62\n")
    (root / "README.md").unlink()
    (root / "results/exp_extra.csv").write_text("x\n")
    print("after edits       ->", verify(root, m))
