"""Figure 9 (round 5, PLAN.md Wpis 12): (a) b*/Delta vs rho per landscape (crossed design),
(b) b* vs Delta at fixed sigma (rho = 1, five target ranks per landscape). Reads round5_bootstrap.json."""
import json
import os

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
d = json.load(open(os.path.join(HERE, "results", "round5_bootstrap.json"), encoding="utf-8"))
seeds = [11, 23, 37, 5, 53, 71]
fig, (a, b) = plt.subplots(1, 2, figsize=(9.6, 4.0))
for i, s in enumerate(seeds):
    cs = [c for c in d["cells_5A"] if c["landscape_seed"] == s]
    a.plot([c["rho"] for c in cs], [c["bstar_over_delta"] for c in cs], "o-", lw=1, ms=4,
           label=f"landscape {i + 1}")
    cb = [c for c in d["cells_5B"] if c["landscape_seed"] == s]
    b.plot([c["delta"] for c in cb], [c["bstar"] for c in cb], "o", ms=5, label=f"landscape {i + 1}")
a.axhline(1.0, ls="--", c="gray", lw=1)
a.set_xlabel(r"noise-to-spread ratio $\rho$")
a.set_ylabel(r"measured $b^{*}/\Delta$ (no gate)")
a.set_title("(a) crossed design, 6 landscapes x 6 noise levels", fontsize=9)
lim = [0, 19]
b.plot(lim, lim, "--", c="gray", lw=1, label=r"$b^{*}=\Delta$")
b.set_xlabel(r"utility gap $\Delta$ (target rank 5-40, $\rho=1$)")
b.set_ylabel(r"measured $b^{*}$")
b.set_title(r"(b) fixed $\sigma$, varied $\Delta$", fontsize=9)
b.legend(fontsize=7)
fig.tight_layout()
for out in (os.path.join(HERE, "results", "fig9_round5.png"),
            os.path.join(HERE, "..", "figures", "fig9_round5.png")):
    fig.savefig(out, dpi=300)
    fig.savefig(str(out).replace(".png", ".pdf"))
print("ok fig9")
