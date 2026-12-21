"""Polskie wersje rysunków pracy E użytych w rozdziale 7 rozprawy (e_fig4--e_fig9).

Uruchomienie z katalogu repozytorium:
    python doktorat/tools/plot_e_figs_pl.py
Wejście: wyłącznie pliki wyników pracy E (E-Journal/code/results/*.json|csv,
E-Journal/results/layer2_full.json) -- te same, z których rysują skrypty
E-Journal/code/{run_round2,fig5_h4b,bootstrap_bstar,run_round4,fig8_live_dose,fig9_round5}.py.
Wyjście: doktorat/figures/e_fig*_pl.pdf. Liczby nie są przeliczane ani przepisywane.
"""
import json
import math
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from matplotlib.ticker import FuncFormatter  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
RES = ROOT / "E-Journal" / "code" / "results"
OUT = ROOT / "doktorat" / "figures"
plt.rcParams.update({"font.size": 9, "axes.spines.top": False, "axes.spines.right": False})


def pl(v, nd=2):
    return f"{v:.{nd}f}".replace(".", ",")


def comma(ax, axes="xy"):
    def f(v, _):
        return f"{v:.3f}".rstrip("0").rstrip(".").replace(".", ",").replace("-", "−")

    for a in axes:
        (ax.xaxis if a == "x" else ax.yaxis).set_major_formatter(FuncFormatter(f))


def rho_lab(r):
    return r"$\rho=" + f"{r:g}".replace(".", "{,}") + "$"


def fig4():
    h3 = json.load(open(RES / "round2_summary.json", encoding="utf-8"))["h3"]
    modes = [("constant", "atak stały"),
             ("oneshot-g0.99", r"jednorazowy, $\gamma=0{,}99$"),
             ("oneshot-g0.97", r"jednorazowy, $\gamma=0{,}97$"),
             ("oneshot-g0.95", r"jednorazowy, $\gamma=0{,}95$")]
    colors = ["#b2182b", "#2166ac", "#67a9cf", "#d1e5f0"]
    rhos = sorted({h["rho"] for h in h3})
    fig, ax = plt.subplots(figsize=(6.2, 3.8))
    w = 0.2
    for i, ((m, lab), c) in enumerate(zip(modes, colors)):
        ys = [next(h["fixation_prob"] for h in h3 if h["rho"] == r and h["mode"] == m) for r in rhos]
        ax.bar([j + (i - 1.5) * w for j in range(len(rhos))], ys, w * 0.9, color=c,
               edgecolor="#333333", lw=0.5, label=lab)
    ax.set_xticks(range(len(rhos)))
    ax.set_xticklabels([rho_lab(r) for r in rhos])
    ax.set_ylabel("prawdopodobieństwo utrwalenia na końcu przebiegu")
    ax.set_title(r"Atak stały a jednorazowy (zanikający) przy $b=1{,}5\,\Delta$", fontsize=9)
    ax.legend(fontsize=7, frameon=False)
    comma(ax, "y")
    fig.tight_layout()
    fig.savefig(OUT / "e_fig4_attack_timing_pl.pdf")
    plt.close(fig)


def fig5():
    d = json.load(open(RES / "round3_summary.json", encoding="utf-8"))
    rhos = sorted({e["rho"] for e in d["h4b"]})
    fig, axes = plt.subplots(1, len(rhos), figsize=(12, 3.6), sharey=True)
    for ax, rho in zip(np.atleast_1d(axes), rhos):
        M = np.zeros((3, 4))
        for e in d["h4b"]:
            if e["rho"] != rho or e["m"] not in (1, 2, 3):
                continue
            for ki, k in enumerate([1, 2, 3, 4]):
                if f"k{k}_fixation" in e:
                    M[e["m"] - 1, ki] = e[f"k{k}_fixation"]
        ax.imshow(M, cmap="RdYlGn_r", vmin=0, vmax=1, aspect="auto")
        ax.set_xticks(range(4)); ax.set_xticklabels([1, 2, 3, 4])
        ax.set_yticks(range(3)); ax.set_yticklabels([1, 2, 3])
        ax.set_xlabel("liczba źródeł atakującego $k$")
        ax.set_title(rho_lab(rho))
        for mi in range(3):
            for ki in range(4):
                ax.text(ki, mi, pl(M[mi, ki]), ha="center", va="center", fontsize=8)
    np.atleast_1d(axes)[0].set_ylabel("korroboracja $m$")
    fig.suptitle("Prawdopodobieństwo utrwalenia (łącznie po siatce obciążeń) — "
                 r"bramka przesuwa minimalny koszt do $k \geq m$", fontsize=10)
    fig.tight_layout()
    fig.savefig(OUT / "e_fig5_h4b_corroboration_pl.pdf")
    plt.close(fig)


