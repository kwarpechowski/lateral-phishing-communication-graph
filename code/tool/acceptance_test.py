"""Three-gate acceptance test for header-only lateral-phishing detectors, run on your own header log.

Input: a text/CSV file, one delivery per line: sender, recipient, unix time (spaces or commas). Identifiers may be
pseudonyms. Nothing is sent anywhere; the report contains only aggregate figures.

    python acceptance_test.py LOG [--weeks 6] [--seeds 5] [--candidate context] [--tolerance 2]

Attacks are injected, so the figures describe how detectors behave on your traffic under this attack model, not
how they detect real intrusions. This tool runs tabular detectors only (no graph network) and is separate from the
code that produced the paper's numbers.
"""

from __future__ import annotations

import argparse
import json
import sys
from collections import defaultdict, deque

import numpy as np
from lightgbm import LGBMClassifier
from sklearn.metrics import roc_auc_score

BUCKET = 6 * 3600
WEEK = 28  # buckets
DETECTORS = ("volume", "local", "context")
SCENARIOS = {"fanout": None, "stealthy_k3": 3, "stealthy_k1": 1}
VERDICT = {True: "PASS", False: "FAIL", None: "NOT EVALUABLE"}


def read_log(path):
    out, skipped = [], 0
    with open(path, encoding="utf-8") as f:
        for line in f:
            p = line.replace(",", " ").split()
            try:
                t = float(p[2])
            except (ValueError, IndexError):
                skipped += bool(p)  # header or malformed line
                continue
            if not np.isfinite(t):
                skipped += 1
                continue
            if p[0] != p[1]:
                out.append((p[0], p[1], t))
    if not out:
        sys.exit("no usable lines (need: sender recipient unix_time)")
    if skipped:
        print(f"note: {skipped} lines skipped (header or malformed)", file=sys.stderr)
    return sorted(set(out), key=lambda e: (e[2], e[0], e[1]))  # exact duplicates removed; order fixed


