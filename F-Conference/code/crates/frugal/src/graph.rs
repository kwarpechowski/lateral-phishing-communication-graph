#[derive(Debug, Clone)]
pub struct CsrGraph {
    pub num_nodes: usize,
    pub indptr: Vec<usize>,
    pub indices: Vec<usize>,
    pub weights: Vec<f64>,
    pub layer: Vec<u8>,
}

impl CsrGraph {
    pub fn from_edges(num_nodes: usize, edges: &[(usize, usize, f64, u8)]) -> Self {
        let mut deg = vec![0usize; num_nodes];
        for (u, v, _, _) in edges {
            assert!(*u < num_nodes && *v < num_nodes, "edge node out of range");
            deg[*u] += 1;
            deg[*v] += 1;
        }
        let mut indptr = Vec::with_capacity(num_nodes + 1);
        let mut acc = 0usize;
        indptr.push(0);
        for d in &deg {
            acc += *d;
            indptr.push(acc);
        }
        let mut indices = vec![0usize; edges.len() * 2];
        let mut weights = vec![0.0f64; edges.len() * 2];
        let mut layer = vec![0u8; edges.len() * 2];
        let mut cursor = indptr.clone();
        for (u, v, w, l) in edges {
            let cu = &mut cursor[*u];
            indices[*cu] = *v;
            weights[*cu] = *w;
            layer[*cu] = *l;
            *cu += 1;
            let cv = &mut cursor[*v];
            indices[*cv] = *u;
            weights[*cv] = *w;
            layer[*cv] = *l;
            *cv += 1;
        }
        CsrGraph {
            num_nodes,
            indptr,
            indices,
            weights,
            layer,
        }
    }

    pub fn neighbors(&self, node: usize) -> impl Iterator<Item = (usize, f64, u8)> + '_ {
        let (start, end) = (self.indptr[node], self.indptr[node + 1]);
        (start..end).map(move |i| (self.indices[i], self.weights[i], self.layer[i]))
    }

    pub fn num_edges(&self) -> usize {
        self.indices.len() / 2
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn builds_symmetric_csr() {
        let g = CsrGraph::from_edges(3, &[(0, 1, 1.0, 0), (1, 2, 0.5, 1)]);
        assert_eq!(g.num_nodes, 3);
        assert_eq!(g.num_edges(), 2);
        let n0: Vec<_> = g.neighbors(0).map(|(v, _, _)| v).collect();
        assert_eq!(n0, vec![1]);
        let n1: Vec<_> = g.neighbors(1).map(|(v, _, _)| v).collect();
        assert_eq!(n1, vec![0, 2]);
    }
}
