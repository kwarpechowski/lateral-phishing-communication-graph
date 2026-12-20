use anyhow::Result;

pub fn percentile_bootstrap_ci(diffs: &[f64], b: usize, seed: u64) -> Result<(f64, f64)> {
    let mut rng = Rng::new(seed);
    let mut means = vec![0.0f64; b];
    for m in means.iter_mut() {
        let mut s = 0.0f64;
        for _ in 0..diffs.len() {
            s += diffs[rng.next_usize(diffs.len())];
        }
        *m = s / diffs.len() as f64;
    }
    means.sort_by(|a, b| a.partial_cmp(b).unwrap());
    let lo = means[(0.025 * b as f64) as usize].min(means[b - 1]);
    let hi = means[(0.975 * b as f64) as usize].min(means[b - 1]);
    Ok((lo, hi))
}

/// Percentile bootstrap CI of a statistic over resampled indices (e.g. questions).
pub fn bootstrap_stat<F: Fn(&[usize]) -> f64>(n: usize, b: usize, seed: u64, stat: F) -> (f64, f64) {
    let mut rng = Rng::new(seed);
    let mut vals: Vec<f64> = (0..b)
        .map(|_| {
            let idx: Vec<usize> = (0..n).map(|_| rng.next_usize(n)).collect();
            stat(&idx)
        })
        .filter(|v| v.is_finite())
        .collect();
    if vals.is_empty() {
        return (f64::NAN, f64::NAN);
    }
    vals.sort_by(|a, b| a.partial_cmp(b).unwrap());
    let q = |p: f64| vals[((p * vals.len() as f64) as usize).min(vals.len() - 1)];
    (q(0.025), q(0.975))
}

/// Wilcoxon signed-rank test, two-sided, normal approximation with tie and zero handling
/// (zeros dropped, average ranks for ties, continuity correction). Returns (W+, z, p).
pub fn wilcoxon_signed_rank(diffs: &[f64]) -> (f64, f64, f64) {
    let mut d: Vec<f64> = diffs.iter().copied().filter(|x| x.abs() > 1e-12).collect();
    let n = d.len();
    if n == 0 {
        return (0.0, 0.0, 1.0);
    }
    d.sort_by(|a, b| a.abs().partial_cmp(&b.abs()).unwrap());
    let mut ranks = vec![0.0f64; n];
    let mut tie_term = 0.0f64;
    let mut i = 0;
    while i < n {
        let mut j = i;
        while j + 1 < n && (d[j + 1].abs() - d[i].abs()).abs() < 1e-12 {
            j += 1;
        }
        let r = (i + j) as f64 / 2.0 + 1.0;
        for k in i..=j {
            ranks[k] = r;
        }
        let t = (j - i + 1) as f64;
        tie_term += t * t * t - t;
        i = j + 1;
    }
    let w_plus: f64 = d.iter().zip(&ranks).filter(|(x, _)| **x > 0.0).map(|(_, r)| r).sum();
    let nf = n as f64;
    let mean = nf * (nf + 1.0) / 4.0;
    let var = nf * (nf + 1.0) * (2.0 * nf + 1.0) / 24.0 - tie_term / 48.0;
    if var <= 0.0 {
        return (w_plus, 0.0, 1.0);
    }
    let diff = w_plus - mean;
    let z = (diff.abs() - 0.5).max(0.0) / var.sqrt() * diff.signum();
    let p = 2.0 * (1.0 - normal_cdf(z.abs()));
    (w_plus, z, p.min(1.0))
}

/// Standard normal CDF (Abramowitz-Stegun 7.1.26 erf approximation, |error| < 1.5e-7).
pub fn normal_cdf(x: f64) -> f64 {
    let t = 1.0 / (1.0 + 0.3275911 * x.abs() / std::f64::consts::SQRT_2);
    let y = 1.0
        - (((((1.061405429 * t - 1.453152027) * t) + 1.421413741) * t - 0.284496736) * t
            + 0.254829592)
            * t
            * (-(x * x) / 2.0).exp();
    if x >= 0.0 {
        0.5 * (1.0 + y)
    } else {
        0.5 * (1.0 - y)
    }
}

struct Rng(u64);

impl Rng {
    fn new(seed: u64) -> Self {
        Rng(seed | 1)
    }
    fn next_u64(&mut self) -> u64 {
        let mut x = self.0;
        x ^= x << 13;
        x ^= x >> 7;
        x ^= x << 17;
        self.0 = x;
        x
    }
    fn next_usize(&mut self, n: usize) -> usize {
        (self.next_u64() % n as u64) as usize
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn wilcoxon_detects_consistent_shift_and_not_symmetric_noise() {
        let shift: Vec<f64> = (1..=30).map(|i| 0.1 + i as f64 * 0.01).collect();
        let (_, z, p) = wilcoxon_signed_rank(&shift);
        assert!(z > 4.0 && p < 1e-4, "z={z} p={p}");
        let sym: Vec<f64> = (1..=20).map(|i| if i % 2 == 0 { i as f64 } else { -(i as f64) }).collect();
        let (_, _, p2) = wilcoxon_signed_rank(&sym);
        assert!(p2 > 0.5, "p2={p2}");
        assert!((normal_cdf(1.96) - 0.975).abs() < 1e-3);
    }

    #[test]
    fn bootstrap_stat_brackets_mean() {
        let x: Vec<f64> = (0..200).map(|i| (i % 10) as f64).collect();
        let (lo, hi) = bootstrap_stat(x.len(), 2000, 7, |idx| {
            idx.iter().map(|&i| x[i]).sum::<f64>() / idx.len() as f64
        });
        assert!(lo < 4.5 && hi > 4.5 && hi - lo < 1.5, "{lo} {hi}");
    }

    #[test]
    fn ci_brackets_mean_of_constant_diffs() {
        let d = vec![1.0; 100];
        let (lo, hi) = percentile_bootstrap_ci(&d, 2000, 42).unwrap();
        assert!((lo - 1.0).abs() < 1e-9);
        assert!((hi - 1.0).abs() < 1e-9);
    }
}
