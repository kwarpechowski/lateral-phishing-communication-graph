"""Ch. 21: threshold starvation. Two groups get attacks of identical difficulty, but
the legitimate mail of group 'executive' scores lower (a quieter inbox). One global
threshold spends less than its budget there and detects fewer attacks; a per-group
threshold restores both the false-alarm rate and the detection rate."""
import numpy as np

rng = np.random.default_rng(12)
groups = {"executive": (-0.6, 20000), "others": (0.0, 200000)}      # legit score shift, size
data = {}
for g, (shift, n) in groups.items():
    legit = rng.normal(shift, 1, n)
    attack = rng.normal(shift, 1, 3000) + rng.normal(1.8, 1, 3000)                # same uplift over own mail
    data[g] = (legit, attack)

all_legit = np.concatenate([d[0] for d in data.values()])
t_global = np.quantile(all_legit, 0.99)
print("global threshold (1% of all legitimate mail):")
for g, (legit, attack) in data.items():
    print(f"  {g:<10} realised FPR = {(legit > t_global).mean():.4f}, detection = {(attack > t_global).mean():.3f}")
print("per-group threshold (1% in each group):")
for g, (legit, attack) in data.items():
    t = np.quantile(legit, 0.99)
    print(f"  {g:<10} realised FPR = {(legit > t).mean():.4f}, detection = {(attack > t).mean():.3f}")
