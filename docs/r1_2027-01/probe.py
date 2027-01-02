# Run from code/: python ../docs/r1_2027-01/probe.py
import email.utils, datetime as dt
from multiprocessing import Pool
from pathlib import Path
import numpy as np
from scipy.stats import rankdata

CODE = Path(__file__).resolve().parents[2] / "code"

def enron_event(p):
    d, msg = None, None
    with open(p, "rb") as f:
        head = f.read(4000).decode("latin-1")
    h = {}
    for line in head.split("\n\n")[0].split("\r\n\r\n")[0].splitlines():
        k, _, v = line.partition(":")
        if k in ("Date", "From", "To", "Subject"):
            h.setdefault(k, v.strip())
    try:
        t = int(email.utils.parsedate_to_datetime(h["Date"]).timestamp())
        return (h["From"], t, h.get("Subject", ""), h["To"].split(",")[0].strip())
    except Exception:
        return None

def load_enron():
    files = [str(p) for p in (CODE / "data/enron/maildir").rglob("*") if p.is_file()]
    with Pool(6) as pool:
        ev = {e for e in pool.map(enron_event, files, chunksize=256) if e}
    lo, hi = (dt.datetime(y, 1, 1, tzinfo=dt.timezone.utc).timestamp() for y in (1999, 2003))
    ids = {}
    return np.array([[ids.setdefault(f, len(ids)), ids.setdefault(to, len(ids)), t] for f, t, _, to in ev if lo <= t < hi], dtype=np.int64)

def auroc(y, s):
    r = rankdata(s)
    return (r[y].sum() - y.sum() * (y.sum() + 1) / 2) / (y.sum() * (~y).sum())

def run(ev, seed, real_times):
    rng = np.random.default_rng(seed)
    ev = ev[np.argsort(ev[:, 2], kind="stable")]
    test = ev[len(ev) // 2:]
    n = int(0.05 * len(test))
    seen = set(map(tuple, ev[:, :2]))
    nodes = np.unique(ev[:, :2])
    pairs = []
    while len(pairs) < n:
        a, b = rng.choice(nodes, 2, replace=False)
        if (a, b) not in seen and (b, a) not in seen:
            pairs.append((a, b))
    t0, t1 = test[0, 2], test[-1, 2]
    ta = rng.choice(test[:, 2], n) if real_times else rng.integers(t0, t1 + 1, n)
    t = np.concatenate([test[:, 2], ta])
    y = np.concatenate([np.zeros(len(test), bool), np.ones(n, bool)])
    order = np.lexsort((rng.random(len(t)), t))  # ties in random order
    gap = np.diff(t[order], prepend=ev[len(ev) // 2 - 1, 2])
    return auroc(y[order], gap)

if __name__ == "__main__":
    sets = {"college": np.loadtxt(CODE / "data/realgraphs/college.txt", dtype=np.int64),
            "email-eu": np.loadtxt(CODE / "data/realgraphs/eu_temporal.txt", dtype=np.int64),
            "enron": load_enron()}
    for name, ev in sets.items():
        for real in (False, True):
            a = [run(ev, s, real) for s in range(10)]
            print(f"{name:9s} events {len(ev):7d} {'control' if real else 'uniform'}  AUROC {np.mean(a):.3f} [{min(a):.3f}, {max(a):.3f}]", flush=True)
