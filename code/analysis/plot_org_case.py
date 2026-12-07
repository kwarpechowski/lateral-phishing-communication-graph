# -*- coding: utf-8 -*-
"""BJ1/R4: regeneracja fig_org_case_study_inv1.pdf (Fig. 1).
- firmy na pierscieniu partnerstw, czlonkowie w klastrach przy firmie
- krawedzie kontaktow (szare), 38 miedzyfirmowych wyroznione
- dwa przypadki z podpisu: impersonacja zewnetrzna (C=0, czerwona strzalka)
  i legalny nowy nadawca przez wspolna warstwe OSINT (niebieska strzalka)
- BEZ tytulu wewnatrz grafiki (tytul/wnioski tylko w podpisie w LaTeX)
- fonty >= 8pt w szerokosci lamu
"""

from __future__ import annotations

import csv
import math
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

CODE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(CODE))
RESULTS = CODE / "results"
FIG = CODE.parent / "paper" / "figures"

from graph.build_layers import build_layers  # noqa: E402

plt.rcParams.update({"font.size": 9, "font.family": "DejaVu Sans"})


def _self_rows():
    with (RESULTS / "twin_self.csv").open(encoding="utf-8") as f:
        return list(csv.DictReader(f))


def main():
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

    # czlonkowie wokol srodka firmy (promien 0.13)
    members = {f: [] for f in firms}
    for r in rows:
        members[r["org"]].append(r["twin_id"])
    pos = {}
    for f, ts in members.items():
        cx, cy = firm_pos[f]
        for k, t in enumerate(sorted(ts)):
            ang = 2 * math.pi * k / len(ts) + (hash(f) % 7)
            pos[t] = (cx + 0.13 * math.cos(ang), cy + 0.13 * math.sin(ang))

    # firmy -> firmy (do etykiet); zakladamy pole c1 firmy w twin_self
    def firm_of(t):
        return by_twin[t]["org"]

    fig, ax = plt.subplots(figsize=(7.0, 6.3))
    # krawedzie kontaktow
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

    # wezly kolorowane seniority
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

    # etykiety firm — BJ4/A1: poziome etykiety w dwoch kolumnach na bokach
    # (lewa polowa -> kolumna lewa, prawa -> prawa), rowno rozlozone w pionie
    # i polaczone cienkimi liniami wiodacymi; deterministycznie bez kolizji
    # (obrocone promieniowo bbox-y dlugich nazw na 19-stopniowych sasiadach
    # nachodzily na siebie niezaleznie od promienia).
    left = sorted(
        (f for f in firm_pos if firm_pos[f][0] < 0),
        key=lambda f: firm_pos[f][1],
    )
    right = sorted(
        (f for f in firm_pos if firm_pos[f][0] >= 0),
        key=lambda f: firm_pos[f][1],
    )
    firm_texts = {}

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
            t = ax.text(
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
            firm_texts[f] = t

    _place_column(left, -1.62, "right")
    _place_column(right, 1.62, "left")

    # BJ4/A1: rozpychanie uruchamiane PO tight_layout (axes dopiero wtedy ma
    # finalny rozmiar; bbox-e mierzone wczesniej nie odpowiadaly PDF-owi)

    # dwa przypadki z podpisu: wybierz ofiare, impersonatora (C=0) i legalnego nowego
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

    def arrow(s, d, color, label, frac=0.5, dy=0.0):
        """BJ4/A1: etykieta przy 'frac' dugosci strzalki (rozsuniecie etykiet
        dwoch wyroznionych krawedzi, zamiast obu w srodku)."""
        if s not in pos or d not in pos:
            return
        ax.annotate(
            "",
            xy=pos[d],
            xytext=pos[s],
            arrowprops=dict(
                arrowstyle="-|>", color=color, lw=2.0, shrinkA=6, shrinkB=6
            ),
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

    if imp:
        arrow(
            imp,
            victim,
            "#d62728",
            "external impersonation ($C{=}0$)",
            frac=0.22,
            dy=0.14,
        )
    if newok:
        arrow(
            newok,
            victim,
            "#1f77b4",
            "legitimate new sender (OSINT)",
            frac=0.72,
            dy=-0.14,
        )

    leg = [
        plt.Line2D(
            [], [], marker="o", ls="", color=role_color[r], label=r, markersize=6
        )
        for r in ("Managing Director", "Senior Manager", "Specialist", "Analyst")
    ] + [
        plt.Line2D([], [], color="#777777", lw=1.4, label="contact (between firms)"),
        plt.Line2D([], [], color="#bbbbbb", lw=1.0, label="contact (within firm)"),
        plt.Line2D(
            [], [], color="#d62728", lw=2.0, label="external impersonation ($C{=}0$)"
        ),
        plt.Line2D(
            [], [], color="#1f77b4", lw=2.0, label="legitimate new sender (OSINT)"
        ),
    ]
    # BJ4/A1: legenda POD rysunkiem, poza pierscieniem — nic nie zaslania wezlow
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
    fig.savefig(FIG / "fig_org_case_study_inv1.pdf", bbox_inches="tight")
    fig.savefig(FIG / "fig_org_case_study_inv1.png", dpi=200, bbox_inches="tight")

    # BJ4/A1: geometryczna kontrola kolizji (renderer bounding boxes): zaden
    # tekst nie nachodzi na inny tekst ani na legende
    fig.canvas.draw()
    renderer = fig.canvas.get_renderer()
    boxes = [
        (t.get_text(), t.get_window_extent(renderer))
        for t in ax.texts
        if t.get_text().strip()
    ]
    leg_box = ax.get_legend().get_window_extent(renderer)
    clashes = []
    for i in range(len(boxes)):
        for j in range(i + 1, len(boxes)):
            if boxes[i][1].overlaps(boxes[j][1]):
                clashes.append((boxes[i][0][:28], boxes[j][0][:28]))
    for t, b in boxes:
        if b.overlaps(leg_box):
            clashes.append((t[:28], "LEGEND"))
    if clashes:
        print(f"[viz] WARNING: kolizje etykiet: {clashes}")
    else:
        print("[viz] kolizje etykiet: brak (kontrola bbox)")
    print(f"[viz] -> {FIG / 'fig_org_case_study_inv1.pdf'}")


if __name__ == "__main__":
    main()
