"""Premisa P2: kaskada lateral-movement = sygnal WIELOHOPOWY, ktorego 1-hop nie widzi (#GP-EXP-17).

Diagnostyk EXP-14/15 pokazal: na punktowym modelu zdarzen sygnal jest tabelaryczny (1-hop
membership + bit czasu) -> GNN nie ma czego sie uczyc. Tu modelujemy atak WIERNIEJ: lateral
phishing jako PROPAGACJE na grafie kontaktow (przejety wezel -> jego kontakty -> ich kontakty,
w czasie). Pojedyncze zdarzenie ataku (A->B) wyglada LOKALNIE jak zwykla poczta od znanego
kontaktu (A JEST kontaktem B, moze byc w rytmie). Jedyny sygnal to KONTEKST KASKADY:
synchroniczny burst u sasiadow B + swiezosc "dotkniecia" nadawcy A. To z natury wielohopowe
i czasowe -> model 1-hop powinien byc ~losowy, a kontekst-sasiedztwa / GNN powinien wygrac.

Cel: pokazac, ze premisa P2 trzyma (istnieje sygnal, ktorego cechy 1-hop nie lapia).
Detektory: (1) 1-hop tabelaryczny, (2) kontekst-sasiedztwa tabelaryczny, (3) featuralny GNN
po grafie zdarzen czasowych. Metryki: AUC, Recall@FPR1% dla wykrycia zdarzen kaskady.

WAZNE (brak wycieku etykiety): cechy kontekstu liczone z OBSERWOWALNEGO strumienia wszystkich
wiadomosci (benign+atak, BEZ etykiet) -- burst/recency to wzorzec ruchu, nie ukryty stan infekcji.

Wyjscie: results/exp_cascade.csv
"""

from __future__ import annotations

import csv
import hashlib
import os
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np
import torch
import torch.nn as nn
from lightgbm import LGBMClassifier
from sklearn.metrics import roc_auc_score, roc_curve

CODE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(CODE))
RESULTS = CODE / "results"

from graph.build_layers import build_layers  # noqa: E402
from graph.build_temporal_overlay import (  # noqa: E402
    in_bucket,
    is_consistent,
    is_consistent_abs,
)
from rhythm_est import estimated_rhythm, permutation_invariance  # noqa: E402
from eval_split import split_events, history_mask  # noqa: E402

SEEDS = list(range(int(__import__("os").environ.get("R15_SEEDS", "5"))))  # R15/B5: 20 seedow
T_BUCKETS = 28  # kubełkow na tydzien (jak rytm w P1)
# R9 multi-week (prerejestracja 2026-11-26): WEEKS=3 -> 2 tyg. historii + tydzien
# ataku; WEEKS=1 zachowuje dotychczasowe jedno-okresowe przebiegi.
WEEKS = int(os.environ.get("R9_WEEKS", "1"))
T_ABS = T_BUCKETS * WEEKS
OFF_RHYTHM_FRAC = 0.15  # legalny ruch poza rytmem (deklarowane w pracy A)
N_CASCADES = 18  # liczba kaskad (patient-zero) na przebieg
MAX_HOPS = 4  # glebokosc propagacji
P_INFECT = 0.6  # prawdop. ze odbiorca staje sie kolejnym nosicielem
BENIGN_PER_BUCKET = 60  # punktowy ruch legalny na bucket
WINDOW = 2  # okno czasowe dla cech burst/recency
DIM = 24
EPOCHS = 200
torch.manual_seed(0)


def _h(*p):
    return int(hashlib.sha256("::".join(p).encode()).hexdigest(), 16)


def _recall_at_fpr(y, s, t=0.01):
    y, s = np.asarray(y), np.asarray(s)
    if y.sum() == 0 or (y == 0).sum() == 0:
        return 0.0
    fpr, tpr, _ = roc_curve(y, s)
    m = fpr <= t
    return float(tpr[m].max()) if m.any() else 0.0


SPLIT = "org" if "org" in sys.argv else ("cascade" if "cascade" in sys.argv else ("joint" if "joint" in sys.argv else "victim"))  # R19-C: cascade, R20: joint
# Skala: 'scaleN=<int>' -> graf budowany strukturalnie (org_graph.build_structural), bez LLM.
SCALE_N = next(
    (int(a.split("=")[1]) for a in sys.argv if a.startswith("scaleN=")), None
)
# R18-C: liczba epok GNN niezalezna od skali (R18_EPOCHS) i wszystkie ziarna przy skali;
# bez zmiennej zachowanie jak dotad (120 epok, przy SCALE_N 80 epok i 3 ziarna)
R18_EPOCHS = int(os.environ["R18_EPOCHS"]) if os.environ.get("R18_EPOCHS") else None
TGN_EPOCHS = R18_EPOCHS if R18_EPOCHS else (80 if SCALE_N else 120)
R18_TAG = f"_r18e{R18_EPOCHS}" if R18_EPOCHS else ""
if R18_EPOCHS and __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from r18_env import ensure_hashseed

    ensure_hashseed()
    if os.environ.get("R18_THREADS"):
        import torch as _t

        _t.set_num_threads(int(os.environ["R18_THREADS"]))

