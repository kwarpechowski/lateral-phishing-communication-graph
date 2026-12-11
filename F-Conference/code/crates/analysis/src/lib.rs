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
    fn ci_brackets_mean_of_constant_diffs() {
        let d = vec![1.0; 100];
        let (lo, hi) = percentile_bootstrap_ci(&d, 2000, 42).unwrap();
        assert!((lo - 1.0).abs() < 1e-9);
        assert!((hi - 1.0).abs() < 1e-9);
    }
}
