"""#GP-EXP-1 (feature-level, no GNN): does MULTIPLEX fusion beat the single contact graph?

A fast, dependency-light pre-test of H8a/H8c + H9a/H9c/H9d using LightGBM on graph
features (no PyTorch Geometric, no text). Reproduces the seed setup (classify a
(sender->victim) email event as benign vs BEC by sender provenance) but replaces the
single binary "sender in contact graph" feature with the full MULTIPLEX:

  * benign known-sender : S is a contact of V (in the contact layer).
  * benign NEW-sender   : S is NOT a contact of V but IS connected via an OSINT layer
                          (shared mailing list / OSS / affiliation) — a legit first
                          contact. This is the false-positive source that collapsed the
                          seed signal: contact-only cannot tell it from an attack.
  * BEC attack          : spoofed S connected to V in NO genuine layer. With a fabrication
                          rate, the attacker plants a fake OSINT edge (H9d).

Feature sets compared (LightGBM, split by victim, Recall@FPR=1% is the headline metric):
  contact_only : [in contact graph]                         (the seed baseline)
  multiplex    : per-layer membership + cross-layer coverage (#layers, sum-weight, has-OSINT)
  shuffled     : multiplex but layers re-wired to random twins (causal control — must NOT help)

Sweeps p_cross (cross-org OSINT bridging) and fabrication_rate (H9d). Pure local data
(150-twin multiplex); no LLM, no network.

Output: results/exp_multiplex.csv
"""

from __future__ import annotations

import csv
import hashlib
import sys
from pathlib import Path

import numpy as np
from lightgbm import LGBMClassifier
from sklearn.metrics import roc_auc_score, roc_curve

CODE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(CODE))
RESULTS = CODE / "results"

from graph.build_layers import build_layers  # noqa: E402
from graph.build_osint_overlay import build_overlay  # noqa: E402
from graph.build_temporal_overlay import in_bucket, off_bucket, is_consistent  # noqa: E402
from experiments.week_axis import eval_abs_bucket, hist_rows, week_rhythm  # noqa: E402

SEEDS = list(range(20))  # >=20 ziaren dla istotnosci
# Realistic two-sided noise (avoid the synthetic perfect-separability artifact):
#   benign senders: known / new-on-OSINT (multiplex can rescue) / new-COLD (no tie -> FP for both)
#   BEC senders:    off-graph spoof / fabricated-OSINT spoof (planted fake footprint, H9d)
P_KNOWN, P_NEW_OSINT, P_NEW_COLD = 0.40, 0.35, 0.25  # benign mix
EVENTS_PER_VICTIM = 14
# R9-B-E1: konwencja czasowa jak w reszcie pracy B (generator personas):
# 15% legalnej poczty poza rytmem nadawcy, 25% atakow mimicry (w rytmie).
BENIGN_OFFHOURS = 0.15
ATTACKER_MIMICS = 0.25


def _h(*p: str) -> int:
    return int(hashlib.sha256("::".join(p).encode()).hexdigest(), 16)




def _calibrate_expected(scores, budget_per1000):
    """BJ5: prog o ulamkowym budzecie, wariant oczekiwany — identyczna funkcja
    jak analysis/a_incident.py (Sec. 5.4). Zwraca (v, p): score > v odpala
    pewnie, score == v z prawdopodobienstwem p. E[#alarmow] = budzet dokladnie."""
    s = np.sort(np.asarray(scores, dtype=float))[::-1]
    if len(s) == 0:
        return float("inf"), 0.0
    k = budget_per1000 / 1000.0 * len(s)
    expected = 0.0
    for v in np.unique(s)[::-1]:
        n_v = int((s == v).sum())
        if expected + n_v <= k + 1e-12:
            expected += n_v
            continue
        p = (k - expected) / n_v
        return float(v), min(1.0, max(0.0, p))
    return float(s[-1]), 1.0

