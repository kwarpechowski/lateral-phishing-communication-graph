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

    # etykiety firm — BJ3/R5: promieniście na zewnątrz pierścienia (obrót wg
    # kata), na przemian w dwoch promieniach, ze nazwy sasiednich firm sie
    # nie nakladaja (poprzednio kolidowaly Lex Harbor / Ironclad / Zephyr /
    # Arcadia przy poziomym ukladowaniu)
    firm_list = sorted(
        firm_pos, key=lambda f: math.atan2(firm_pos[f][1], firm_pos[f][0])
    )
    for k, f in enumerate(firm_list):
        cx, cy = firm_pos[f]
        theta = math.degrees(math.atan2(cy, cx))
        r = 1.17 if k % 2 == 0 else 1.30
        rot = theta
        if 90 < theta <= 270:
            rot = theta + 180  # czytelny kierunek (nie do gory nogami)
            ha = "right"
        else:
            ha = "left"
        if abs(theta) in (90, 270) or abs(abs(theta) - 90) < 1e-6:
            ha = "center"
        ax.text(
            r * cx / math.hypot(cx, cy),
            r * cy / math.hypot(cx, cy),
            f,
            ha=ha,
            va="center",
            fontsize=9,
            fontweight="bold",
            color="#333333",
            rotation=rot,
            rotation_mode="anchor",
            zorder=4,
        )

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

    def arrow(s, d, color, label, dy=0.0):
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
        mx = (pos[s][0] + pos[d][0]) / 2
        my = (pos[s][1] + pos[d][1]) / 2 + dy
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
        arrow(imp, victim, "#d62728", "external impersonation ($C{=}0$)", 0.06)
    if newok:
        arrow(newok, victim, "#1f77b4", "legitimate new sender (OSINT)", -0.06)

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
    ax.legend(
        handles=leg,
        loc="lower left",
        bbox_to_anchor=(0.0, 0.0),
        fontsize=8.5,
        framealpha=0.95,
        borderaxespad=0.4,
    )

    ax.set_xlim(-1.55, 1.55)
    ax.set_ylim(-1.55, 1.55)
    ax.set_aspect("equal")
    ax.axis("off")
    fig.tight_layout()
    FIG.mkdir(parents=True, exist_ok=True)
    fig.savefig(FIG / "fig_org_case_study_inv1.pdf")
    print(f"[viz] -> {FIG / 'fig_org_case_study_inv1.pdf'}")


if __name__ == "__main__":
    main()
