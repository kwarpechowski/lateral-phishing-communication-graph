//! Okapi BM25 over chunk texts: the lexical baseline of layer 1 (no LLM, deterministic).
//! Tokenisation: lowercase ASCII-alphanumeric runs, a small English stoplist.
use std::collections::HashMap;

const STOP: &[&str] = &[
    "a", "an", "and", "are", "as", "at", "be", "by", "for", "from", "has", "he", "in", "is", "it",
    "its", "of", "on", "or", "that", "the", "to", "was", "were", "which", "with", "who", "what",
    "when", "where", "how", "did", "do", "does",
];

pub fn tokenize(text: &str) -> Vec<String> {
    text.to_lowercase()
        .split(|c: char| !c.is_ascii_alphanumeric())
        .filter(|t| !t.is_empty() && !STOP.contains(t))
        .map(str::to_string)
        .collect()
}

pub struct Bm25 {
    k1: f64,
    b: f64,
    avgdl: f64,
    doc_len: Vec<f64>,
    tf: Vec<HashMap<String, f64>>,
    idf: HashMap<String, f64>,
}

impl Bm25 {
    pub fn new(texts: &[String], k1: f64, b: f64) -> Self {
        let tf: Vec<HashMap<String, f64>> = texts
            .iter()
            .map(|t| {
                let mut m = HashMap::new();
                for w in tokenize(t) {
                    *m.entry(w).or_insert(0.0) += 1.0;
                }
                m
            })
            .collect();
        let doc_len: Vec<f64> = tf.iter().map(|m| m.values().sum()).collect();
        let n = texts.len() as f64;
        let avgdl = (doc_len.iter().sum::<f64>() / n.max(1.0)).max(1e-9);
        let mut df: HashMap<String, f64> = HashMap::new();
        for m in &tf {
            for w in m.keys() {
                *df.entry(w.clone()).or_insert(0.0) += 1.0;
            }
        }
        let idf = df
            .into_iter()
            .map(|(w, d)| (w, ((n - d + 0.5) / (d + 0.5) + 1.0).ln()))
            .collect();
        Bm25 { k1, b, avgdl, doc_len, tf, idf }
    }

    pub fn scores(&self, query: &str) -> Vec<f64> {
        let q = tokenize(query);
        self.tf
            .iter()
            .zip(&self.doc_len)
            .map(|(m, &dl)| {
                q.iter()
                    .map(|w| {
                        let f = *m.get(w).unwrap_or(&0.0);
                        if f == 0.0 {
                            return 0.0;
                        }
                        let idf = *self.idf.get(w).unwrap_or(&0.0);
                        idf * f * (self.k1 + 1.0)
                            / (f + self.k1 * (1.0 - self.b + self.b * dl / self.avgdl))
                    })
                    .sum()
            })
            .collect()
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn ranks_matching_document_first() {
        let texts = vec![
            "Chicago Fire is a television drama".to_string(),
            "The mitochondrion is an organelle".to_string(),
            "Fire safety rules for kitchens".to_string(),
        ];
        let bm = Bm25::new(&texts, 1.2, 0.75);
        let s = bm.scores("how many episodes of chicago fire");
        assert!(s[0] > s[2] && s[2] > s[1], "{s:?}");
    }

    #[test]
    fn stopwords_and_case_are_ignored() {
        assert_eq!(tokenize("The Chicago-Fire, IS"), vec!["chicago", "fire"]);
    }
}
