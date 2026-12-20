use std::collections::HashMap;

pub const LEX_LAYER: u8 = 1;

const STOPWORDS: &[&str] = &[
    "the", "and", "for", "are", "but", "not", "you", "all", "can", "her", "was", "one", "our",
    "out", "day", "get", "has", "him", "his", "how", "man", "new", "now", "old", "see", "two",
    "way", "who", "did", "its", "let", "she", "too", "use", "that", "with", "have", "this", "will",
    "your", "from", "they", "know", "want", "been", "good", "much", "some", "time", "very", "when",
    "come", "here", "just", "like", "long", "make", "many", "over", "such", "take", "than", "them",
    "well", "were", "what", "which", "their", "would", "there", "could", "other", "about", "these",
    "first", "into", "most", "only", "also", "more", "after", "before", "through", "where",
    "while", "during", "each", "between", "around", "against", "without", "within", "upon",
    "among", "along", "across", "per", "via", "etc", "ref", "cite", "http", "https", "www", "com",
];

fn is_stopword(w: &str) -> bool {
    STOPWORDS.contains(&w)
}

pub fn words(tokenizer: &tokenizers::Tokenizer, text: &str) -> Vec<String> {
    let enc = tokenizer.encode(text, false).expect("tokenize");
    let mut words: Vec<String> = Vec::new();
    let mut pending: Option<String> = None;
    for piece in enc.get_tokens() {
        if let Some(sub) = piece.strip_prefix("##") {
            if let Some(w) = pending.as_mut() {
                w.push_str(sub);
                continue;
            }
            pending = Some(sub.to_string());
            continue;
        }
        if let Some(w) = pending.take() {
            words.push(w);
        }
        pending = Some(piece.to_string());
    }
    if let Some(w) = pending.take() {
        words.push(w);
    }
    words
        .into_iter()
        .map(|w| w.to_lowercase())
        .filter(|w| w.len() >= 3 && w.chars().all(|c| c.is_ascii_alphabetic()) && !is_stopword(w))
        .collect()
}

#[derive(Debug, Clone)]
pub struct LexConfig {
    pub max_df_frac: f64,
    pub k: usize,
    pub top_terms: usize,
}

impl Default for LexConfig {
    fn default() -> Self {
        LexConfig {
            max_df_frac: 0.05,
            k: 5,
            top_terms: 10,
        }
    }
}

pub fn lexical_edges(
    texts: &[String],
    tokenizer: &tokenizers::Tokenizer,
    cfg: &LexConfig,
) -> Vec<(usize, usize, f64, u8)> {
    let n = texts.len();
    let max_df = (((n as f64) * cfg.max_df_frac).ceil() as usize).max(1);

    let mut tf: Vec<HashMap<String, usize>> = Vec::with_capacity(n);
    let mut df: HashMap<String, usize> = HashMap::new();
    for text in texts {
        let mut counts: HashMap<String, usize> = HashMap::new();
        for w in words(tokenizer, text) {
            *counts.entry(w).or_insert(0) += 1;
        }
        for t in counts.keys() {
            *df.entry(t.clone()).or_insert(0) += 1;
        }
        tf.push(counts);
    }

    let idf = |t: &str| ((n as f64) / (df[t] as f64)).ln().max(0.0);

    let mut postings: HashMap<String, Vec<usize>> = HashMap::new();
    for (i, counts) in tf.iter().enumerate() {
        for t in counts.keys() {
            if df[t] <= max_df {
                postings.entry(t.clone()).or_default().push(i);
            }
        }
    }

    let mut edges: HashMap<(usize, usize), f64> = HashMap::new();
    for i in 0..n {
        let mut my_terms: Vec<(&String, usize)> = tf[i]
            .iter()
            .filter(|(t, _)| postings.contains_key(*t))
            .map(|(t, f)| (t, *f))
            .collect();
        my_terms.sort_by(|a, b| {
            let wa = idf(a.0) * (a.1 as f64).ln_1p();
            let wb = idf(b.0) * (b.1 as f64).ln_1p();
            wb.partial_cmp(&wa).unwrap_or(std::cmp::Ordering::Equal)
        });
        my_terms.truncate(cfg.top_terms);

        let mut scored: HashMap<usize, f64> = HashMap::new();
        for (t, f_i) in &my_terms {
            let s_i = idf(t) * (*f_i as f64).ln_1p();
            for &j in &postings[*t] {
                if j == i {
                    continue;
                }
                let f_j = tf[j].get(*t).copied().unwrap_or(1);
                *scored.entry(j).or_insert(0.0) += s_i * (f_j as f64).ln_1p();
            }
        }

        let mut ranked: Vec<(usize, f64)> = scored.into_iter().collect();
        ranked.sort_by(|a, b| b.1.partial_cmp(&a.1).unwrap_or(std::cmp::Ordering::Equal));
        for &(j, s) in ranked.iter().take(cfg.k) {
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

    let norm = edges.values().cloned().fold(0.0f64, f64::max).max(1e-9);
    edges
        .into_iter()
        .map(|((u, v), s)| (u, v, s / norm, LEX_LAYER))
        .collect()
}

#[cfg(test)]
mod tests {
    use super::*;

    /// The bge tokenizer is a data file outside the repo (data/ is git-ignored). Without it the
    /// lexical tests are skipped with a message instead of failing.
    fn tokenizer() -> Option<tokenizers::Tokenizer> {
        let path = std::env::var("BGE_TOKENIZER_JSON").ok().or_else(|| {
            let p = "data/bge_tokenizer/tokenizer.json";
            std::path::Path::new(p).exists().then(|| p.to_string())
        });
        match path {
            Some(p) => Some(tokenizers::Tokenizer::from_file(p).expect("load tokenizer")),
            None => {
                eprintln!("SKIP: set BGE_TOKENIZER_JSON to run the lexical tests");
                None
            }
        }
    }

    #[test]
    fn reconstructs_subwords_and_filters() {
        let Some(tok) = tokenizer() else { return };
        let ws = words(&tok, "The uniquealpha cats!");
        assert!(ws.contains(&"uniquealpha".to_string()), "words: {ws:?}");
        assert!(!ws.contains(&"the".to_string()));
    }

    #[test]
    fn lexical_edges_connect_shared_distinctive_terms() {
        let Some(tok) = tokenizer() else { return };
        let texts = vec![
            "uniquealpha compound about chemistry experiments".to_string(),
            "uniquealpha reagent mixed here".to_string(),
            "unrelatedbeta kitchen recipe entirely different".to_string(),
        ];
        let cfg = LexConfig {
            max_df_frac: 0.5,
            k: 2,
            top_terms: 5,
        };
        let edges = lexical_edges(&texts, &tok, &cfg);
        let pairs: Vec<(usize, usize)> = edges
            .iter()
            .map(|&(u, v, _, _)| if u < v { (u, v) } else { (v, u) })
            .collect();
        assert!(
            pairs.contains(&(0, 1)),
            "shared 'uniquealpha' should connect 0-1: {pairs:?}"
        );
        let cross = edges.iter().any(|&(u, v, _, _)| (u == 2) != (v == 2));
        assert!(!cross, "chunk 2 should stay unconnected: {edges:?}");
    }
}
