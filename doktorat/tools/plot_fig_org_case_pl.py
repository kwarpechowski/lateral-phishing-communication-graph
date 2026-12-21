# -*- coding: utf-8 -*-
"""Rys. 4.1 i 5.1 (rozprawa): organizacja studyjna — wersja PL.

Polska kopia code/analysis/plot_org_case.py (ta sama geometria i dane:
twin_self.csv + graph.build_layers), etykiety PL, bez tytułu w grafice
(wnioski w podpisie LaTeX). Dwa warianty:
  cascade — przejęte konto s0, kaskada hop 1 (czerwoną) i hop 2 przez
            krawędź partnerską (pomarańczową) — fig 4.1;
  inv1    — impersonacja zewnętrzna (C=0) i legalny nowy nadawca (OSINT)
            — fig 5.1.
Zrodlo danych: code/results/twin_self.csv, graph/build_layers.py."""

from __future__ import annotations

import csv
import math
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parent.parent.parent  # artykuly_bogdan
CODE = ROOT / "code"
sys.path.insert(0, str(CODE))
RESULTS = CODE / "results"
FIG = Path(__file__).resolve().parent.parent / "figures"

from graph.build_layers import build_layers  # noqa: E402

plt.rcParams.update(
    {
        "font.size": 9,
        "font.family": "DejaVu Sans",
        "figure.dpi": 150,
        "savefig.bbox": "tight",
        "pdf.fonttype": 42,
        "ps.fonttype": 42,
    }
)

ROLE_PL = {
    "Managing Director": "dyrektor zarządzający",
    "Senior Manager": "starszy menedżer",
    "Specialist": "specjalista",
    "Analyst": "analityk",
}


def _self_rows():
    with (RESULTS / "twin_self.csv").open(encoding="utf-8") as f:
        return list(csv.DictReader(f))


