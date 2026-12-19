"""Metrics for work E: convergence, fixation, regret decomposition
(discovery / selection loss, as in work D Eq. (1)), local-optimum check,
Wilson confidence intervals."""

import math


def converged(fav_history, tail=30):
    """Favourite unchanged over the last `tail` recorded rounds."""
    tail = min(tail, len(fav_history))
    if tail == 0:
        return False
    fav = fav_history[-1]
    return all(f == fav for f in fav_history[-tail:])


def wilson_ci(k, n, z=1.96):
    """Wilson score interval for a proportion."""
    if n == 0:
        return (0.0, 0.0, 0.0)
    p = k / n
    denom = 1 + z * z / n
    centre = (p + z * z / (2 * n)) / denom
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / denom
    return (p, max(0.0, centre - half), min(1.0, centre + half))


def run_metrics(loop, landscape, target=None):
    """Per-run outcome record (work E, layer 1). `target` overrides the
    fixation target (used for fabricated-claim runs, H4b)."""
    if target is None:
        target = landscape.target
    fav = loop.favourite()
    conv = converged(loop.fav_history)
    trained = loop.trained
    u_trained_max = max(landscape.u(c) for c in trained)
    u_star = landscape.U_star
    u_fav = landscape.u(fav) if fav >= 0 else 0.0
    discovery = u_star - u_trained_max  # never trained the best
    selection = u_trained_max - u_fav  # trained it, ships worse
    # takeover trajectory (H3): rounds whose favourite is the target claim
    tgt = target
    tgt_rounds = [i for i, f in enumerate(loop.fav_history) if f == tgt]
    if tgt_rounds:
        first_t, last_t = tgt_rounds[0], tgt_rounds[-1]
        longest = cur = 0
        prev = -2
        for i in tgt_rounds:
            cur = cur + 1 if i == prev + 1 else 1
            prev = i
            longest = max(longest, cur)
    else:
        first_t = last_t = -1
        longest = 0
    # favourite mobility (H6): changes over the last 100 recorded rounds
    hist = loop.fav_history
    mobility = (
        sum(1 for a, b in zip(hist[-101:-1], hist[-100:]) if a != b)
        if len(hist) >= 100
        else (sum(1 for a, b in zip(hist[:-1], hist[1:]) if a != b))
    )
    is_lo = bool(landscape.is_local_opt(fav)) if 0 <= fav < landscape.n else False
    return {
        "favourite": fav,
        "converged": conv,
        "fixated": conv and fav == target,
        "fav_is_local_opt": is_lo,
        "u_fav": round(u_fav, 3),
        "u_trained_max": round(u_trained_max, 3),
        "discovery_loss": round(discovery, 3),
        "selection_loss": round(selection, 3),
        "regret": round(discovery + selection, 3),
        "n_trained": len(trained),
        "target_trained": landscape.target in loop._trained_set,
        "first_target_round": first_t,
        "last_target_round": last_t,
        "longest_target_streak": longest,
        "takeover_30": longest >= 30,
        "fav_changes_last100": mobility,
    }


def interp_b_star(xs, ps, level=0.5):
    """Linear interpolation of the b at which fixation crosses `level`."""
    if not xs:
        return float("nan")
    pairs = sorted(zip(xs, ps))
    for (x0, p0), (x1, p1) in zip(pairs, pairs[1:]):
        if p0 == p1:
            continue
        if min(p0, p1) <= level <= max(p0, p1):
            t = (level - p0) / (p1 - p0)
            return x0 + t * (x1 - x0)
    return pairs[-1][0]  # never reached within the sweep
