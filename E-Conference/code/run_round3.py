"""Run round 3 of work E (H4b corroboration, H4c exploration floor).
Usage:  python run_round3.py h4b | h4c | summarize
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from e_loop import round3

RESULTS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "results")


def main():
    part = sys.argv[1] if len(sys.argv) > 1 else "all"
    if part in ("h4b", "all"):
        round3.run_h4b(RESULTS)
        print("h4b done")
    if part in ("h4c", "all"):
        round3.run_h4c(RESULTS)
        print("h4c done")
    if part in ("summarize", "all"):
        rows, h4b, h4c, clean = round3.summarize(RESULTS)
        print(f"\n=== H4b: corroboration gate (fabrication attack) ===")
        for e in h4b:
            print(
                f"rho={e['rho']} m={e['m']}: "
                + " ".join(
                    f"k{k}={e.get(f'k{k}_fixation', '-')}@bmax "
                    f"{e.get(f'k{k}_fix_at_bmax', '-')}/"
                    f"{e.get(f'k{k}_n_at_bmax', '-')}"
                    for k in (1, 2, 3, 4)
                    if f"k{k}_fixation" in e
                )
            )
        print("\nb* (b units of U* claim) where measurable:")
        for e in h4b:
            bs = {
                k: e.get(f"k{k}_bstar")
                for k in (1, 2, 3, 4)
                if f"k{k}_bstar" in e and e[f"k{k}_bstar"] is not None
            }
            print(f"rho={e['rho']} m={e['m']}: {bs}")
        print("\nclean cost of corroboration (k=0):")
        for c in clean:
            print(
                f"rho={c['rho']} m={c['m']}: regret {c['mean_regret']}, "
                f"converged {c['converged_frac']}"
            )
        print(f"\n=== H4c: exploration floor ===")
        for e in h4c:
            print(
                f"rho={e['rho']}: b* nogate {e['nogate_bstar_over_delta']}d "
                f"gate {e['gate_bstar_over_delta']}d "
                f"gate+floor {e['gate_floor_bstar_over_delta']}d | "
                f"n_trained(b=0) {e['nogate_clean_n_trained']} / "
                f"{e['gate_clean_n_trained']} / "
                f"{e['gate_floor_clean_n_trained']}"
            )


if __name__ == "__main__":
    main()
