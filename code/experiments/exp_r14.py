# -*- coding: utf-8 -*-
"""R14 (branch r14-improvements): hybryda GNN+ctx (H1), stacking (H2), zapis
zdarzeniowy (B0) i strojenie (B4). Prerejestracja: R14_PREREG.md.

Mode:
  cascade  — kaskada domyślna (protokół Tab. 3), seeds (default 0-19) [B1/H1, B5]
  stealth  — sweep K=1,2,3,5,999, timing=emp (protokół Tab. 4), seeds 0-19
  legal    — 5 warunków uprzęży fal (protokół R13), seeds 0-19
  tune     — siatki GNN/LGBM na seedach walidacyjnych 100-104 (kaskada domyślna)

Detektory: compa, ctx (ręczny), gnn (TemporalGNN na X1), hybrid (TemporalGNN na
concat(X1,Xc)), stack (LR na [compa, ctx, gnn] — fit na tr&attack-week).
Dump zdarzeniowy: code/results/scores/<mode>_<regime>_seed<N>.parquet (tylko attack-week,
kolumny: event_id, seed, cascade_id, bucket, label, is_train, score_*).
Wyjścia: code/results/r14_perseed.csv (długi format) + r14_tuned.json (mode tune).

Agregaty istniejących eksperymentów na main NIETKNIĘTE.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import time
from pathlib import Path

ARGV_BACKUP = list(sys.argv)  # exp_legal_cascade czysci sys.argv przy imporcie

os.environ.setdefault("R9_WEEKS", "3")

import numpy as np
import torch
import torch.nn as nn
from lightgbm import LGBMClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score

CODE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(CODE))
sys.path.insert(0, str(CODE / "experiments"))
RESULTS = CODE / "results"
SCORES = RESULTS / "scores"
SCORES.mkdir(exist_ok=True)

from exp_cascade import (  # noqa: E402
    DIM,
    EPOCHS,
    T_BUCKETS,
    WEEKS,
    _contact_graph,
    _features,
    _index_traffic,
    _node_features,
    _recall_at_fpr,
    _torch_safe,
    TemporalGNN,
)
from exp_cascade_sweep import _compa_features, _event_batches  # noqa: E402
from eval_split import history_mask, split_events  # noqa: E402
import exp_cascade as EC  # noqa: E402
import exp_cascade_stealth as ST  # noqa: E402
import exp_legal_cascade as LG  # noqa: E402

torch.set_num_threads(int(os.environ.get("R14_TORCH_THREADS", "4")))

# R14-B4: siatki strojenia (prerejestracja)
GNN_GRID = [
    {"dim": d, "lr": l, "epochs": e}
    for d in (24, 48, 64)
    for l in (0.01, 0.003)
    for e in (100, 200)
]
LGBM_GRID = [
    {"num_leaves": nl, "n_estimators": ne} for nl in (31, 63) for ne in (100, 200)
]


def _lgbm_scores(X, tr, y, params=None):
    p = dict(n_jobs=1, random_state=42, n_estimators=200, verbose=-1)
    if params:
        p.update(params)
    Xa = np.asarray(X, dtype=np.float32)
    Xa = np.nan_to_num(Xa, nan=0.5) if not isinstance(X, np.ndarray) else Xa
    c = LGBMClassifier(**p).fit(Xa[tr], y[tr])
    return c.predict_proba(Xa)[:, 1]


def _gnn_scores(
    seed,
    X1,
    Xc_opt,
    events,
    nbr,
    idx,
    n,
    recv_b,
    sent_b,
    tr,
    hist,
    dim=None,
    lr=None,
    epochs=None,
):
    torch.manual_seed(seed)
    # R14: opcjonalnie CUDA (env R14_DEVICE=cuda); tiny model => przyrost
    # ograniczony pythonowa petla po kubełkach, ale zdejmuje GNN z CPU
    dev = os.environ.get("R14_DEVICE", "cpu")
    if dev == "cuda" and not torch.cuda.is_available():
        dev = "cpu"
    Xn = _node_features(events, nbr, idx, n, recv_b, sent_b, tr=tr | hist)
    Xn = torch.tensor(np.asarray(Xn, dtype=np.float32), device=dev)
    ef_np = np.array(X1, dtype=np.float32)
    if Xc_opt is not None:
        ef_np = np.hstack([ef_np, np.array(Xc_opt, dtype=np.float32)])
    ef_np = np.nan_to_num(ef_np, nan=0.5)  # jak _torch_safe dla rytmu est
    ef = torch.tensor(ef_np, dtype=torch.float32, device=dev)
    s_idx = torch.tensor([idx[e[0]] for e in events], device=dev)
    v_idx = torch.tensor([idx[e[1]] for e in events], device=dev)
    yt = torch.tensor(np.asarray([e[3] for e in events], dtype=np.float32), device=dev)
    tr_t = torch.tensor(tr, device=dev)
    m = TemporalGNN(Xn.shape[1], ef.shape[1], dim=dim or DIM).to(dev)
    opt = torch.optim.Adam(m.parameters(), lr=lr or 0.01, weight_decay=5e-4)
    lf = nn.BCEWithLogitsLoss()
    pb = _event_batches(events, idx)
    if dev != "cpu":
        pb = [(b, sb.to(dev), vb.to(dev), gi) for b, sb, vb, gi in pb]
    for _ in range(epochs or EPOCHS):
        m.train()
        opt.zero_grad()
        loss = lf(m(Xn, pb, n, ef, s_idx, v_idx)[tr_t], yt[tr_t])
        loss.backward()
        opt.step()
    m.eval()
    with torch.no_grad():
        out = torch.sigmoid(m(Xn, pb, n, ef, s_idx, v_idx))
        return out.cpu().numpy()


def _stack_scores(base_scores, tr, y):
    """LR na trzech wynikach; fit wylacznie na tr (attack-week, podzial po ofiarach)."""
    meta = np.column_stack([base_scores[d] for d in ("compa", "ctx", "gnn")])
    lr_m = LogisticRegression(C=1.0, max_iter=1000)
    lr_m.fit(meta[tr], y[tr])
    return lr_m.predict_proba(meta)[:, 1]


def core_eval(seed, mode, regime, cfg=None, dump=None, variant="default"):
    if dump is None:
        dump = os.environ.get("R14_DUMP", "1") == "1"
    """Wspolny rdzen: simulate -> cechy -> 5 detektorow -> metryki (+dump)."""
    cfg = cfg or {}
    if cfg.get("gnn_epochs") is None:
        # R14: epoki jak w eksperymentach bazowych danych uprzęży (cascade 200,
        # stealth/legal 100) — odnotowane w PREREG
        cfg = dict(cfg)
        cfg["gnn_epochs"] = 200 if mode == "cascade" else 100
    if mode == "cascade":
        twins, nbr, events, cids = EC._simulate(seed, return_cids=True)
    elif mode == "stealth":
        K = regime
        twins, nbr, events, cids = ST._simulate_stealth(
            seed, K=K, timing="emp", return_cids=True
        )
    elif mode == "legal":
        cond = regime
        kw = {
            "baseline": dict(with_legal=False),
            "legal-easy": dict(with_legal=True),
            "legal-hard": dict(with_legal=True, legal_hard=True),
            "stealth": dict(with_legal=False, stealth=True),
            "stealth+legal-hard": dict(with_legal=True, legal_hard=True, stealth=True),
        }[cond]
        twins, nbr, events, cids = LG._simulate(seed, return_cids=True, **kw)
    else:
        raise ValueError(mode)

    recv_b, sent_b = _index_traffic(events)
    X1, Xc, y = _features(events, nbr, recv_b, sent_b, seed, rhythm_mode="est")
    Xco = _compa_features(events)
    idx = {t: i for i, t in enumerate(twins)}
    n = len(twins)
    ya = np.asarray(y, dtype=np.float32)
    tr, te = split_events(events, seed, split="victim", weeks=WEEKS, t_week=T_BUCKETS)
    hist = history_mask(events, weeks=WEEKS, t_week=T_BUCKETS)

    only = cfg.get("only")
    want = lambda d: only is None or d in only  # noqa: E731
    scores = {}
    if want("compa"):
        scores["compa"] = _lgbm_scores(Xco, tr, ya, cfg.get("lgbm_compa"))
    if want("ctx"):
        scores["ctx"] = _lgbm_scores(Xc, tr, ya, cfg.get("lgbm_ctx"))
    if want("gnn") or want("stack"):
        scores["gnn"] = _gnn_scores(
            seed,
            X1,
            None,
            events,
            nbr,
            idx,
            n,
            recv_b,
            sent_b,
            tr,
            hist,
            dim=cfg.get("gnn_dim"),
            lr=cfg.get("gnn_lr"),
            epochs=cfg.get("gnn_epochs"),
        )
    if want("hybrid"):
        scores["hybrid"] = _gnn_scores(
            seed,
            X1,
            Xc,
            events,
            nbr,
            idx,
            n,
            recv_b,
            sent_b,
            tr,
            hist,
            dim=cfg.get("gnn_dim"),
            lr=cfg.get("gnn_lr"),
            epochs=cfg.get("gnn_epochs"),
        )
    if want("stack"):
        if "compa" not in scores:
            scores["compa"] = _lgbm_scores(Xco, tr, ya, cfg.get("lgbm_compa"))
        if "ctx" not in scores:
            scores["ctx"] = _lgbm_scores(Xc, tr, ya, cfg.get("lgbm_ctx"))
        scores["stack"] = _stack_scores(scores, tr, ya)

    rows = []
    for d in ("compa", "ctx", "gnn", "hybrid", "stack"):
        if d not in scores:
            continue
        rows.append(
            (
                mode,
                regime,
                seed,
                d,
                float(roc_auc_score(ya[te], scores[d][te])),
                float(_recall_at_fpr(ya[te], scores[d][te])),
            )
        )

    if dump:
        import pandas as pd  # lazy (pyarrow tylko przy dumpie)

        att = te | tr  # attack week only (split_events weeks=3 zaweza oba)
        df = pd.DataFrame(
            {
                "event_id": np.arange(len(events))[att],
                "seed": seed,
                "cascade_id": np.asarray(cids)[att],
                "bucket": np.asarray([e[2] for e in events])[att],
                "label": ya[att],
                "is_train": tr[att],
                **{f"score_{d}": scores[d][att] for d in scores},
            }
        )
        # R15/0.4: nazwa dumpu z wariantem (default/tuned/shipped/oof...), bez nadpisywania
        df.to_parquet(SCORES / f"{mode}_{variant}_{regime}_seed{seed}.parquet", index=False)
    return rows


def run(mode, seeds, out_tag):
    t0 = time.time()
    rows = []
    regimes = {
        "cascade": ["default"],
        "stealth": [1, 2, 3, 5, 999],
        "legal": [
            "baseline",
            "legal-easy",
            "legal-hard",
            "stealth",
            "stealth+legal-hard",
        ],
        "tune": ["default"],
    }[mode]
    for regime in regimes:
        print(f"=== [r14:{mode}] regime={regime} ===", flush=True)
        for seed in seeds:
            r = core_eval(seed, mode, regime)
            rows += r
            print(
                f"  seed={seed}: "
                + " | ".join(f"{d}={a:.3f}" for _, _, _, d, a, _s in r),
                flush=True,
            )
    out = RESULTS / f"r14_{out_tag}_{seeds[0]}-{seeds[-1]}_perseed.csv"
    with out.open("w", encoding="utf-8", newline="") as f:
        f.write("mode,regime,seed,detector,auc,sens_fpr1\n")
        for mode_, regime_, seed_, d, a, s in rows:
            f.write(f"{mode_},{regime_},{seed_},{d},{a:.4f},{s:.4f}\n")
    print(f"[r14:{mode}] -> {out} ({(time.time() - t0) / 60:.1f} min)")


def tune():
    """B4: wyb konfiguracji na seedach 100-104 (kaskada domyślna).
    R14/D (praca Kuraś et al.): zapis per-seed, wybór finalny przez LCB
    (analysis/r14_selection.py), nie przez maks średniej."""
    val = list(range(100, 105))
    res = {}
    perseed_rows = []
    for g in GNN_GRID:
        tag = f"gnn_dim{g['dim']}_lr{g['lr']}_ep{g['epochs']}"
        aucs = []
        for seed in val:
            r = core_eval(
                seed,
                "cascade",
                "default",
                cfg={
                    "gnn_dim": g["dim"],
                    "gnn_lr": g["lr"],
                    "gnn_epochs": g["epochs"],
                    "only": ["gnn"],
                },
                dump=False,
            )
            aucs.append([x[4] for x in r if x[3] == "gnn"][0])
        for seed, a in zip(val, aucs):
            perseed_rows.append((tag, seed, a))
        res[tag] = float(np.mean(aucs))
        print(f"[tune] {tag}: {res[tag]:.4f}", flush=True)
    for p in LGBM_GRID:
        for det, key in (("ctx", "lgbm_ctx"), ("compa", "lgbm_compa")):
            tag = f"{det}_leaves{p['num_leaves']}_est{p['n_estimators']}"
            aucs = []
            for seed in val:
                r = core_eval(
                    seed, "cascade", "default", cfg={key: p, "only": [det]}, dump=False
                )
                aucs.append([x[4] for x in r if x[3] == det][0])
            for seed, a in zip(val, aucs):
                perseed_rows.append((tag, seed, a))
            res[tag] = float(np.mean(aucs))
            print(f"[tune] {tag}: {res[tag]:.4f}", flush=True)
    best = {
        "gnn": max((k for k in res if k.startswith("gnn_")), key=res.get),
        "ctx": max((k for k in res if k.startswith("ctx_")), key=res.get),
        "compa": max((k for k in res if k.startswith("compa_")), key=res.get),
        "all": res,
    }
    (RESULTS / "r14_tuned.json").write_text(
        json.dumps(best, indent=2), encoding="utf-8"
    )
    with (RESULTS / "r14_tune_perseed.csv").open(
        "w", encoding="utf-8", newline=""
    ) as f:
        f.write("config,seed,auc\n")
        for tag, seed, a in perseed_rows:
            f.write(f"{tag},{seed},{a:.4f}\n")
    print("[tune] -> r14_tuned.json:", best["gnn"], best["ctx"], best["compa"])


def tuned_cfg():
    # R14/D: zrodlo prawdy = wybor LCB (r14_selection.json); fallback = r14_tuned.json
    sel = RESULTS / "r14_selection.json"
    p = RESULTS / "r14_tuned.json"
    if sel.exists():
        t = {
            k: v["chosen"]
            for k, v in json.loads(sel.read_text(encoding="utf-8")).items()
        }
    elif p.exists():
        t = json.loads(p.read_text(encoding="utf-8"))
    else:
        return {}
    g = t["gnn"].replace("gnn_", "").split("_")
    cfg = {
        "gnn_dim": int(g[0][3:]),
        "gnn_lr": float(g[1][2:]),
        "gnn_epochs": int(g[2][2:]),
    }
    for det, key in (("ctx", "lgbm_ctx"), ("compa", "lgbm_compa")):
        parts = t[det].replace(det + "_", "").split("_")
        cfg[key] = {"num_leaves": int(parts[0][6:]), "n_estimators": int(parts[1][3:])}
    return cfg


def retest():
    """R14-D: re-test finalistow (top-2 wg LCB z r14_selection.json) na seedach 105-109."""
    sel = json.loads((RESULTS / "r14_selection.json").read_text(encoding="utf-8"))
    rows = []
    for det in ("gnn", "ctx", "compa"):
        cands = [c for c, _ in sel[det]["top5_lcb"][:2]]
        dflt = {
            "gnn": "gnn_dim24_lr0.01_ep200",
            "ctx": "ctx_leaves31_est200",
            "compa": "compa_leaves31_est200",
        }[det]
        if dflt not in cands:
            cands.append(dflt)
        for cfg_name in cands:
            if det == "gnn":
                g = cfg_name.replace("gnn_", "").split("_")
                cfg = {
                    "gnn_dim": int(g[0][3:]),
                    "gnn_lr": float(g[1][2:]),
                    "gnn_epochs": int(g[2][2:]),
                    "only": ["gnn"],
                }
            else:
                parts = cfg_name.replace(det + "_", "").split("_")
                key = "lgbm_ctx" if det == "ctx" else "lgbm_compa"
                cfg = {
                    key: {
                        "num_leaves": int(parts[0][6:]),
                        "n_estimators": int(parts[1][3:]),
                    },
                    "only": [det],
                }
            for seed in range(105, 110):
                r = core_eval(seed, "cascade", "default", cfg=cfg, dump=False)
                auc = [x[4] for x in r if x[3] == det][0]
                rows.append((cfg_name, seed, auc))
                print(f"[retest] {cfg_name} seed={seed}: {auc:.4f}", flush=True)
    out = RESULTS / "r14_retest_perseed.csv"
    with out.open("w", encoding="utf-8", newline="") as f:
        f.write("config,seed,auc\n")
        for c, seed, a in rows:
            f.write(f"{c},{seed},{a:.4f}\n")
    print("[retest] ->", out)


def main():
    sys.argv = ARGV_BACKUP
    ap = argparse.ArgumentParser()
    ap.add_argument(
        "mode",
        choices=[
            "cascade",
            "stealth",
            "legal",
            "tune",
            "cascade_tuned",
            "cascade_shipped",
            "retest",
        ],
    )
    ap.add_argument("--seeds", default="0-19")
    args = ap.parse_args()
    lo, hi = (int(x) for x in args.seeds.split("-"))
    seeds = list(range(lo, hi + 1))
    if args.mode == "tune":
        tune()
    elif args.mode == "retest":
        retest()
    elif args.mode == "cascade_shipped":
        # R14/D eksploracyjnie: strojenie tylko tam, gdzie transferowalo (LGBM);
        # GNN domyslny (strojenie GNN nie przeszlo walidacji testowej — patrz CHANGES)
        global_cfg = {
            "lgbm_ctx": {"num_leaves": 31, "n_estimators": 100},
            "lgbm_compa": {"num_leaves": 31, "n_estimators": 100},
        }
        print("[r14] shipped cfg:", global_cfg, flush=True)
        t0 = time.time()
        rows = []
        for seed in seeds:
            r = core_eval(seed, "cascade", "default", cfg=global_cfg)
            rows += r
            print(
                f"  seed={seed}: "
                + " | ".join(f"{d}={a:.3f}" for _, _, _, d, a, _s in r),
                flush=True,
            )
        out = RESULTS / f"r14_cascade_shipped_{seeds[0]}-{seeds[-1]}_perseed.csv"
        with out.open("w", encoding="utf-8", newline="") as f:
            f.write("mode,regime,seed,detector,auc,sens_fpr1\n")
            for mode_, regime_, seed_, d, a, s in rows:
                f.write(f"cascade_shipped,{regime_},{seed_},{d},{a:.4f},{s:.4f}\n")
        print(f"[r14:cascade_shipped] -> {out} ({(time.time() - t0) / 60:.1f} min)")
    elif args.mode == "cascade_tuned":
        global_cfg = tuned_cfg()
        print("[r14] tuned cfg:", global_cfg, flush=True)
        t0 = time.time()
        rows = []
        for seed in seeds:
            r = core_eval(seed, "cascade", "default", cfg=global_cfg)
            rows += r
            print(
                f"  seed={seed}: "
                + " | ".join(f"{d}={a:.3f}" for _, _, _, d, a, _s in r),
                flush=True,
            )
        out = RESULTS / f"r14_cascade_tuned_{seeds[0]}-{seeds[-1]}_perseed.csv"
        with out.open("w", encoding="utf-8", newline="") as f:
            f.write("mode,regime,seed,detector,auc,sens_fpr1\n")
            for mode_, regime_, seed_, d, a, s in rows:
                # core_eval zwraca mode="cascade"; oznaczamy wariant tuned
                f.write(f"cascade_tuned,{regime_},{seed_},{d},{a:.4f},{s:.4f}\n")
        print(f"[r14:cascade_tuned] -> {out} ({(time.time() - t0) / 60:.1f} min)")
    else:
        run(args.mode, seeds, args.mode)


if __name__ == "__main__":
    main()