def _draw(mode):
    rows = _self_rows()
    by_twin = {r["twin_id"]: r for r in rows}
    layers = build_layers()
    contact = [tuple(e) for e in layers["contact"]]

    firms = sorted({r["org"] for r in rows})
    nf = len(firms)
    R = 1.0
    firm_pos = {
        f: (
            R * math.cos(2 * math.pi * i / nf - math.pi / 2),
            R * math.sin(2 * math.pi * i / nf - math.pi / 2),
        )
        for i, f in enumerate(firms)
    }
    members = {f: [] for f in firms}
    for r in rows:
        members[r["org"]].append(r["twin_id"])
    pos = {}
    for f, ts in members.items():
        cx, cy = firm_pos[f]
        for k, t in enumerate(sorted(ts)):
            ang = 2 * math.pi * k / len(ts) + (hash(f) % 7)
            pos[t] = (cx + 0.13 * math.cos(ang), cy + 0.13 * math.sin(ang))

    def firm_of(t):
        return by_twin[t]["org"]

    fig, ax = plt.subplots(figsize=(7.0, 6.3))
    intra, inter = [], []
    for a, b in contact:
        (intra if firm_of(a) == firm_of(b) else inter).append((a, b))
    for a, b in intra:
        ax.plot(
            [pos[a][0], pos[b][0]],
            [pos[a][1], pos[b][1]],
            c="#bbbbbb",
            lw=0.6,
            zorder=1,
        )
    for a, b in inter:
        ax.plot(
            [pos[a][0], pos[b][0]],
            [pos[a][1], pos[b][1]],
            c="#777777",
            lw=0.9,
            zorder=2,
        )

    role_color = {
        "Managing Director": "#d62728",
        "Senior Manager": "#ff7f0e",
        "Specialist": "#1f77b4",
        "Analyst": "#2ca02c",
    }
    for r in rows:
        t = r["twin_id"]
        ax.scatter(
            *pos[t],
            s=42,
            c=role_color.get(r["role"], "#7f7f7f"),
            edgecolors="white",
            linewidths=0.4,
            zorder=3,
        )

    left = sorted(
        (f for f in firm_pos if firm_pos[f][0] < 0), key=lambda f: firm_pos[f][1]
    )
    right = sorted(
        (f for f in firm_pos if firm_pos[f][0] >= 0), key=lambda f: firm_pos[f][1]
    )

    def _place_column(firms, x, ha):
        n = len(firms)
        for i, f in enumerate(firms):
            y = -1.55 + 3.10 * (i / max(1, n - 1)) if n > 1 else 0.0
            cx, cy = firm_pos[f]
            ax.plot(
                [cx * 1.12, x - (0.06 if ha == "right" else -0.06), x],
                [cy, y, y],
                c="#aaaaaa",
                lw=0.6,
                zorder=1,
            )
            ax.text(
                x,
                y,
                f,
                ha=ha,
                va="center",
                fontsize=9,
                fontweight="bold",
                color="#333333",
                zorder=4,
            )

    _place_column(left, -1.62, "right")
    _place_column(right, 1.62, "left")

    twins = sorted(by_twin)
    victim = twins[len(twins) // 2]
    contact_set = {tuple(sorted((a, b))) for a, b in contact}
    osint_names = ["osint_conference", "osint_skill", "osint_event"]
    osint_nbr = {}
    for L in osint_names:
        for e in layers.get(L, []):
            osint_nbr.setdefault(e[0], set()).add(e[1])
            osint_nbr.setdefault(e[1], set()).add(e[0])
    v_contacts = {b for a, b in contact if a == victim} | {
        a for a, b in contact if b == victim
    }
    v_osint = set(osint_nbr.get(victim, set())) - v_contacts - {victim}

    def arrow(s, d, color, label, frac=0.5, dy=0.0, lw=2.0):
        if s not in pos or d not in pos:
            return
        ax.annotate(
            "",
            xy=pos[d],
            xytext=pos[s],
            arrowprops=dict(arrowstyle="-|>", color=color, lw=lw, shrinkA=6, shrinkB=6),
            zorder=5,
        )
        mx = pos[s][0] + frac * (pos[d][0] - pos[s][0])
        my = pos[s][1] + frac * (pos[d][1] - pos[s][1]) + dy
        ax.text(
            mx,
            my,
            label,
            fontsize=8.5,
            color=color,
            ha="center",
            fontweight="bold",
            zorder=6,
            bbox=dict(boxstyle="round,pad=0.2", fc="white", ec="none", alpha=0.85),
        )

    leg = [
        plt.Line2D(
            [],
            [],
            marker="o",
            ls="",
            color=role_color[r],
            label=ROLE_PL[r],
            markersize=6,
        )
        for r in ("Managing Director", "Senior Manager", "Specialist", "Analyst")
    ]

    if mode == "cascade":
        # przejęte konto s0: hop 1 w firmie (czerwony), hop 2 przez
        # krawędź partnerską (pomarańczowy)
        ax.scatter(*pos[victim], marker="*", s=340, c="#000000", zorder=4)
        ax.text(
            pos[victim][0] + 0.03,
            pos[victim][1] + 0.03,
            "$s_0$",
            fontsize=10,
            fontweight="bold",
            zorder=7,
        )
        same_firm = sorted(c for c in v_contacts if firm_of(c) == firm_of(victim))
        hop1 = same_firm[0] if same_firm else sorted(v_contacts)[0]
        arrow(victim, hop1, "#d62728", "kaskada: krok 1", frac=0.45, dy=0.12)
        hop2_cands = sorted(
            b for a, b in contact if a == hop1 and firm_of(b) != firm_of(hop1)
        ) + sorted(a for a, b in contact if b == hop1 and firm_of(a) != firm_of(hop1))
        hop2 = hop2_cands[0] if hop2_cands else None
        if hop2:
            arrow(hop1, hop2, "#ff7f0e", "krok 2 (firma partnerska)", frac=0.5, dy=0.12)
        leg += [
            plt.Line2D(
                [], [], color="#777777", lw=1.4, label="kontakt (między firmami)"
            ),
            plt.Line2D([], [], color="#bbbbbb", lw=1.0, label="kontakt (w firmie)"),
            plt.Line2D([], [], color="#d62728", lw=2.0, label="kaskada: krok 1"),
            plt.Line2D(
                [], [], color="#ff7f0e", lw=2.0, label="kaskada: hop 2 (partnerska)"
            ),
        ]
        out = FIG / "fig_org_case_study_cascade.pdf"
    else:
        imp = next(
            (
                t
                for t in twins
                if t != victim
                and t not in v_contacts
                and t not in osint_nbr.get(victim, set())
            ),
            None,
        )
        newok = sorted(v_osint)[0] if v_osint else None
        if imp:
            arrow(
                imp,
                victim,
                "#d62728",
                "impersonacja zewnętrzna ($C{=}0$)",
                frac=0.22,
                dy=0.14,
            )
        if newok:
            arrow(
                newok,
                victim,
                "#1f77b4",
                "legalny nowy nadawca (OSINT)",
                frac=0.72,
                dy=-0.14,
            )
        leg += [
            plt.Line2D(
                [], [], color="#777777", lw=1.4, label="kontakt (między firmami)"
            ),
            plt.Line2D([], [], color="#bbbbbb", lw=1.0, label="kontakt (w firmie)"),
            plt.Line2D(
                [],
                [],
                color="#d62728",
                lw=2.0,
                label="impersonacja zewnętrzna ($C{=}0$)",
            ),
            plt.Line2D(
                [], [], color="#1f77b4", lw=2.0, label="legalny nowy nadawca (OSINT)"
            ),
        ]
        out = FIG / "fig_org_case_study_inv1.pdf"

    ax.legend(
        handles=leg,
        loc="upper center",
        bbox_to_anchor=(0.5, -0.01),
        ncol=3,
        fontsize=8.5,
        framealpha=0.95,
        borderaxespad=0.2,
        columnspacing=1.4,
        handletextpad=0.6,
    )
    ax.set_xlim(-1.85, 1.85)
    ax.set_ylim(-1.85, 1.85)
    ax.set_aspect("equal")
    ax.axis("off")
    fig.tight_layout()
    FIG.mkdir(parents=True, exist_ok=True)
    fig.savefig(out)
    plt.close(fig)
    print(f"[fig] {out}")


def main():
    _draw("cascade")
    _draw("inv1")


if __name__ == "__main__":
    main()
