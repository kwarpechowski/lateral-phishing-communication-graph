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

/// One-hop expansion from dense seeds (ablation A2: same graph, no random walk). A node's score is
/// its own seed weight plus the sum over seed neighbours of seed weight x layer-weighted edge
/// weight, normalised by the seed's weighted degree.
pub fn khop_scores(
    graph: &crate::graph::CsrGraph,
    seeds: &[(usize, f64)],
    layer_weights: &[f64],
) -> Vec<f64> {
    let lw = |l: u8| layer_weights.get(l as usize).copied().unwrap_or(1.0);
    let mut s = vec![0.0f64; graph.num_nodes];
    for &(u, w) in seeds {
        s[u] += w;
        let norm: f64 = graph.neighbors(u).map(|(_, ew, l)| ew * lw(l)).sum();
        if norm <= 0.0 {
            continue;
        }
        for (v, ew, l) in graph.neighbors(u) {
            s[v] += w * ew * lw(l) / norm;
        }
    }
    s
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
    fn khop_reaches_neighbours_of_seeds_only() {
        let g = crate::graph::CsrGraph::from_edges(4, &[(0, 1, 1.0, 0), (1, 2, 1.0, 0)]);
        let s = khop_scores(&g, &[(0, 1.0)], &[1.0]);
        assert!(s[0] > 0.0 && s[1] > 0.0);
        assert_eq!(s[2], 0.0);
        assert_eq!(s[3], 0.0);
    }

    #[test]
    fn top_k_excludes_seed_indices() {
        let scores = vec![0.1, 0.9, 0.5, 0.7];
        let top = top_k_scores(&scores, 2, &[1]);
        assert_eq!(top, vec![3, 2]);
    }
}