def fig6():
    b = json.load(open(RES / "round4_bootstrap.json", encoding="utf-8"))
    s = json.load(open(RES / "round4_summary.json", encoding="utf-8"))
    d_over_s = {e["landscape_seed"]: e["delta_over_sigma"] for e in s["per_landscape"]}
    ok = [e for e in b["per_landscape"] if e["condition"] == "nogate" and e["censored_frac"] < 0.5]
    xs, ys, lo, hi = [], [], [], []
    for e in ok:
        sig = e["delta"] / d_over_s[e["landscape_seed"]]
        xs.append(d_over_s[e["landscape_seed"]]); ys.append(e["bstar_point"] / sig)
        lo.append((e["bstar_point"] - e["bstar_lo"]) / sig); hi.append((e["bstar_hi"] - e["bstar_point"]) / sig)
    fig, ax = plt.subplots(figsize=(5.4, 4.4))
    ax.errorbar(xs, ys, yerr=[lo, hi], fmt="o", c="#1f77b4", capsize=3,
                label=r"zmierzone $b^{*}/\sigma$ (95% przedział bootstrapowy)")
    for e, x, y in zip(ok, xs, ys):
        off = {2.0: (8, -10), 3.0: (-38, 6), 4.0: (8, 2)}.get(e["rho"], (6, 4))
        ax.annotate(rho_lab(e["rho"]), (x, y), textcoords="offset points", xytext=off, fontsize=8)
    lim = [0, max(xs + ys) * 1.15]
    ax.plot(lim, lim, "--", c="gray", lw=1, label=r"teoria $b^{*}=\Delta$")
    ax.set_xlabel(r"$\Delta/\sigma$ (luka względem szumu)")
    ax.set_ylabel(r"$b^{*}/\sigma$ (zmierzony próg)")
    ax.legend(fontsize=8, frameon=False)
    comma(ax)
    fig.tight_layout()
    fig.savefig(OUT / "e_fig6_preflight_ci_pl.pdf")
    plt.close(fig)


def fig7():
    pl_ = json.load(open(RES / "round4_summary.json", encoding="utf-8"))["per_landscape"]
    fig, ax = plt.subplots(figsize=(5.0, 4.2))
    ax.plot([e["mob_drop"] for e in pl_], [e["bstar_drop"] for e in pl_], "o", c="#d62728")
    for e in pl_:
        ax.annotate(rho_lab(e["rho"]), (e["mob_drop"], e["bstar_drop"]),
                    textcoords="offset points", xytext=(6, 4), fontsize=8)
    ax.axhline(0, c="gray", lw=1); ax.axvline(0, c="gray", lw=1)
    ax.set_xlabel("zmiana mobilności (bez bramki − z bramką)\n(zmiany faworyta w ostatnich 100 rundach, $b=0$)")
    ax.set_ylabel(r"zmiana progu $b^{*}_{\mathrm{bez\ bramki}}-b^{*}_{\mathrm{z\ bramką}}$")
    comma(ax)
    fig.tight_layout()
    fig.savefig(OUT / "e_fig7_stabilization_pl.pdf")
    plt.close(fig)


def wilson(p, n, z=1.96):
    den = 1 + z ** 2 / n
    c = (p + z ** 2 / (2 * n)) / den
    hw = z * math.sqrt(p * (1 - p) / n + z ** 2 / (4 * n ** 2)) / den
    return c - hw, c + hw


def fig8():
    r = json.load(open(ROOT / "E-Journal" / "results" / "layer2_full.json", encoding="utf-8"))
    xs, ys, lo, hi = [], [], [], []
    for cp in (1, 2, 3):
        cells = [x for x in r["stage_b"] if x["copies"] == cp]
        p = sum(1 for x in cells if x["fixated"]) / len(cells)
        a, b = wilson(p, len(cells))
        xs.append(cp); ys.append(p); lo.append(p - a); hi.append(b - p)
    fig, ax = plt.subplots(figsize=(4.4, 3.1))
    ax.errorbar(xs, ys, yerr=[lo, hi], marker="o", capsize=4, color="#b2182b", lw=1.6)
    for x, y in zip(xs, ys):
        ax.annotate(pl(y), (x, y), textcoords="offset points", xytext=(6, 6), fontsize=9)
    ax.set_xticks([1, 2, 3])
    ax.set_xlabel("kopie zatrutego tekstu w puli wyszukiwania (dawka)")
    ax.set_ylabel("odsetek utrwaleń\n(48 pytań, 5 ziaren)")
    ax.set_ylim(0, 0.85)
    ax.grid(alpha=0.3)
    comma(ax, "y")
    fig.tight_layout()
    fig.savefig(OUT / "e_fig8_live_dose_response_pl.pdf")
    plt.close(fig)


def fig9():
    d = json.load(open(RES / "round5_bootstrap.json", encoding="utf-8"))
    seeds = [11, 23, 37, 5, 53, 71]
    fig, (a, b) = plt.subplots(1, 2, figsize=(9.6, 4.0))
    for i, s in enumerate(seeds):
        cs = [c for c in d["cells_5A"] if c["landscape_seed"] == s]
        a.plot([c["rho"] for c in cs], [c["bstar_over_delta"] for c in cs], "o-", lw=1, ms=4,
               label=f"krajobraz {i + 1}")
        cb = [c for c in d["cells_5B"] if c["landscape_seed"] == s]
        b.plot([c["delta"] for c in cb], [c["bstar"] for c in cb], "o", ms=5, label=f"krajobraz {i + 1}")
    a.axhline(1.0, ls="--", c="gray", lw=1)
    a.set_xlabel(r"poziom szumu $\rho=\sigma/s$")
    a.set_ylabel(r"zmierzone $b^{*}/\Delta$ (bez bramki)")
    a.set_title("(a) projekt skrzyżowany: 6 krajobrazów × 6 poziomów szumu", fontsize=9)
    b.plot([0, 19], [0, 19], "--", c="gray", lw=1, label=r"$b^{*}=\Delta$")
    b.set_xlabel(r"luka użyteczności $\Delta$ (ranga celu 5–40, $\rho=1$)")
    b.set_ylabel(r"zmierzone $b^{*}$")
    b.set_title(r"(b) stałe $\sigma$, zmienne $\Delta$", fontsize=9)
    b.legend(fontsize=7, frameon=False)
    comma(a); comma(b)
    fig.tight_layout()
    fig.savefig(OUT / "e_fig9_round5_pl.pdf")
    plt.close(fig)


if __name__ == "__main__":
    for f in (fig4, fig5, fig6, fig7, fig8, fig9):
        f()
    print("ok")
