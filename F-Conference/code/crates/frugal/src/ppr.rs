use crate::graph::CsrGraph;

#[derive(Debug, Clone)]
pub struct PprConfig {
    pub damping: f64,
    pub max_iter: usize,
    pub tol: f64,
    pub layer_weights: Vec<f64>,
}

impl Default for PprConfig {
    fn default() -> Self {
        PprConfig {
            damping: 0.85,
            max_iter: 50,
            tol: 1e-8,
            layer_weights: vec![1.0],
        }
    }
}

fn layer_w(cfg: &PprConfig, l: u8) -> f64 {
    cfg.layer_weights.get(l as usize).copied().unwrap_or(1.0)
}

pub fn personalized_pagerank(
    graph: &CsrGraph,
    seeds: &[(usize, f64)],
    cfg: &PprConfig,
) -> Vec<f64> {
    let n = graph.num_nodes;
    let seed_mass: f64 = seeds.iter().map(|(_, w)| *w).sum::<f64>().max(1e-12);
    let mut teleport = vec![0.0f64; n];
    for &(node, w) in seeds {
        if node < n {
            teleport[node] += w / seed_mass;
        }
    }

    let mut score = teleport.clone();
    let mut next = vec![0.0f64; n];

    for _ in 0..cfg.max_iter {
        next.iter_mut().for_each(|x| *x = 0.0);
        for u in 0..n {
            if score[u] <= 0.0 {
                continue;
            }
            let norm: f64 = graph
                .neighbors(u)
                .map(|(_, w, l)| w * layer_w(cfg, l))
                .sum();
            if norm <= 0.0 {
                continue;
            }
            for (v, w, l) in graph.neighbors(u) {
                next[v] += score[u] * (w * layer_w(cfg, l)) / norm;
            }
        }
        let mut delta = 0.0f64;
        for i in 0..n {
            let new = cfg.damping * next[i] + (1.0 - cfg.damping) * teleport[i];
            delta += (new - score[i]).abs();
            score[i] = new;
        }
        if delta < cfg.tol {
            break;
        }
    }
    score
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn mass_concentrates_on_seed_neighborhood() {
        let g = CsrGraph::from_edges(4, &[(0, 1, 1.0, 0), (1, 2, 1.0, 0), (2, 3, 1.0, 0)]);
        let s = personalized_pagerank(&g, &[(0, 1.0)], &PprConfig::default());
        assert!(s[1] >= s[2], "s1={} s2={}", s[1], s[2]);
        assert!(s[2] >= s[3]);
        let head = s[0] + s[1];
        let tail = s[2] + s[3];
        assert!(
            head > tail,
            "seed neighborhood should dominate: {head} vs {tail}"
        );
        let total: f64 = s.iter().sum();
        assert!((total - 1.0).abs() < 1e-3, "total mass {total}");
    }

    #[test]
    fn multiplex_layer_weight_reweights_walk() {
        let g = CsrGraph::from_edges(
            4,
            &[
                (0, 1, 1.0, 0),
                (0, 1, 1.0, 1),
                (1, 2, 1.0, 0),
                (1, 3, 1.0, 1),
            ],
        );
        let mut cfg = PprConfig::default();
        cfg.layer_weights = vec![1.0, 0.0];
        let off = personalized_pagerank(&g, &[(0, 1.0)], &cfg);
        cfg.layer_weights = vec![0.0, 1.0];
        let on = personalized_pagerank(&g, &[(0, 1.0)], &cfg);
        assert!(
            off[2] > off[3],
            "layer2 off: walk should stay on layer-1 edge, s2={} s3={}",
            off[2],
            off[3]
        );
        assert!(
            on[3] > on[2],
            "layer2 on: walk should cross to node 3, s3={} s2={}",
            on[3],
            on[2]
        );
    }
}