def window(log, weeks):
    """The busiest run of `weeks` consecutive weeks; events as (sender, recipient, bucket)."""
    t0 = log[0][2]
    b = np.array([int((e[2] - t0) // BUCKET) for e in log])
    per_week = np.bincount(b // WEEK)
    if len(per_week) < weeks:
        sys.exit(f"the log covers {len(per_week)} weeks, {weeks} are needed")
    start = int(np.argmax(np.convolve(per_week, np.ones(weeks), "valid"))) * WEEK
    return [(log[i][0], log[i][1], int(b[i] - start)) for i in range(len(log)) if start <= b[i] < start + weeks * WEEK]


def inject(events, week, scenario, seed, campaigns, p_inf=0.6, depth=4):
    """Campaigns in week `week`, over contacts seen before it. A carrier sends only after it has received."""
    rng = np.random.default_rng(seed)
    start, end = week * WEEK, (week + 1) * WEEK
    contacts, senders = defaultdict(set), set()
    for s, r, b in events:
        if b < start:
            contacts[s].add(r)
            contacts[r].add(s)
            senders.add(s)
    accounts = sorted(a for a in senders if contacts[a])
    times = [b for _s, _r, b in events if start <= b < end]
    k = SCENARIOS[scenario]
    attack = []
    origins = rng.permutation(len(accounts))[: min(campaigns, len(accounts))]
    for c, i in enumerate(origins):
        origin = accounts[i]
        infected = {origin}
        frontier = [(origin, int(times[rng.integers(len(times))]))]  # in proportion to background volume
        for _ in range(depth):
            nxt = []
            for u, got in frontier:
                targets = sorted(contacts[u] - infected)
                rng.shuffle(targets)
                if k is None:
                    sends = [(v, got + (0 if u == origin else 1)) for v in targets]
                else:
                    sends = [(v, got + 1 + j) for j, v in enumerate(targets[:k])]
                for v, b in sends:
                    if b >= end or v in infected:
                        continue
                    attack.append((u, v, b, c))
                    if rng.random() < p_inf:
                        infected.add(v)
                        nxt.append((v, b))
            frontier = nxt
    stream = [(s, r, b, -1) for s, r, b in events] + attack
    order = np.lexsort((rng.random(len(stream)), [e[2] for e in stream]))
    return [stream[i] for i in order]


def features(stream):
    """One pass in time order; every feature uses earlier events only."""
    n = len(stream)
    X = {"volume": np.zeros((n, 3), np.float32), "local": np.zeros((n, 4), np.float32),
         "context": np.zeros((n, 7), np.float32), "time": np.zeros((n, 1), np.float32)}
    contacts = defaultdict(set)
    slots, current = defaultdict(set), defaultdict(set)  # weekly slots of earlier weeks / of the current week
    week_of = {}
    pair, total = defaultdict(deque), defaultdict(deque)
    same = defaultdict(int)
    recv, sent = defaultdict(set), defaultdict(set)
    for i, (s, r, b, _c) in enumerate(stream):
        week = b // WEEK
        if week_of.get(s, -1) < week:
            slots[s] |= current[s]
            current[s] = set()
            week_of[s] = week
        for q in (pair[(s, r)], total[s]):
            while q and q[0] <= b - WEEK:
                q.popleft()
        X["volume"][i] = (1 / (1 + len(pair[(s, r)])), 1 / (1 + same[(s, b)]), len(total[s]))
        cr = contacts.get(r, set())
        rhythm = np.nan if not slots[s] else float(b % WEEK in slots[s])
        local = (float(s in cr), rhythm, len(cr), len(contacts.get(s, ())))
        got = set().union(*(recv.get(x, set()) for x in (b - 2, b - 1, b)))
        out = set().union(*(sent.get(x, set()) for x in (b - 2, b - 1, b)))
        others = cr - {s}
        deg = max(1, len(cr))
        X["local"][i] = local
        X["context"][i] = (*local, len(others & got) / deg, float(s in got), len(others & out) / deg)
        X["time"][i] = b
        pair[(s, r)].append(b)
        total[s].append(b)
        same[(s, b)] += 1
        current[s].add(b % WEEK)
        recv[b].add(r)
        sent[b].add(s)
        contacts[s].add(r)
        contacts[r].add(s)
    return X


def fit(X, y, mask):
    return LGBMClassifier(n_estimators=200, random_state=42, n_jobs=1, verbose=-1).fit(X[mask], y[mask])


def score(model, X):
    return model.predict_proba(X)[:, 1]


def splits(stream, idx, seed):
    """Recipient-only split and split disjoint in recipients and campaigns, over the events `idx`."""
    rng = np.random.default_rng(seed)
    recipients = sorted({stream[i][1] for i in idx})
    test_r = set(np.array(recipients)[rng.permutation(len(recipients))[: len(recipients) // 3]])
    camps = sorted({stream[i][3] for i in idx if stream[i][3] >= 0})
    test_c = set(np.array(camps)[rng.permutation(len(camps))[: max(1, len(camps) // 3)]])
    vic = np.array([stream[i][1] in test_r for i in idx])
    att = np.array([stream[i][3] >= 0 for i in idx])
    held = np.array([stream[i][3] in test_c for i in idx])
    return (~vic, vic), (~vic & (~att | ~held), vic & (~att | held))


def campaigns_and_rate(scores, stream, idx_eval, idx_cal_pool, buckets, budget, rolling, week_start, seed):
    """Threshold without labels from the preceding week (fixed: once; rolling: every day)."""
    rng = np.random.default_rng(seed)
    alarm = np.zeros(len(stream), bool)
    steps = range(week_start, week_start + WEEK, 4) if rolling else [week_start]
    for lo in steps:
        hi = lo + 4 if rolling else week_start + WEEK
        cal = scores[idx_cal_pool[(buckets[idx_cal_pool] >= lo - WEEK) & (buckets[idx_cal_pool] < lo)]]
        if len(cal) == 0:
            return float("nan"), float("nan")  # nothing to calibrate on
        srt = np.sort(cal)[::-1]
        kk = budget * len(srt)
        thr = srt[min(int(kk), len(srt) - 1)]
        p = float(np.clip((kk - (cal > thr).sum()) / max(1, (cal == thr).sum()), 0, 1))
        ev = idx_eval[(buckets[idx_eval] >= lo) & (buckets[idx_eval] < hi)]
        alarm[ev] = (scores[ev] > thr) | ((scores[ev] == thr) & (rng.random(len(ev)) < p))
    legit = [i for i in idx_eval if stream[i][3] < 0]
    by_c = defaultdict(bool)
    for i in idx_eval:
        if stream[i][3] >= 0:
            by_c[stream[i][3]] |= bool(alarm[i])
    return float(np.mean(list(by_c.values()))) if by_c else float("nan"), float(alarm[legit].mean())


def mean_ci(x):
    x = np.asarray([v for v in x if np.isfinite(v)])
    if len(x) == 0:
        return (float("nan"),) * 3
    boot = np.random.default_rng(0).choice(x, (5000, len(x))).mean(1)
    return float(x.mean()), float(np.quantile(boot, 0.025)), float(np.quantile(boot, 0.975))


def run(a):
    events = window(read_log(a.log), a.weeks)
    # earlier weeks: history; then training, calibration (unseen by the model) and operation
    train_week, test_week = a.weeks - 3, a.weeks - 1
    per_week = np.bincount([e[2] // WEEK for e in events], minlength=a.weeks)
    if per_week.min() == 0:
        sys.exit("a week in the analysed window is empty (is time in seconds?)")
    enough = min(per_week[-2], per_week[-1]) * a.budget >= 1
    auc = defaultdict(list)
    gate3 = defaultdict(list)
    for scenario in a.scenarios:
        for seed in range(a.seeds):
            # gates 1 and 2: the training week with injected campaigns, split two ways
            st = inject(events, train_week, scenario, seed, a.campaigns)
            X = features(st)
            y = np.array([e[3] >= 0 for e in st], int)
            idx = np.array([i for i, e in enumerate(st) if e[2] // WEEK == train_week])
            victim, joint = splits(st, idx, seed)
            for name, (tr, te) in (("recipient", victim), ("joint", joint)):
                tr_i, te_i = idx[tr], idx[te]
                if y[tr_i].sum() == 0 or y[te_i].sum() == 0:
                    continue
                for d in (*DETECTORS, "time"):
                    auc[(scenario, name, d)].append(roc_auc_score(y[te_i], score(fit(X[d], y, tr_i), X[d][te_i])))
            # gate 3: train on the training week, operate on the following week
            test = inject(events, test_week, scenario, seed + 1000, a.campaigns)
            Xt = features(test)
            buckets = np.array([e[2] for e in test])
            ev = np.flatnonzero(buckets // WEEK == test_week)
            pool = np.arange(len(test))
            for d in DETECTORS:
                scores = score(fit(X[d], y, idx), Xt[d])
                for rule, rolling in (("fixed", False), ("rolling", True)):
                    gate3[(scenario, d, rule)].append(campaigns_and_rate(
                        scores, test, ev, pool, buckets, a.budget, rolling, test_week * WEEK, seed))
        print(f"... {scenario} done", file=sys.stderr, flush=True)

    out = {"events_used": len(events), "weeks": a.weeks, "seeds": a.seeds, "candidate": a.candidate,
           "budget_per_1000": 1000 * a.budget, "tolerance": a.tolerance, "gate1": {}, "gate2": {}, "gate3": {}}
    print(f"\nEvents in the {a.weeks}-week window: {len(events)}; seeds: {a.seeds}; candidate: {a.candidate}")
    print("\nGate 1 (leakage): AUC of a control that sees only the time, recipient split -> joint split")
    for sc in a.scenarios:
        r, j = mean_ci(auc[(sc, "recipient", "time")]), mean_ci(auc[(sc, "joint", "time")])
        # the whole interval must lie near chance, so that few or noisy seeds cannot pass the gate
        ok = (bool(0.5 - a.control_margin <= j[1] and j[2] <= 0.5 + a.control_margin)
              if np.isfinite(j[1]) else None)
        out["gate1"][sc] = dict(recipient=r, joint=j, passed=ok)
        print(f"  {sc:12s} {r[0]:.2f} -> {j[0]:.2f} [{j[1]:.2f}, {j[2]:.2f}]  "
              + {True: "ok", False: "WARNING: control not shown to be near chance; distrust the AUC figures",
                 None: "NOT EVALUABLE"}[ok])
    print("\nGate 2 (cheap baselines): AUC, joint split")
    others = [d for d in ("volume", "local") if d != a.candidate]  # the cheap baselines
    for sc in a.scenarios:
        m = {d: mean_ci(auc[(sc, "joint", d)]) for d in DETECTORS}
        best = max(others, key=lambda d: m[d][0])
        diff = mean_ci(np.subtract(auc[(sc, "joint", a.candidate)], auc[(sc, "joint", best)]))
        ok = bool(diff[1] > a.margin) if np.isfinite(diff[1]) else None
        out["gate2"][sc] = dict(auc=m, best_baseline=best, difference=diff, passed=ok)
        print(f"  {sc:12s} " + "  ".join(f"{d} {m[d][0]:.2f}" for d in DETECTORS)
              + f"  | {a.candidate} - {best} {diff[0]:+.2f} [{diff[1]:+.2f}, {diff[2]:+.2f}]  {VERDICT[ok]}")
    print(f"\nGate 3 (alert rate): budget {1000 * a.budget:g} false alarms per 1000, tolerance x{a.tolerance:g} either way")
    if not enough:
        print("  NOT EVALUABLE: a calibration or test week holds too few messages for this budget")
    for d in DETECTORS:
        for rule in ("fixed", "rolling"):
            rates = [np.mean([f for _s, f in gate3[(sc, d, rule)]]) for sc in a.scenarios]
            shares = {sc: float(np.nanmean([s for s, _f in gate3[(sc, d, rule)]])) for sc in a.scenarios}
            ok = (bool(a.budget / a.tolerance <= min(rates) and max(rates) <= a.tolerance * a.budget)
                  if enough and np.all(np.isfinite(rates)) else None)
            out["gate3"][f"{d}/{rule}"] = dict(rate_per_1000=[1000 * min(rates), 1000 * max(rates)],
                                               campaigns_noticed=shares, passed=ok)
            print(f"  {d:8s} {rule:8s} rate {1000 * min(rates):.1f}-{1000 * max(rates):.1f}  noticed "
                  + "  ".join(f"{sc} {v:.0%}" for sc, v in shares.items()) + f"  {VERDICT[ok]}")
    if a.json:
        with open(a.json, "w", encoding="utf-8") as f:
            json.dump(out, f, indent=1)


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("log")
    ap.add_argument("--weeks", type=int, default=6, help="length of the analysed window (at least 4)")
    ap.add_argument("--seeds", type=int, default=5)
    ap.add_argument("--campaigns", type=int, default=20)
    ap.add_argument("--candidate", choices=DETECTORS, default="context")
    ap.add_argument("--scenarios", nargs="+", choices=list(SCENARIOS), default=list(SCENARIOS))
    ap.add_argument("--budget", type=float, default=0.001, help="false alarms per legitimate message")
    ap.add_argument("--tolerance", type=float, default=2.0, help="gate 3: allowed multiple of the budget")
    ap.add_argument("--margin", type=float, default=0.0, help="gate 2: AUC the candidate must gain (lower CI)")
    ap.add_argument("--control-margin", type=float, default=0.1, help="gate 1: allowed distance of the control AUC from 0.5 (whole interval)")
    ap.add_argument("--json", help="write the aggregate report to this file")
    a = ap.parse_args()
    if a.weeks < 4:
        ap.error("--weeks must be at least 4")
    run(a)


if __name__ == "__main__":
    main()