_ORG_CACHE = {}


def _org_map():
    if SCALE_N:
        return _ORG_CACHE  # wypelniany w _contact_graph
    with (RESULTS / "twin_self.csv").open(encoding="utf-8") as f:
        return {r["twin_id"]: r["org"] for r in csv.DictReader(f)}


def _contact_graph():
    nbr = {}
    if SCALE_N:
        from data.org_graph import build_structural, contacts

        nodes = build_structural(SCALE_N)
        _ORG_CACHE.clear()
        for tid, node in nodes.items():
            _ORG_CACHE[tid] = node["org"]
            for c in contacts(node):
                nbr.setdefault(tid, set()).add(c)
                nbr.setdefault(c, set()).add(tid)
    else:
        base = build_layers()
        for a, b in base["contact"]:
            nbr.setdefault(a, set()).add(b)
            nbr.setdefault(b, set()).add(a)
    twins = sorted(nbr)
    return twins, nbr


def _simulate(seed, return_cids=False):
    """Zwraca liste zdarzen (sender, recipient, bucket, label) + graf kontaktow.
    Atak = propagacja kaskady po kontaktach w czasie; benign = punktowy ruch znanych kontaktow.
    R14: return_cids=True dodaje 4. element — liste cascade_id (atak: 0..n-1, benign: -1)."""
    twins, nbr = _contact_graph()
    rng = np.random.default_rng(seed)
    events = []
    cids = []  # R14: parallel do events (przesortowane identycznie)
    # skalowanie ruchu proporcjonalne do N (zachowuje proporcje atak/benign)
    n_casc = N_CASCADES if SCALE_N is None else max(N_CASCADES, len(twins) // 8)
    ben_pb = (
        BENIGN_PER_BUCKET
        if SCALE_N is None
        else max(BENIGN_PER_BUCKET, int(len(twins) * 0.4))
    )

    # --- kaskady (label=1) ---
    seeds0 = [twins[i] for i in rng.permutation(len(twins))[:n_casc]]
    for ci, s0 in enumerate(seeds0):
        if WEEKS > 1:
            # prerejestracja: atak w OSTATNIM tygodniu (detektory maja WEEKS-1
            # tygodnie historii do estymacji rytmu)
            t0 = (WEEKS - 1) * T_BUCKETS + int(rng.integers(0, T_BUCKETS - MAX_HOPS))
        else:
            t0 = int(rng.integers(0, T_BUCKETS - MAX_HOPS))
        infected = {s0}
        frontier = [s0]
        for hop in range(MAX_HOPS):
            nxt = []
            bucket = t0 + hop
            for u in frontier:
                targets = sorted(nbr.get(u, ()))
                rng.shuffle(targets)
                for v in targets:
                    if v in infected:
                        continue
                    events.append((u, v, bucket, 1))  # malicious send u->v
                    cids.append(ci)
                    if rng.random() < P_INFECT:
                        infected.add(v)
                        nxt.append(v)
            frontier = nxt
            if not frontier:
                break

    # --- benign punktowy (label=0): znany kontakt, w rytmie nadawcy ---
    if WEEKS > 1:
        # prerejestracja: 85% wysylek w kubełkach rytmu nadawcy (oracle
        # weekly_active zmapowane na sloty tygodnia), 15% off-rhythm —
        # dopiero teraz generator robi to, co praca A deklaruje.
        from graph.build_temporal_overlay import weekly_active

        actives_by_slot = {b: [] for b in range(T_BUCKETS)}
        inactive_by_slot = {b: [] for b in range(T_BUCKETS)}
        for t in twins:
            # R11-A2: rytm biezacego seeda (wyrocznia pyta o ten sam rytm);
            # poprzednio seed 0 -> dla seedow >= 1 wyrocznia byla losowa
            act = weekly_active(t, T_BUCKETS, seed)
            for slot in range(T_BUCKETS):
                (actives_by_slot if slot in act else inactive_by_slot)[slot].append(t)
        for bucket in range(T_ABS):
            slot = bucket % T_BUCKETS
            for _ in range(ben_pb):
                if rng.random() >= OFF_RHYTHM_FRAC:
                    pool = actives_by_slot[slot]
                    if not pool:
                        continue
                    s = pool[int(rng.integers(len(pool)))]
                else:
                    pool = inactive_by_slot[slot]
                    if not pool:
                        continue
                    s = pool[int(rng.integers(len(pool)))]
                cs = sorted(nbr.get(s, ()))
                if not cs:
                    continue
                v = cs[int(rng.integers(len(cs)))]
                events.append((s, v, bucket, 0))
                cids.append(-1)
    else:
        for bucket in range(T_BUCKETS):
            for _ in range(ben_pb):
                v = twins[int(rng.integers(len(twins)))]
                cs = sorted(nbr.get(v, ()))
                if not cs:
                    continue
                s = cs[int(rng.integers(len(cs)))]
                events.append((s, v, bucket, 0))
                cids.append(-1)
    # R14: identyczna permutacja events i cids
    _perm = rng.permutation(len(events))
    events = [events[i] for i in _perm]
    cids = [cids[i] for i in _perm]
    if return_cids:
        return twins, nbr, events, cids
    return twins, nbr, events


def _index_traffic(events):
    """Indeksy OBSERWOWALNE (bez etykiet): kto byl odbiorca / nadawca w danym buckecie."""
    recv_by_bucket = {}  # bucket -> set odbiorcow
    sent_by_bucket = {}  # bucket -> set nadawcow
    for s, v, b, _y in events:
        recv_by_bucket.setdefault(b, set()).add(v)
        sent_by_bucket.setdefault(b, set()).add(s)
    return recv_by_bucket, sent_by_bucket


def _features(events, nbr, recv_by_bucket, sent_by_bucket, seed, rhythm_mode="est"):
    # R21-C: okno cech kontekstu (burst/recency/prop) z R21_WINDOW; domyslnie WINDOW=2 (bez zmian)
    _ctx_w = int(os.environ.get("R21_WINDOW", WINDOW))
    """Zwraca X_1hop, X_ctx (1hop + kontekst kaskady), y.

    R9-A-E1: rhythm_mode="est" (glowny) — bit rytmu estymowany etykietowo-slepo
    z historii nadawcy w strumieniu (rhythm_est.estimated_rhythm; NaN przy
    braku historii, jak _in_rhythm_stream w pracy B). rhythm_mode="oracle" —
    poprzedni bit is_consistent (prawdziwy rytm z generatora) jako JAWNY
    wiersz kontrolny.

    PRZYCZYNOWOSC ZDARZENIOWA (fix po recenzji wewnetrznej): zdarzenie e widzi wylacznie
    zdarzenia o scisle wczesniejszym znaczniku czasu t(e) = (kubelek, pozycja na liscie
    strumienia) — wczesniejsze kubełki okna [b-W, b-1] ORAZ wczesniejsze zdarzenia TEGO
    samego kubełka (regula remisow: porzadek tasowanej listy, losowy ale ustalony).
    Poprzedni podzial po kubełkach (<= b-1) ukrywal fale budujaca sie w biezacym kubełku
    i faworyzowal liczniki wolumetryczne pod blastem (zrodel asymetrii na SNAP)."""
    n = len(events)
    X1 = [None] * n
    Xc = [None] * n
    y = [None] * n
    recv_b: dict = defaultdict(
        set
    )  # kubelek -> odbiorcy (prefix, wypelniany przy przejsciu)
    sent_b: dict = defaultdict(set)  # kubelek -> nadawcy (prefix)
    order = sorted(range(n), key=lambda i: (events[i][2], i))
    # R9-A-E1: estymat rytmu liczony raz, w porzadku strumienia (etykietowo-slepy)
    rhythm = estimated_rhythm(events) if rhythm_mode == "est" else None
    for i in order:
        s, v, b, lab = events[i]
        cs = nbr.get(v, set())
        deg_v, deg_s = len(cs), len(nbr.get(s, set()))
        # --- cechy 1-hop (lokalnie atak wyglada normalnie) ---
        f_s_in_contacts = 1.0 if s in cs else 0.0
        if rhythm_mode == "est":
            f_rhythm = rhythm[i]  # 1.0 / 0.0 / NaN (brak historii)
        else:
            if WEEKS > 1:
                f_rhythm = 1.0 if is_consistent_abs(s, b, T_BUCKETS, seed) else 0.0
            else:
                f_rhythm = 1.0 if is_consistent(s, b, seed) else 0.0
        f1 = [f_s_in_contacts, f_rhythm, float(deg_v), float(deg_s)]
        # --- kontekst kaskady (OBSERWOWALNY: burst sasiadow + swiezosc nadawcy) ---
        # okno PRZESZLE zdarzeniowe: kompletne kubełki [b-W, b-1] + prefix biezacego b
        recent_recv = set(recv_b.get(b, ()))
        recent_sent = set(sent_b.get(b, ()))
        for bb in range(max(0, b - _ctx_w), b):
            recent_recv |= recv_b.get(bb, set())
            recent_sent |= sent_b.get(bb, set())
        burst = len((cs - {s}) & recent_recv) / max(1, deg_v)
        sender_recency = 1.0 if s in recent_recv else 0.0
        prop = len((cs - {s}) & recent_sent) / max(1, deg_v)
        Xc[i] = f1 + [burst, sender_recency, prop]
        X1[i] = f1
        y[i] = float(lab)
        recv_b[b].add(v)
        sent_b[b].add(s)
    return (np.array(X1, np.float32), np.array(Xc, np.float32), np.array(y, np.float32))


def _torch_safe(X1):
    """R9-A-E1: kopia cech 1-hop dla torch — NaN rytmu estymowanego (brak historii)
    imputowany neutralnie na 0.5 (torch nie toleruje NaN; LGBM dostaje NaN).

    R11-A1: LGBM dostaje surowy NaN (LightGBM obsluguje braki natywnie);
    poprzednia imputacja 0.5 dla LGBM w trybie WEEKS>1 czynila NaN markerem
    klasy (ataki w tygodniu ataku mialy historie, benign z tygodnia 0 nie)."""
    X = np.array(X1, np.float32)
    X[:, 1] = np.nan_to_num(X[:, 1], nan=0.5)
    return X


# --- featuralny GNN po grafie kontaktow (uczy sie agregowac kontekst) ---
class CascadeGNN(nn.Module):
    def __init__(self, node_dim, edge_dim, dim=DIM):
        super().__init__()
        self.proj = nn.Linear(node_dim, dim)
        self.w1 = nn.Linear(dim, dim)
        self.w2 = nn.Linear(dim, dim)
        self.clf = nn.Sequential(
            nn.Linear(dim * 3 + edge_dim, 48),
            nn.ReLU(),
            nn.Dropout(0.2),
            nn.Linear(48, 1),
        )

    def forward(self, A, Xn, s_idx, v_idx, edge_feat):
        h = torch.relu(self.proj(Xn))
        h = torch.relu(A @ self.w1(h))
        h = A @ self.w2(h)
        e = torch.cat([h[s_idx], h[v_idx], h[s_idx] * h[v_idx], edge_feat], dim=1)
        return self.clf(e).squeeze(1)


class TemporalGNN(nn.Module):
    """TGN-lite: pamiec wezla aktualizowana bucket-po-buckecie z OBSERWOWALNEGO ruchu.
    Zdarzenie w buckecie b klasyfikowane stanem SPRZED aktualizacji b (brak wycieku):
    wezel swiezo 'dotkniety' w b-1 niesie w pamieci sygnal propagacji -> uczy sie kaskady."""

    def __init__(self, node_dim, edge_dim, dim=DIM):
        super().__init__()
        self.proj = nn.Linear(node_dim, dim)
        self.msg = nn.Linear(dim, dim)
        self.upd = nn.GRUCell(dim, dim)
        self.clf = nn.Sequential(
            nn.Linear(dim * 3 + edge_dim, 48),
            nn.ReLU(),
            nn.Dropout(0.2),
            nn.Linear(48, 1),
        )

    def forward(self, Xn, batches, n, edge_feat, s_all, v_all):
        M = torch.relu(self.proj(Xn))
        logits = torch.zeros(
            len(s_all), device=Xn.device
        )  # R14: device-agnosticzne (CUDA w exp_r14)
        for _b, sb, vb, gidx in batches:
            if len(gidx) == 0:
                continue
            # klasyfikacja stanem sprzed aktualizacji bucketa
            e = torch.cat(
                [
                    M[s_all[gidx]],
                    M[v_all[gidx]],
                    M[s_all[gidx]] * M[v_all[gidx]],
                    edge_feat[gidx],
                ],
                dim=1,
            )
            logits = logits.clone()
            logits[gidx] = self.clf(e).squeeze(1)
            # aktualizacja pamieci odbiorcow z nadawcow (ruch, bez etykiet)
            msg = torch.relu(self.msg(M[sb]))
            agg = torch.zeros(n, msg.shape[1], device=M.device).index_add_(0, vb, msg)
            cnt = (
                torch.zeros(n, device=M.device)
                .index_add_(0, vb, torch.ones(len(vb), device=M.device))
                .clamp(min=1)
                .unsqueeze(1)
            )
            agg = agg / cnt
            rec = torch.unique(vb)
            M = M.clone()
            M[rec] = self.upd(agg[rec], M[rec])
        return logits


def _norm_adj(nbr, idx, n):
    A = torch.eye(n)
    for u, nbs in nbr.items():
        for w in nbs:
            if u in idx and w in idx:
                A[idx[u], idx[w]] = 1.0
    d = A.sum(1, keepdim=True).clamp(min=1.0)
    return A / d


def _node_features(events, nbr, idx, n, recv_by_bucket, sent_by_bucket, tr=None):
    """Cechy wezla agregowane ze strumienia: laczny in/out + stopien grafu.

    LEAK-AWARE (fix po recenzji): gdy podano maske tr, stopnie strumieniowe liczone
    wylacznie ze zdarzen TRENINGOWYCH (poprzednio caly strumien — w tym zbior testowy
    i przyszle zdarzenia)."""
    X = torch.zeros(n, 3)
    stream = events if tr is None else [e for e, k in zip(events, tr) if k]
    indeg, outdeg = {}, {}
    for s, v, _b, _y in stream:
        outdeg[s] = outdeg.get(s, 0) + 1
        indeg[v] = indeg.get(v, 0) + 1
    for t, i in idx.items():
        X[i, 0] = len(nbr.get(t, ()))
        X[i, 1] = indeg.get(t, 0)
        X[i, 2] = outdeg.get(t, 0)
    X = torch.log1p(X)
    return (X - X.mean(0, keepdim=True)) / X.std(0, keepdim=True).clamp(min=1e-6)


def _event_batches_local(events, idx, chunk=64):
    """Mini-batche zdarzen w porzadku (kubelek, pozycja na liscie). Batch nie przekracza
    granicy kubełka; zdarzenia w batchu sa wspolczesne (nie widza sie) — przyczynowosc
    zdarzeniowa zamiast kubełkowej (fix po recenzji wewnetrznej; jak cascadebench.models)."""
    by_b = {}
    for i, e in enumerate(events):
        by_b.setdefault(e[2], []).append(i)
    out = []
    for b in sorted(by_b):
        g = by_b[b]
        for c in range(0, len(g), chunk):
            part = g[c : c + chunk]
            sb = torch.tensor([idx[events[i][0]] for i in part])
            vb = torch.tensor([idx[events[i][1]] for i in part])
            out.append((b, sb, vb, part))
    return out


def run_seed(seed):
    if SPLIT in ("cascade", "joint"):  # R19-C/R20: identyfikatory kaskad
        twins, nbr, events, _cids = _simulate(seed, return_cids=True)
    else:
        twins, nbr, events = _simulate(seed)
        _cids = None
    recv_b, sent_b = _index_traffic(events)
    # R9-A-E1: dwie wersje cech — rytm ESTYMOWANY (glowny) i z WYROCZNI (kontrola)
    X1, Xc, y = _features(events, nbr, recv_b, sent_b, seed, rhythm_mode="est")
    X1o, Xco_, _y = _features(events, nbr, recv_b, sent_b, seed, rhythm_mode="oracle")
    idx = {t: i for i, t in enumerate(twins)}
    n = len(twins)

    # R11-A1: podzial jak dotychczas (po ofiarach / organizacjach), ale przy
    # WEEKS>1 zarowno tr, jak i te ograniczone do tygodnia ataku; tygodnie 1-2
    # zostaja w strumieniu jako HISTORIA dla cech (rytm, liczniki, kontekst,
    # pamiec GNN), nie jako przyklady.
    tr, te = split_events(
        events,
        seed,
        split=SPLIT,
        weeks=WEEKS,
        t_week=T_BUCKETS,
        twins=twins,
        org_map=(_org_map() if SPLIT == "org" else None),
        cids=_cids,
    )
    hist = history_mask(events, weeks=WEEKS, t_week=T_BUCKETS)
    # R11-A1: audit NaN rytmu estymowanego w tygodniu ataku (osobno klasy)
    est = estimated_rhythm(events)
    att_wk = (
        np.array([e[2] // T_BUCKETS == WEEKS - 1 for e in events])
        if WEEKS > 1
        else np.ones(len(events), bool)
    )
    nan_att = float(
        np.mean(
            [est[i] != est[i] for i in range(len(events)) if att_wk[i] and y[i] == 1]
        )
        or 0.0
    )
    _nan_b = [est[i] != est[i] for i in range(len(events)) if att_wk[i] and y[i] == 0]
    nan_ben = float(np.mean(_nan_b)) if _nan_b else 0.0

    out = {}
    # R11-A1: kontrola time_only — LightGBM na samym bezwzglednym numerze
    # kubełka (jawnie pokazuje, ile struktury czasu siedzi w podziale)
    Xt = np.array([[float(e[2])] for e in events], dtype=np.float32)
    ct = LGBMClassifier(n_jobs=1, random_state=42, n_estimators=200, verbose=-1).fit(
        Xt[tr], y[tr]
    )
    st = ct.predict_proba(Xt[te])[:, 1]
    out["time_only"] = (roc_auc_score(y[te], st), _recall_at_fpr(y[te], st))
    # R11-A4: sam bit rytmu (est z NaN dla LGBM; oracle) — dla Tab. 3/bramki
    Xro = np.array(
        [
            [(1.0 - est[i]) if est[i] == est[i] else float("nan")]
            for i in range(len(events))
        ],
        dtype=np.float32,
    )
    Xro_o = np.array(
        [
            [
                0.0
                if (
                    is_consistent_abs(s, b, T_BUCKETS, seed)
                    if WEEKS > 1
                    else is_consistent(s, b, seed)
                )
                else 1.0
            ]
            for s, _v, b, _l in events
        ],
        dtype=np.float32,
    )
    for tag, X in (("rhythm_only", Xro), ("rhythm_only_oracle", Xro_o)):
        cro = LGBMClassifier(
            n_jobs=1, random_state=42, n_estimators=200, verbose=-1
        ).fit(X[tr], y[tr])
        sro = cro.predict_proba(X[te])[:, 1]
        out[tag] = (roc_auc_score(y[te], sro), _recall_at_fpr(y[te], sro))
    # R11-A4: warianty bez bitu rytmu (kolumna 1) — teza T1 (sygnal
    # odbiorczy) musi byc widoczna bez bitu rytmu, ktory po R11-A2/A3 stal
    # sie silnym sygnalem sam w sobie
    X1_nr = np.delete(X1, 1, axis=1)
    Xc_nr = np.delete(Xc, 1, axis=1)
    # 1-hop tabelaryczny (est = glowny; oracle = kontrola)
    for tag, X in (
        ("tab_1hop", X1),
        ("tab_1hop_oracle", X1o),
        ("tab_1hop_norhythm", X1_nr),
    ):
        c1 = LGBMClassifier(
            n_jobs=1, random_state=42, n_estimators=200, verbose=-1
        ).fit(X[tr], y[tr])
        s1 = c1.predict_proba(X[te])[:, 1]
        out[tag] = (roc_auc_score(y[te], s1), _recall_at_fpr(y[te], s1))
    # kontekst-sasiedztwa tabelaryczny
    for tag, X in (
        ("tab_ctx", Xc),
        ("tab_ctx_oracle", Xco_),
        ("tab_ctx_norhythm", Xc_nr),
    ):
        cc = LGBMClassifier(
            n_jobs=1, random_state=42, n_estimators=200, verbose=-1
        ).fit(X[tr], y[tr])
        sc = cc.predict_proba(X[te])[:, 1]
        out[tag] = (roc_auc_score(y[te], sc), _recall_at_fpr(y[te], sc))
    # A3 (recenzja wewnetrzna r2): detektor wolumetryczny COMPA w tym samym
    # przebiegu (przyczynowosc zdarzeniowa) — dla tabeli hierarchii detektorow
    from exp_cascade_sweep import _compa_features as _cf

    Xco = _cf(events)
    cv = LGBMClassifier(n_jobs=1, random_state=42, n_estimators=200, verbose=-1).fit(
        Xco[tr], y[tr]
    )
    sv = cv.predict_proba(Xco[te])[:, 1]
    out["compa"] = (roc_auc_score(y[te], sv), _recall_at_fpr(y[te], sv))
    # R11-A1: stopnie strumieniowe z tygodni historii + treningowych (BEZ
    # zbioru testowego — stary fix leak-aware zostaje)
    Xn = _node_features(events, nbr, idx, n, recv_b, sent_b, tr=tr | hist)
    s_idx = torch.tensor([idx[e[0]] for e in events])
    v_idx = torch.tensor([idx[e[1]] for e in events])
    # R9-A-E1: torch nie toleruje NaN w cechach krawedzi — rytm estymowany z brakiem
    # historii imputowany na 0.5 (neutralnie, jako odrębna kategoria; LGBM dostaje NaN)
    X1_t = np.array(X1, np.float32)
    X1_t[:, 1] = np.nan_to_num(X1_t[:, 1], nan=0.5)
    ef = torch.tensor(
        X1_t, dtype=torch.float32
    )  # cechy krawedzi = 1-hop (bez kontekstu recznego)
    efo = torch.tensor(X1o, dtype=torch.float32)  # kontrola: rytm z wyroczni
    ef_nr = torch.tensor(  # R11-A4: bez bitu rytmu (teza T1 bez rytmu)
        np.delete(X1_t, 1, axis=1), dtype=torch.float32
    )
    yt = torch.tensor(y)
    tr_t = torch.tensor(tr)
    te_t = torch.tensor(te)
    lossf = nn.BCEWithLogitsLoss()
    # statyczny GNN tylko przy malej skali (gesta macierz A) -- przy SCALE_N pomijany
    if SCALE_N is None:
        for tag, _ef in (("gnn_static", ef), ("gnn_static_oracle", efo)):
            A = _norm_adj(nbr, idx, n)
            model = CascadeGNN(Xn.shape[1], X1.shape[1])
            opt = torch.optim.Adam(model.parameters(), lr=0.01, weight_decay=5e-4)
            for _ in range(EPOCHS):
                model.train()
                opt.zero_grad()
                loss = lossf(model(A, Xn, s_idx, v_idx, _ef)[tr_t], yt[tr_t])
                loss.backward()
                opt.step()
            model.eval()
            with torch.no_grad():
                sg = torch.sigmoid(model(A, Xn, s_idx, v_idx, _ef))[te_t].numpy()
            out[tag] = (roc_auc_score(y[te], sg), _recall_at_fpr(y[te], sg))

    # --- Temporalny GNN: pamiec aktualizowana per mini-batch zdarzen w porzadku
    #     czasowym (kubelek, pozycja na liscie) — przyczynowosc zdarzeniowa ---
    def _train_tgn(_ef, _batches, epochs):
        # R11-A4: edge_dim z cech faktycznie uzywanych (norhythm ma o 1 mniej)
        tmodel = TemporalGNN(Xn.shape[1], _ef.shape[1])
        topt = torch.optim.Adam(tmodel.parameters(), lr=0.01, weight_decay=5e-4)
        for _ in range(epochs):
            tmodel.train()
            topt.zero_grad()
            logit = tmodel(Xn, _batches, n, _ef, s_idx, v_idx)
            loss = lossf(logit[tr_t], yt[tr_t])
            loss.backward()
            topt.step()
        tmodel.eval()
        with torch.no_grad():
            return torch.sigmoid(tmodel(Xn, _batches, n, _ef, s_idx, v_idx))[
                te_t
            ].numpy()

    batches = _event_batches_local(events, idx)
    st = _train_tgn(ef, batches, TGN_EPOCHS)
    out["gnn_temporal"] = (roc_auc_score(y[te], st), _recall_at_fpr(y[te], st))
    sto = _train_tgn(efo, batches, TGN_EPOCHS)
    out["gnn_temporal_oracle"] = (roc_auc_score(y[te], sto), _recall_at_fpr(y[te], sto))
    snr = _train_tgn(ef_nr, batches, TGN_EPOCHS)
    out["gnn_temporal_norhythm"] = (
        roc_auc_score(y[te], snr),
        _recall_at_fpr(y[te], snr),
    )

    if (
        SCALE_N is not None
    ):  # przy skali: kontrola shuffle pominieta (udowodniona przy N=150)
        n_att = int(y[att_wk].sum())
        n_tot = int(att_wk.sum())
        return out, n_att, n_tot, nan_att, nan_ben

    # --- KONTROLA PRZYCZYNOWA: przetasowany czas (te same zdarzenia/cechy, losowa kolejnosc
    # bucketow) niszczy strukture kaskady -> przewaga temporalnego GNN musi zniknac ---
    # R11-A1: przy WEEKS>1 tasujemy SLOTY w obrebie tygodnia ataku (zdarzenia
    # historii bez zmian) — pelne tasowanie absolutne wywaloby zdarzenia poza
    # tydzien oceny i zmienilo sklad tr/te.
    rngs = np.random.default_rng(1000 + seed)
    if WEEKS > 1:
        wk0 = (WEEKS - 1) * T_BUCKETS
        ev_shuf = [
            (
                events[i][0],
                events[i][1],
                wk0 + int(rngs.integers(0, T_BUCKETS))
                if events[i][2] >= wk0
                else events[i][2],
                events[i][3],
            )
            for i in range(len(events))
        ]
    else:
        shuf_b = rngs.integers(0, T_BUCKETS, size=len(events))
        ev_shuf = [
            (events[i][0], events[i][1], int(shuf_b[i]), events[i][3])
            for i in range(len(events))
        ]
    pb_shuf = _event_batches_local(ev_shuf, idx)
    ss = _train_tgn(ef, pb_shuf, 120)
    out["gnn_temporal_shuf"] = (roc_auc_score(y[te], ss), _recall_at_fpr(y[te], ss))
    sso = _train_tgn(efo, pb_shuf, 120)
    out["gnn_temporal_shuf_oracle"] = (
        roc_auc_score(y[te], sso),
        _recall_at_fpr(y[te], sso),
    )

    n_att = int(y[att_wk].sum())
    n_tot = int(att_wk.sum())
    return out, n_att, n_tot, nan_att, nan_ben


def main():
    agg = {}
    perseed = []
    nan_rows = []
    seeds = SEEDS[:3] if (SCALE_N and not R18_EPOCHS) else SEEDS
    # R9-A-E1: test etykietowo-sleposci rytmu estymowanego — macierz cech
    # (kolumna rytmu) identyczna po permutacji etykiet zdarzen
    inv_ok = []
    for seed in seeds:
        twins, nbr = _contact_graph()
        _, _, events = _simulate(seed)
        inv_ok.append(permutation_invariance(events))
        line_pre = (
            f"  [rhythm-invariance] seed={seed}: {'PASS' if inv_ok[-1] else 'FAIL'}"
        )
        print(line_pre, flush=True)
    inv_out = RESULTS / ("exp_cascade_rhythm_invariance.csv")
    tag0 = f"_scale{SCALE_N}" if SCALE_N else ""
    tag0 += "_org" if SPLIT == "org" else ""
    tag0 += "_r19cascade" if SPLIT == "cascade" else ""
    tag0 += "_r20joint" if SPLIT == "joint" else ""
    tag0 += f"_weeks{WEEKS}" if WEEKS > 1 else ""
    tag0 += R18_TAG
    if tag0:
        inv_out = RESULTS / f"exp_cascade{tag0}_rhythm_invariance.csv"
    with inv_out.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["seed", "label_permutation_invariance"])
        for seed, ok in zip(seeds, inv_ok):
            w.writerow([seed, int(ok)])
    print(f"[rhythm-invariance] {sum(inv_ok)}/{len(inv_ok)} PASS -> {inv_out}")
    for seed in seeds:
        res, na, nt, nan_a, nan_b = run_seed(seed)
        nan_rows.append([seed, round(nan_a, 4), round(nan_b, 4)])
        for k, (a, r) in res.items():
            agg.setdefault(k, {"auc": [], "r1": []})
            agg[k]["auc"].append(a)
            agg[k]["r1"].append(r)
            perseed.append([seed, k, round(a, 4), round(r, 4)])
        line = " | ".join(f"{k} auc={v[0]:.3f} r1={v[1]:.3f}" for k, v in res.items())
        print(f"  seed={seed} (ataki {na}/{nt}): {line}", flush=True)
    tag = f"_scale{SCALE_N}" if SCALE_N else ""
    tag += "_org" if SPLIT == "org" else ""
    tag += "_r19cascade" if SPLIT == "cascade" else ""
    tag += "_r20joint" if SPLIT == "joint" else ""
    tag += f"_weeks{WEEKS}" if WEEKS > 1 else ""
    tag += R18_TAG
    out = RESULTS / f"exp_cascade{tag}.csv" if tag else RESULTS / "exp_cascade.csv"
    with out.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["model", "auc", "recall_fpr1", "n_seeds"])
        for k, v in agg.items():
            w.writerow(
                [
                    k,
                    round(float(np.mean(v["auc"])), 4),
                    round(float(np.mean(v["r1"])), 4),
                    len(v["auc"]),
                ]
            )
    print(f"\n[cascade] zapisano {out}")
    tag_ps = f"_scale{SCALE_N}" if SCALE_N else ""
    tag_ps += "_org" if SPLIT == "org" else ""
    tag_ps += "_r19cascade" if SPLIT == "cascade" else ""
    tag_ps += "_r20joint" if SPLIT == "joint" else ""
    tag_ps += f"_weeks{WEEKS}" if WEEKS > 1 else ""
    tag_ps += R18_TAG
    out_ps = RESULTS / f"exp_cascade{tag_ps}_perseed.csv"
    with out_ps.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["seed", "model", "auc", "recall_fpr1"])
        w.writerows(perseed)
    print(f"[cascade-perseed] -> {out_ps}")
    # R11-A1: audit NaN rytmu estymowanego w tygodniu ataku (osobno klasy)
    out_nan = RESULTS / f"exp_cascade{tag_ps}_rhythm_nan.csv"
    with out_nan.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(
            ["seed", "nan_rhythm_attacks_attackweek", "nan_rhythm_benign_attackweek"]
        )
        w.writerows(nan_rows)
    print(f"[cascade-rhythm-nan] -> {out_nan}")
    for k in [
        "time_only",
        "rhythm_only",
        "rhythm_only_oracle",
        "tab_1hop",
        "tab_1hop_oracle",
        "tab_1hop_norhythm",
        "tab_ctx",
        "tab_ctx_oracle",
        "tab_ctx_norhythm",
        "compa",
        "gnn_static",
        "gnn_static_oracle",
        "gnn_temporal",
        "gnn_temporal_oracle",
        "gnn_temporal_norhythm",
        "gnn_temporal_shuf",
        "gnn_temporal_shuf_oracle",
    ]:
        if k in agg:
            print(
                f"  {k}: AUC={np.mean(agg[k]['auc']):.3f}  Recall@FPR1%={np.mean(agg[k]['r1']):.3f}"
            )


if __name__ == "__main__":
    main()
