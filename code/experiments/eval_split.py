# -*- coding: utf-8 -*-
"""R11-A1: uczciwy podzial train/test na wielotygodniowym harnessie.

Problem (R11): przy WEEKS=3 ataki zyja wylacznie w tygodniu ostatnim, a
dotychczasowy podzial train/test bral zdarzenia ze WSZYSTKICH tygodni —
bezwzgledny numer kubełka sam w sobie rozdzielal atak od tla (LightGBM na
samej kolumnie bucketa: AUC 0.89). Kazda ocena przy WEEKS>1 musi therefore
ograniczac przyklady treningowe I testowe do tygodnia ataku; tygodnie
historii zostaja w strumieniu (dla estymacji rytmu, licznikow COMPA,
kontekstu, pamieci GNN), ale nie sa przykladami.

Uzywanie: `split_events(events, seed, split=...)` zwraca maski (tr, te).
`history_mask(events)` zwraca maske zdarzen z tygodni historii (do cech
strumieniowych liczonych z przeszlosci, np. stopnie wezlow w _node_features).
"""

from __future__ import annotations

import numpy as np


def _resolve_weeks(weeks):
    if weeks is not None:
        return weeks
    from exp_cascade import WEEKS  # lazy: unika cyklu importow

    return WEEKS


JOINT_DIAG = {}  # R20: diagnostyka ostatniego podzialu joint


def split_events(
    events, seed, split="victim", weeks=None, t_week=28, twins=None, org_map=None, cids=None
):
    """Maski (tr, te) dla strumienia zdarzen (sender, recipient, bucket, label).

    Podzial jak dotychczas (po ofiarach albo po organizacjach — ten sam rng
    i ta sama proporcja 1/3), a przy weeks > 1 dodatkowo BOTH tr i te
    ograniczone do zdarzen z tygodnia ataku (bucket // t_week == weeks - 1).
    Zdarzenia z tygodni historii nie sa ani treningowe, ani testowe.
    """
    weeks = _resolve_weeks(weeks)
    rng = np.random.default_rng(seed)
    if split == "org":
        if org_map is not None:
            # R11 fix: przy uruchomieniu `python exp_cascade.py` modul jest
            # __main__, a import exp_cascade w eval_split tworzylby DRUGI
            # egzemplarz z pustym _ORG_CACHE (scale mode) -> pusty zbior testowy.
            omap = org_map
        else:
            from exp_cascade import _org_map

            omap = _org_map()
        pool = (
            twins
            if twins is not None
            else sorted({x for e in events for x in (e[0], e[1])})
        )
        orgs = sorted({omap[t] for t in pool if t in omap})
        te_orgs = set(
            np.array(orgs)[rng.permutation(len(orgs))[: max(1, len(orgs) // 3)]]
        )
        te = np.array([omap.get(e[1]) in te_orgs for e in events])
    elif split == "cascade":
        # R19-C (R19_PREREG.md): kaskady rozlaczne miedzy treningiem a testem. Ataki kaskady
        # (cascade_id >= 0) trafiaja w calosci po jednej stronie (1/3 kaskad do testu); legalne
        # dzielone po ofiarach jak dotad, przy czym ofiary atakow kaskad testowych naleza do testu.
        assert cids is not None and len(cids) == len(events), "split=cascade wymaga cids"
        vics = sorted({e[1] for e in events})
        te_v = set(np.array(vics)[rng.permutation(len(vics))[: max(1, len(vics) // 3)]])
        casc = sorted({c for c in cids if c >= 0})
        te_c = set(np.array(casc)[rng.permutation(len(casc))[: max(1, len(casc) // 3)]])
        te_v |= {e[1] for e, c in zip(events, cids) if c in te_c}
        te = np.array([(c in te_c) if c >= 0 else (e[1] in te_v) for e, c in zip(events, cids)])
    elif split == "joint":
        # R20 (R20_PREREG.md): rozlacznosc jednoczesnie po ofiarach i po kaskadach. Test: legalne z ofiara
        # testowa + ataki z kaskada testowa I ofiara testowa; trening: legalne z ofiara treningowa + ataki
        # z kaskada treningowa I ofiara treningowa; ataki mieszane nie sa ani treningiem, ani testem.
        assert cids is not None and len(cids) == len(events), "split=joint wymaga cids"
        vics = sorted({e[1] for e in events})
        te_v = set(np.array(vics)[rng.permutation(len(vics))[: max(1, len(vics) // 3)]])
        rng_c = np.random.default_rng(seed + 20020)
        casc = sorted({c for c in cids if c >= 0})
        te_c = set(np.array(casc)[rng_c.permutation(len(casc))[: max(1, len(casc) // 3)]]) if casc else set()
        te = np.array([(e[1] in te_v) and (c < 0 or c in te_c) for e, c in zip(events, cids)])
        tr = np.array([(e[1] not in te_v) and (c < 0 or c not in te_c) for e, c in zip(events, cids)])
        if weeks > 1:
            att = np.array([e[2] // t_week == weeks - 1 for e in events])
            tr = tr & att
            te = te & att
        # kontrola rozlacznosci (R20): ofiary i kaskady atakow testowych nie wystepuja w atakach treningowych
        tr_v = {e[1] for e, m in zip(events, tr) if m and e[3] == 1}
        tr_c = {c for c, m, e in zip(cids, tr, events) if m and e[3] == 1}
        for e, c, m in zip(events, cids, te):
            if m and e[3] == 1:
                assert e[1] not in tr_v and c not in tr_c, "R20: naruszona rozlacznosc"
        JOINT_DIAG.clear()
        JOINT_DIAG.update(
            att_train=int(sum(1 for e, m in zip(events, tr) if m and e[3] == 1)),
            att_test=int(sum(1 for e, m in zip(events, te) if m and e[3] == 1)),
            att_excluded=int(sum(1 for e, a, b in zip(events, tr, te) if e[3] == 1 and not a and not b
                                 and (weeks <= 1 or e[2] // t_week == weeks - 1))),
            prevalence_test=float(np.mean([e[3] for e, m in zip(events, te) if m])) if te.any() else float("nan"),
        )
        return tr, te
    else:
        vics = sorted({e[1] for e in events})
        te_v = set(np.array(vics)[rng.permutation(len(vics))[: max(1, len(vics) // 3)]])
        te = np.array([e[1] in te_v for e in events])
    tr = ~te
    if weeks > 1:
        att = np.array([e[2] // t_week == weeks - 1 for e in events])
        tr = tr & att
        te = te & att
    return tr, te


def history_mask(events, weeks=None, t_week=28):
    """Maska zdarzen z tygodni historii (0..weeks-2) — dane dla cech
    strumieniowych, nie przyklady treningowe/testowe."""
    weeks = _resolve_weeks(weeks)
    if weeks <= 1:
        return np.zeros(len(events), dtype=bool)
    return np.array([e[2] // t_week < weeks - 1 for e in events], dtype=bool)
