"""Ch. 24: the winner's curse in model selection. 200 configurations whose true
accuracies differ by less than the seed noise near the top. A search that trains each
once and ships the best overstates its accuracy and often ships a mediocre model.
Remedy: re-train the five finalists a few times and pick by the mean."""
import numpy as np

rng = np.random.default_rng(17)
true = np.sort(rng.normal(0.80, 0.01, 200))[::-1]       # true accuracies, top differences < noise
noise = 0.01                                               # seed-to-seed standard deviation


def one_search(rng, retrain=0):
    once = true + rng.normal(0, noise, len(true))          # one training run per configuration
    pick = int(np.argmax(once))
    reported = once[pick]
    if retrain:
        finalists = np.argsort(-once)[:5]
        means = [np.mean(true[f] + rng.normal(0, noise, retrain)) for f in finalists]
        pick = int(finalists[int(np.argmax(means))])
        reported = max(means)
    return reported - true[pick], int(np.where(np.argsort(-true) == pick)[0][0]) + 1


for retrain in (0, 5):
    res = np.array([one_search(rng, retrain) for _ in range(2000)])
    label = "single run, ship best" if not retrain else "re-train 5 finalists x5"
    print(f"{label:<26} overstatement = {res[:, 0].mean() * 100:+.2f} pp, "
          f"P(ship a top-10 model) = {(res[:, 1] <= 10).mean():.2f}, median true rank = {np.median(res[:, 1]):.0f}")
