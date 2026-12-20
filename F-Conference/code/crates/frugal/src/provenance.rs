//! Provenance layer (layer 2 of the multiplex): edges between chunks that come from the same
//! source -- consecutive chunks of one document, and documents that share a title (BEIR NQ
//! stores several passages of one Wikipedia article as separate documents; 2WikiMultiHopQA and
//! HotpotQA paragraphs carry their article title). No LLM, deterministic.
use crate::corpus::Chunk;
use std::collections::HashMap;

pub const PROV_LAYER: u8 = 2;

/// `max_group` caps the clique built per title (a title with g chunks yields a chain plus at
/// most `max_group` neighbours per chunk), so frequent titles do not dominate the graph.
pub fn provenance_edges(chunks: &[Chunk], max_group: usize) -> Vec<(usize, usize, f64, u8)> {
    let mut by_title: HashMap<&str, Vec<usize>> = HashMap::new();
    for (i, c) in chunks.iter().enumerate() {
        let key = if c.title.is_empty() { c.doc_id.as_str() } else { c.title.as_str() };
        by_title.entry(key).or_default().push(i);
    }
    let mut edges = Vec::new();
    let mut seen = std::collections::HashSet::new();
    for idx in by_title.values() {
        for (a, &u) in idx.iter().enumerate() {
            for &v in idx.iter().skip(a + 1).take(max_group) {
                let same_doc_next = chunks[u].doc_id == chunks[v].doc_id
                    && chunks[v].chunk_idx == chunks[u].chunk_idx + 1;
                let w = if same_doc_next { 1.0 } else { 0.5 };
                if seen.insert((u.min(v), u.max(v))) {
                    edges.push((u.min(v), u.max(v), w, PROV_LAYER));
                }
            }
        }
    }
    edges.sort_by(|a, b| (a.0, a.1).cmp(&(b.0, b.1)));
    edges
}

#[cfg(test)]
mod tests {
    use super::*;

    fn ch(doc: &str, title: &str, idx: usize) -> Chunk {
        Chunk { doc_id: doc.into(), title: title.into(), chunk_idx: idx, text: String::new() }
    }

    #[test]
    fn links_consecutive_chunks_and_same_title_documents() {
        let chunks = vec![ch("d1", "A", 0), ch("d1", "A", 1), ch("d2", "A", 0), ch("d3", "B", 0)];
        let e = provenance_edges(&chunks, 8);
        assert!(e.contains(&(0, 1, 1.0, PROV_LAYER)));
        assert!(e.contains(&(0, 2, 0.5, PROV_LAYER)));
        assert!(e.iter().all(|&(u, v, _, _)| u != 3 && v != 3));
    }

    #[test]
    fn caps_group_size() {
        let chunks: Vec<Chunk> = (0..10).map(|i| ch(&format!("d{i}"), "T", 0)).collect();
        let e = provenance_edges(&chunks, 2);
        assert!(e.iter().all(|&(u, v, _, _)| v - u <= 2));
    }
}
