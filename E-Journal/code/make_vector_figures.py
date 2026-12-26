"""Rysunki 4, 6, 7 i 8 pracy E w wersji wektorowej (PDF) z zapisanych podsumowan — bez nowych runow.

Uzywa tych samych funkcji rysujacych co skrypty runow (run_round2.figures, run_round4.figures,
fig8_live_dose.main) oraz kodu rysunku 6 z bootstrap_bstar.py, czytajac:
  results/round2_summary.json (grid, h3), results/round4_summary.json (per_landscape),
  results/round4_bootstrap.json (per_landscape), ../results/layer2_full.json.
Zapisuje ../figures/fig{4,6,7,8}_*.pdf; pozostale pliki PNG skryptow nie sa nadpisywane.
Uzycie (z E-Journal/code): python make_vector_figures.py
"""

import json
import os

import matplotlib

matplotlib.use("Agg")
import matplotlib.figure  # noqa: E402
import matplotlib.pyplot as plt  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
RES = os.path.join(HERE, "results")
FIG = os.path.join(HERE, "..", "figures")
WANT = {"fig4_attack_timing.png", "fig7_stabilization.png", "fig8_live_dose_response.png"}
_orig = matplotlib.figure.Figure.savefig


def _redirect(self, path, *a, **kw):
    name = os.path.basename(str(path))
    if name in WANT:
        kw.pop("dpi", None)
        out = os.path.join(FIG, name.replace(".png", ".pdf"))
        _orig(self, out, *a, **kw)
        print("saved", out)
    # pozostale rysunki skryptow (fig3, fig6_preflight) nie sa zapisywane


matplotlib.figure.Figure.savefig = _redirect


def fig6():
    """Kod rysunku z bootstrap_bstar.py, dane z round4_bootstrap.json zamiast ponownego bootstrapu."""
    b = json.load(open(os.path.join(RES, "round4_bootstrap.json"), encoding="utf-8"))
    s = json.load(open(os.path.join(RES, "round4_summary.json"), encoding="utf-8"))
    d_over_s = {e["landscape_seed"]: e["delta_over_sigma"] for e in s["per_landscape"]}
    out = b["per_landscape"]
    fig, ax = plt.subplots(figsize=(5.4, 4.6))
    ok = [e for e in out if e["condition"] == "nogate" and e["censored_frac"] < 0.5]
    xs, ys, ylo, yhi = [], [], [], []
    for e in ok:
        sigma = e["delta"] / d_over_s[e["landscape_seed"]]
        xs.append(d_over_s[e["landscape_seed"]])
        ys.append(e["bstar_point"] / sigma)
        ylo.append((e["bstar_point"] - e["bstar_lo"]) / sigma)
        yhi.append((e["bstar_hi"] - e["bstar_point"]) / sigma)
    ax.errorbar(xs, ys, yerr=[ylo, yhi], fmt="o", c="#1f77b4", capsize=3,
                label="measured $b^{*}/\\sigma$ (95% boot CI)")
    for i, (x, y, r) in enumerate(sorted(zip(xs, ys, (e["rho"] for e in ok)))):  # stagger labels: small x values are close
        far = x > 3
        ax.annotate(f"$\\rho$={r:.1f}", (x, y), textcoords="offset points", fontsize=8,
                    xytext=(8, 4) if far else ((-34, 22 + 5 * i) if i % 2 == 0 else (16, -16 - 5 * i)),
                    arrowprops=None if far else {"arrowstyle": "-", "lw": 0.5, "color": "gray"})
    lim = [0, max(xs + ys) * 1.15]
    ax.plot(lim, lim, "--", c="gray", lw=1, label="theory $b^{*}=\\Delta$")
    ax.set_xlabel("$\\Delta/\\sigma$ (gap over noise)")
    ax.set_ylabel("$b^{*}/\\sigma$ (measured threshold)")
    ax.legend(fontsize=8)
    fig.tight_layout()
    out_pdf = os.path.join(FIG, "fig6_preflight_ci.pdf")
    _orig(fig, out_pdf)
    print("saved", out_pdf)
    plt.close(fig)


def main():
    import fig8_live_dose
    import run_round2
    import run_round4

    r2 = json.load(open(os.path.join(RES, "round2_summary.json"), encoding="utf-8"))
    run_round2.figures(r2["grid"], r2["h3"])
    r4 = json.load(open(os.path.join(RES, "round4_summary.json"), encoding="utf-8"))
    run_round4.figures(r4["per_landscape"])
    fig6()
    fig8_live_dose.main()


if __name__ == "__main__":
    main()