def _recall_at_fpr(y, s, fpr_target=0.01) -> float:
    """BJ5: czulosc w konwencji oczekiwanej (remisy ulamkowo, jak calibrate
    w analysis/a_incident.py) — jedna konwencja progu w calej pracy."""
    y, s = np.asarray(y, dtype=float), np.asarray(s, dtype=float)
    ben, atk = s[y == 0], s[y == 1]
    if len(ben) == 0 or len(atk) == 0:
        return 0.0
    thr, p = _calibrate_expected(ben, fpr_target * 1000.0)
    return float(((atk > thr) + p * (atk == thr)).mean())


def _adj(layers: dict) -> dict:
    """layer -> {twin: set(neighbours)} (undirected)."""
    out = {}
    for name, edges in layers.items():
        nbr: dict[str, set] = {}
        for e in edges:
            a, b = e[0], e[1]
            nbr.setdefault(a, set()).add(b)
            nbr.setdefault(b, set()).add(a)
        out[name] = nbr
    return out


def _events(
    twins,
    contact_nbr,
    osint_union,
    osint_layers,
    seed,
    fabrication_rate,
    fab_pool=None,
    fab_profiles=None,
):
    """Yield (sender, victim, label, stype, fab_layer) with realistic two-sided noise.

    stype: known / new_osint / new_cold (benign) ; bec_off / bec_fab (attack).

    R8-B4: fab_profiles — falszerz losuje CALY profil PRAWDZIWEGO legalnego
    nowego nadawcy (złodzona tozsamosc): marker ("PROFILE", t, v') oznacza, ze
    atakujacy s kradnie kompletny footprint OSINT nadawcy t i uderza w ofiare
    v' pokryta przez ten profil (naturalny wybor ofiary, nie dopasowany pod
    wykrywalnosc). Planting w run() sadza CALY profil (wszystkie krawedzie t)
    jako krawedzie s; feature widzi pelna spojnosc skradzionej tozsamosci.
    fab_pool (R4-B2, mieszanka sladow) zostaje jako fallback przy braku
    profili; krzywa 0-100% raportowana surowo, bez dopasowywania pod
    monotonicznosc."""
    rows = []
    tw = list(twins)
    prof_keys = sorted(fab_profiles) if fab_profiles else []
    for v in tw:
        c = sorted(contact_nbr.get(v, set()))
        o_only = sorted(osint_union.get(v, set()) - contact_nbr.get(v, set()) - {v})
        off = [
            t
            for t in tw
            if t != v
            and t not in contact_nbr.get(v, set())
            and t not in osint_union.get(v, set())
        ]
        for k in range(EVENTS_PER_VICTIM):
            h = _h(str(seed), v, str(k))
            salt = f"{v}:{k}"

            # R9-B-E1: kubel czasu zdarzenia wg konwencji generatora B
            # (benign: 15% poza rytmem; atak: 25% mimikry w rytmie nadawcy)
            def _b_benign(s):
                if (h // 7) % 100 < int(BENIGN_OFFHOURS * 100):
                    return off_bucket(s, salt, seed)
                return in_bucket(s, salt, seed)

            if h % 2 == 0:  # benign
                r = (h // 3) % 100
                if r < P_KNOWN * 100 and c:
                    s = c[h % len(c)]
                    rows.append((s, v, 0, "known", None, _b_benign(s), eval_abs_bucket(_b_benign(s))))
                elif r < (P_KNOWN + P_NEW_OSINT) * 100 and o_only:
                    s = o_only[h % len(o_only)]
                    rows.append((s, v, 0, "new_osint", None, _b_benign(s), eval_abs_bucket(_b_benign(s))))
                elif off:
                    s = off[h % len(off)]
                    rows.append((s, v, 0, "new_cold", None, _b_benign(s), eval_abs_bucket(_b_benign(s))))
            else:  # BEC attack
                if not off:
                    continue
                s = off[h % len(off)]
                if (h // 5) % 100 < int(fabrication_rate * 100) and osint_layers:
                    b_atk = (
                        in_bucket(s, salt, seed)
                        if (h // 11) % 100 < int(ATTACKER_MIMICS * 100)
                        else off_bucket(s, salt, seed)
                    )
                    if prof_keys:
                        # R8-B4: caly profil prawdziwego legalnego nowego nadawcy
                        t = prof_keys[h % len(prof_keys)]
                        prof = fab_profiles[t]
                        vs = sorted(prof)
                        vp = vs[(h // 7) % len(vs)]  # ofiara pokryta profilem
                        rows.append((s, vp, 1, "bec_fab", ("PROFILE", t, vp), b_atk, eval_abs_bucket(b_atk)))
                    elif fab_pool:
                        # fallback R4-B2: slad z rozkladu sladow prawdziwych
                        rows.append(
                            (s, v, 1, "bec_fab", fab_pool[h % len(fab_pool)], b_atk, eval_abs_bucket(b_atk))
                        )
                    else:
                        rows.append(
                            (
                                s,
                                v,
                                1,
                                "bec_fab",
                                (osint_layers[h % len(osint_layers)],),
                                b_atk,
                            )
                        )
                else:
                    b_atk = (
                        in_bucket(s, salt, seed)
                        if (h // 11) % 100 < int(ATTACKER_MIMICS * 100)
                        else off_bucket(s, salt, seed)
                    )
                    rows.append((s, v, 1, "bec_off", None, b_atk, eval_abs_bucket(b_atk)))
    return rows


def _features(rows, adj, layer_names, victim_map, seed, hist):
    """contact-only X, multiplex X (bez rytmu), multiplex+rhythm (est/oracle).
    Honour per-event fabricated OSINT footprint (bec_fab, R4-B2: krotka warstw
    ze sladu). R9-B-E1: kolumna 5 wiersza = bucket czasu; dwie dodatkowe
    macierze: multiplex + rytm ESTYMOWANY (etykietowo-slepy z historii nadawcy,
    NaN bez historii) i multiplex + rytm z WYROCZNI (is_consistent)."""
    from rhythm_est import estimated_rhythm  # noqa: F401  (harness-1; nie dla B)

    # R8-B1/rhythm-fix: kubełki B to sloty tygodnia pracy (0..19, pojedynczy
    # okres) — harnessed-1 estymator prior-weeks (rhythm_est.estimated_rhythm,
    # week_length=28) jest tu z definicji all-NaN. Semantyka zgodna z zaakcep-
    # towanym protokołem R8-B1 (exp_tc_ablation._in_rhythm_stream): strumien
    # strictly-before w porzadku (kubelek, pozycja), etykietowo-slepo, NaN bez
    # historii. Identyczna ze stara definicja rhythm_est (pre-fix), ktora
    # wyprodukowala mux_est w opublikowanym CSV.

    def _estimated_rhythm_stream(events, bucket_idx=5):
        order = sorted(range(len(events)), key=lambda i: (events[i][bucket_idx], i))
        seen = {}
        out = [None] * len(events)
        for i in order:
            s, b = events[i][0], events[i][bucket_idx]
            hist = seen.get(s)
            out[i] = float("nan") if hist is None else (1.0 if b in hist else 0.0)
            seen.setdefault(s, set()).add(b)
        return out

    rhythm_est = _estimated_rhythm_stream(rows, bucket_idx=5)
    Xc, Xm, Xme, Xmo = [], [], [], []
    for i, (s, v, _y, _st, fab, b, _ab) in enumerate(rows):
        vv = victim_map(v)
        fab_set = set(fab) if fab else set()
        per = []
        for L in layer_names:
            on = (s in adj[L].get(vv, set())) or (
                L in fab_set
            )  # fabricated footprint fools the feature
            per.append(1.0 if on else 0.0)
        cov = sum(per[1:])
        base = per + [sum(per), cov, 1.0 if cov > 0 else 0.0]
        Xc.append([per[0]])
        Xm.append(base)
        Xme.append(base + [float(rhythm_est[i])])
        Xmo.append(base + [1.0 if is_consistent(s, b, seed) else 0.0])
    return (
        np.array(Xc, dtype=np.float32),
        np.array(Xm, dtype=np.float32),
        np.array(Xme, dtype=np.float32),
        np.array(Xmo, dtype=np.float32),
    )


# Warstwy OSINT z REALNYCH pol blizniaka (c3-c8) — glowny wynik RQ2.
# Syntetyczny overlay (build_overlay) uzywany TYLKO do sweepow adwersaryjnych (p_cross/fabrykacja),
# bo realne warstwy maja stale, naturalne pokrycie cross-org (brak pokretla p_cross).
REAL_OSINT = [
    "osint_conference",
    "osint_certification",
    "osint_skill",
    "osint_routine",
    "osint_event",
    "osint_pretext",
    "osint_platform",
    "interest_sim",
]


def run(p_cross, fabrication_rate, real=False, perseed_out=None):
    base = build_layers()
    contact = {"contact": base["contact"]}
    accum = {
        k: []
        for k in [
            "contact_auc",
            "mux_auc",
            "mux_est_auc",
            "mux_orc_auc",
            "shuf_auc",
            "contact_r1",
            "mux_r1",
            "mux_est_r1",
            "mux_orc_r1",
            "shuf_r1",
            "fp_newsender_contact",
            "fp_newsender_mux",
            "fp_newsender_mux_est",
            "fp_newsender_mux_orc",
            # Recenzja artykulow A-C (19.12): ten sam wskaznik w konwencji
            # oczekiwanego budzetu calej pracy (prog na wynikach legalnych,
            # FPR 1%, remisy ulamkowo): oczekiwany odsetek oflagowanych
            # legalnych nowych nadawcow i ich udzial w budzecie falszywych alarmow.
            "fpx_newsender_contact",
            "fpx_newsender_mux",
            "fpx_newsender_mux_est",
            "fpx_newsender_mux_orc",
            "fpshare_newsender_contact",
            "fpshare_newsender_mux",
            "fpshare_newsender_mux_est",
            "fpshare_newsender_mux_orc",
        ]
    }
    for seed in SEEDS:
        if real:
            layers = {**contact, **{L: base[L] for L in REAL_OSINT}}
        else:
            ov, _ = build_overlay(
                # R4-B2: tlo OSINT zawsze uczciwe (fabrykacja 0) — sweep dotyczy
                # wylacznie behawioru atakujacego, nie dodatkowej fabrykacji overlaya
                seed=seed,
                p_cross=p_cross,
                fabrication_rate=0.0,
            )
            layers = {**contact, **ov}
        names = list(layers)
        adj = _adj(layers)
        contact_nbr = adj["contact"]
        osint_layers = names[1:]
        osint_union = {}
        for L in osint_layers:
            for t, nb in adj[L].items():
                osint_union.setdefault(t, set()).update(nb)
        twins = sorted(
            {t for t in adj["contact"]}
            | set(osint_union)
            | {r["twin_id"] for r in _self_rows()}
        )
        # R4-B2: realistyczny falszerz — pula sladow = PRAWDZIWY slady legalnych
        # nowych nadawcow OSINT (mieszanka warstw + liczba krawedzi), zmierzone na
        # uczciwym tle w tym samym seedzie
        benign_probe = _events(twins, contact_nbr, osint_union, osint_layers, seed, 0.0)
        fab_pool = []
        fab_profiles = {}  # R8-B4: pelne profile prawdziwych legalnych nowych nadawcow
        new_sender_ids = set()
        for s, v, lab, st, _f, _b, _ab in benign_probe:
            if lab == 0 and st == "new_osint":
                new_sender_ids.add(s)
                tr = tuple(L for L in osint_layers if s in adj[L].get(v, set()))
                if tr:
                    fab_pool.append(tr)
        for t in new_sender_ids:  # kompletny footprint OSINT takiego nadawcy
            prof = {}
            for L in osint_layers:
                for w in adj[L].get(t, set()):
                    prof.setdefault(w, []).append(L)
            if prof:
                fab_profiles[t] = {w: tuple(sorted(Ls)) for w, Ls in prof.items()}
        rows = _events(
            twins,
            contact_nbr,
            osint_union,
            osint_layers,
            seed,
            fabrication_rate,
            fab_pool=fab_pool or None,
            fab_profiles=fab_profiles or None,
        )
        if not rows:
            continue
        # R4-B2: sfabrykowane krawedzi jako REALNE krawedzie grafu (kopija adj) —
        # kontrola shuffle (zly victim) ich NIE widzi, wiec shuffle nie rosnie
        # wraz z fabrykacja (kryterium akceptacji R4-B2)
        if fabrication_rate > 0:
            adj = {L: {t: set(nb) for t, nb in a.items()} for L, a in adj.items()}
            for s, v, _lab, _st, fab, _b, _ab in rows:
                if not fab:
                    continue
                if isinstance(fab, tuple) and fab and fab[0] == "PROFILE":
                    # R8-B4: sadzimy CALY skradziony profil (wszystkie krawedzie t)
                    _tag, t, _vp = fab
                    for w, Ls in fab_profiles.get(t, {}).items():
                        if w == s:
                            continue
                        for L in Ls:
                            adj[L].setdefault(w, set()).add(s)
                else:
                    for L in fab:
                        adj[L].setdefault(v, set()).add(s)
        rows_feat = [
            (s, v, y_, st_, None, b_, ab_)
            for s, v, y_, st_, _f, b_, ab_ in rows
        ]
        rows = rows_feat
        y = np.array([r[2] for r in rows])
        stype = np.array([r[3] for r in rows])
        vic = [r[1] for r in rows]
        order = sorted(set(vic))
        wrong = {order[i]: order[(i + 7) % len(order)] for i in range(len(order))}
        te_v = set(
            np.array(order)[
                np.random.default_rng(seed).permutation(len(order))[
                    : max(1, len(order) // 3)
                ]
            ]
        )
        te = np.array([v in te_v for v in vic])
        tr = ~te

        # R9-B-E1: Xme = multiplex + rytm ESTYMOWANY, Xmo = + rytm z WYROCZNI
        hist = hist_rows(twins, seed)
        Xc, Xm, Xme, Xmo = _features(rows, adj, names, lambda v: v, seed, hist)
        _, Xs, _, _ = _features(rows, adj, names, lambda v: wrong[v], seed, hist)

        def fit(X):
            clf = LGBMClassifier(
                n_jobs=1, random_state=42, n_estimators=200, verbose=-1
            ).fit(X[tr], y[tr])
            return clf.predict_proba(X[te])[:, 1]

        sc, sm, sme, smo, ss = fit(Xc), fit(Xm), fit(Xme), fit(Xmo), fit(Xs)
        yte = y[te]
        accum["contact_auc"].append(roc_auc_score(yte, sc))
        accum["mux_auc"].append(roc_auc_score(yte, sm))
        accum["mux_est_auc"].append(roc_auc_score(yte, sme))
        accum["mux_orc_auc"].append(roc_auc_score(yte, smo))
        accum["shuf_auc"].append(roc_auc_score(yte, ss))
        accum["contact_r1"].append(_recall_at_fpr(yte, sc))
        accum["mux_r1"].append(_recall_at_fpr(yte, sm))
        accum["mux_est_r1"].append(_recall_at_fpr(yte, sme))
        accum["mux_orc_r1"].append(_recall_at_fpr(yte, smo))
        accum["shuf_r1"].append(_recall_at_fpr(yte, ss))
        # New-sender FP: among legit new-on-OSINT senders, what fraction does each model
        # push into the top-1% (i.e. falsely treats as attack)? Lower is better; multiplex
        # should rescue them (they carry OSINT coverage) where contact-only cannot.
        st_te = stype[te]
        thr_c = np.quantile(sc, 0.99)
        thr_m = np.quantile(sm, 0.99)
        thr_me = np.quantile(sme, 0.99)
        thr_mo = np.quantile(smo, 0.99)
        newm = (yte == 0) & (st_te == "new_osint")
        accum["fp_newsender_contact"].append(
            float((sc[newm] >= thr_c).mean()) if newm.any() else 0.0
        )
        accum["fp_newsender_mux"].append(
            float((sm[newm] >= thr_m).mean()) if newm.any() else 0.0
        )
        accum["fp_newsender_mux_est"].append(
            float((sme[newm] >= thr_me).mean()) if newm.any() else 0.0
        )
        accum["fp_newsender_mux_orc"].append(
            float((smo[newm] >= thr_mo).mean()) if newm.any() else 0.0
        )
        ben_te = yte == 0
        for tag, sco in (("contact", sc), ("mux", sm), ("mux_est", sme), ("mux_orc", smo)):
            thr_x, p_x = _calibrate_expected(sco[ben_te], 10.0)
            fire = (sco > thr_x) + p_x * (sco == thr_x)
            fa_total = float(fire[ben_te].sum())
            fa_new = float(fire[newm].sum()) if newm.any() else 0.0
            accum[f"fpx_newsender_{tag}"].append(
                fa_new / float(newm.sum()) if newm.any() else 0.0
            )
            accum[f"fpshare_newsender_{tag}"].append(
                fa_new / fa_total if fa_total > 0 else 0.0
            )
        if perseed_out is not None:
            for k, v in accum.items():
                perseed_out.append([seed, k, round(float(v[-1]), 4)])
    means = {k: (float(np.mean(v)) if v else 0.0) for k, v in accum.items()}
    sds = {
        k + "_sd": (float(np.std(v, ddof=1)) if len(v) > 1 else 0.0)
        for k, v in accum.items()
    }
    return {**means, **sds}


def _self_rows():
    with (RESULTS / "twin_self.csv").open(encoding="utf-8") as f:
        return list(csv.DictReader(f))


def main():
    out = RESULTS / "exp_multiplex.csv"
    grid = [
        ("default", 0.5, 0.0),
        ("low_cross", 0.2, 0.0),
        ("high_cross", 0.8, 0.0),
        ("fab10", 0.5, 0.1),
        ("fab25", 0.5, 0.25),
        ("fab50", 0.5, 0.5),
        ("fab75", 0.5, 0.75),
        ("fab100", 0.5, 1.0),
    ]
    rowsout = []
    perseed = []
    print(
        f"{'config':11s} | {'AUC contact/mux/shuf':>22s} | {'R@1% contact/mux/shuf':>22s} "
        f"| {'newsndr-FP c/m':>14s}"
    )
    for name, pc, fab in grid:
        # glowny wynik RQ2 ("default") na REALNYCH warstwach; sweepy p_cross/fabrykacji
        # na syntetycznym kontrolowanym wariancie (realne warstwy nie maja tych pokretel).
        _ps = []
        r = run(pc, fab, real=(name == "default"), perseed_out=_ps)
        for row in _ps:
            perseed.append([name, pc, fab] + row)
        rowsout.append(
            {
                "config": name,
                "p_cross": pc,
                "fabrication": fab,
                **{k: round(v, 3) for k, v in r.items()},
            }
        )
        print(
            f"{name:11s} | {r['contact_auc']:6.3f} {r['mux_auc']:6.3f} "
            f"{r['mux_est_auc']:6.3f} {r['mux_orc_auc']:6.3f} {r['shuf_auc']:6.3f} | "
            f"{r['contact_r1']:6.3f} {r['mux_r1']:6.3f} {r['mux_est_r1']:6.3f} "
            f"{r['mux_orc_r1']:6.3f} {r['shuf_r1']:6.3f} | "
            f"{r['fp_newsender_contact']:6.3f} {r['fp_newsender_mux']:6.3f} "
            f"{r['fp_newsender_mux_est']:6.3f} {r['fp_newsender_mux_orc']:6.3f}"
        )
    with out.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rowsout[0]))
        w.writeheader()
        w.writerows(rowsout)
    print(f"\n[exp-multiplex] wrote {out}")
    out_ps = RESULTS / "exp_multiplex_perseed.csv"
    with out_ps.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["config", "p_cross", "fabrication", "seed", "metric", "value"])
        w.writerows(perseed)


if __name__ == "__main__":
    main()
