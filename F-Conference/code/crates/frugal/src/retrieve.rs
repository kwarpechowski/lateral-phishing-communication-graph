use crate::knn::cosine;

pub fn top_by_cosine(query: &[f64], embeddings: &[Vec<f64>], k: usize) -> Vec<(usize, f64)> {
    let mut sims: Vec<(usize, f64)> = embeddings
        .iter()
        .enumerate()
        .map(|(i, e)| (i, cosine(query, e)))
        .collect();
    sims.sort_by(|a, b| b.1.partial_cmp(&a.1).unwrap_or(std::cmp::Ordering::Equal));
    sims.truncate(k);
    sims
}

pub fn top_k_scores(scores: &[f64], k: usize, exclude: &[usize]) -> Vec<usize> {
    let mut ranked: Vec<(usize, f64)> = scores
        .iter()
        .enumerate()
        .filter(|(i, _)| !exclude.contains(i))
        .map(|(i, s)| (i, *s))
        .collect();
    ranked.sort_by(|a, b| b.1.partial_cmp(&a.1).unwrap_or(std::cmp::Ordering::Equal));
    ranked.truncate(k);
    ranked.into_iter().map(|(i, _)| i).collect()
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn cosine_ranking_orders_neighbors() {
        let embs = vec![vec![1.0, 0.0], vec![0.9, 0.1], vec![0.0, 1.0]];
        let q = vec![1.0, 0.0];
        let top = top_by_cosine(&q, &embs, 2);
        assert_eq!(top[0].0, 0);
        assert_eq!(top[1].0, 1);
    }

    #[test]
    fn top_k_excludes_seed_indices() {
        let scores = vec![0.1, 0.9, 0.5, 0.7];
        let top = top_k_scores(&scores, 2, &[1]);
        assert_eq!(top, vec![3, 2]);
    }
}
