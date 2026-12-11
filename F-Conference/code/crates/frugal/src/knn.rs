pub const EMBED_LAYER: u8 = 0;

pub fn cosine(a: &[f64], b: &[f64]) -> f64 {
    let mut dot = 0.0f64;
    let mut na = 0.0f64;
    let mut nb = 0.0f64;
    for i in 0..a.len().min(b.len()) {
        dot += a[i] * b[i];
        na += a[i] * a[i];
        nb += b[i] * b[i];
    }
    if na == 0.0 || nb == 0.0 {
        return 0.0;
    }
    dot / (na.sqrt() * nb.sqrt())
}

pub fn knn_edges(embeddings: &[Vec<f64>], k: usize, min_cos: f64) -> Vec<(usize, usize, f64, u8)> {
    let n = embeddings.len();
    let mut edges: std::collections::HashMap<(usize, usize), f64> =
        std::collections::HashMap::new();
    for i in 0..n {
        let mut sims: Vec<(usize, f64)> = (0..n)
            .filter(|&j| j != i)
            .map(|j| (j, cosine(&embeddings[i], &embeddings[j])))
            .filter(|&(_, s)| s >= min_cos)
            .collect();
        sims.sort_by(|a, b| b.1.partial_cmp(&a.1).unwrap_or(std::cmp::Ordering::Equal));
        for &(j, s) in sims.iter().take(k) {
            let key = if i < j { (i, j) } else { (j, i) };
            edges
                .entry(key)
                .and_modify(|e| {
                    if s > *e {
                        *e = s;
                    }
                })
                .or_insert(s);
        }
    }
    edges
        .into_iter()
        .map(|((u, v), s)| (u, v, s, EMBED_LAYER))
        .collect()
}

#[cfg(test)]
mod tests {
    use super::*;
    use approx::assert_relative_eq;

    #[test]
    fn cosine_matches_reference() {
        let a = vec![1.0, 0.0, 1.0];
        let b = vec![1.0, 1.0, 0.0];
        assert_relative_eq!(cosine(&a, &b), 0.5, epsilon = 1e-12);
        assert_relative_eq!(cosine(&a, &a), 1.0, epsilon = 1e-12);
    }

    #[test]
    fn knn_links_nearest_neighbors_symmetric() {
        let pts = vec![
            vec![1.0, 0.0],
            vec![1.0, 0.5],
            vec![-1.0, 0.0],
            vec![-1.0, 0.5],
        ];
        let edges = knn_edges(&pts, 1, 0.5);
        let pairs: Vec<(usize, usize)> = edges
            .iter()
            .map(|&(u, v, _, _)| if u < v { (u, v) } else { (v, u) })
            .collect();
        assert!(pairs.contains(&(0, 1)), "pairs: {pairs:?}");
        assert!(pairs.contains(&(2, 3)), "pairs: {pairs:?}");
        assert_eq!(edges.len(), 2, "edges: {edges:?}");
    }

    #[test]
    fn min_cos_threshold_prunes_weak_edges() {
        let pts = vec![vec![1.0, 0.0], vec![0.0, 1.0], vec![1.0, 1.0]];
        let edges = knn_edges(&pts, 2, 0.99);
        assert!(
            edges.is_empty(),
            "orthogonal pairs should be pruned: {edges:?}"
        );
    }
}
