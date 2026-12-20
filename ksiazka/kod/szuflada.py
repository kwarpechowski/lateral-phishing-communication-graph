"""Ch. 25: the file-drawer effect. Many teams test a defence whose true effect is small;
only significant positive results get written up. The published literature then
overstates the effect -- and a null defence 'works' in print."""
import numpy as np
from scipy import stats

rng = np.random.default_rng(25)
n_teams, n = 200, 40          # teams, test cases per arm in each team's study
for true in (0.0, 0.10):
    published, all_est = [], []
    for _ in range(n_teams):
        a = rng.normal(0.0, 0.5, n)          # baseline detection score
        b = rng.normal(true, 0.5, n)         # with the defence
        est = b.mean() - a.mean()
        p = stats.ttest_ind(b, a).pvalue
        all_est.append(est)
        if p < 0.05 and est > 0:
            published.append(est)
    print(f"true effect {true:.2f}: all studies mean {np.mean(all_est):+.3f}, "
          f"published {len(published):3d}/{n_teams}, published mean {np.mean(published):+.3f}")
