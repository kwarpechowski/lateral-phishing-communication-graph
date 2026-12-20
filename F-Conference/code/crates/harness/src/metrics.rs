//! SQuAD-style answer normalisation, exact match and token F1 (max over gold answers).
use std::collections::HashMap;

pub fn normalize(s: &str) -> String {
    let lower = s.to_lowercase();
    let no_punct: String = lower
        .chars()
        .map(|c| if c.is_alphanumeric() || c.is_whitespace() { c } else { ' ' })
        .collect();
    no_punct
        .split_whitespace()
        .filter(|w| !matches!(*w, "a" | "an" | "the"))
        .collect::<Vec<_>>()
        .join(" ")
}

pub fn exact_match(pred: &str, golds: &[String]) -> f64 {
    let p = normalize(pred);
    golds.iter().any(|g| normalize(g) == p) as u8 as f64
}

pub fn f1(pred: &str, golds: &[String]) -> f64 {
    let pt: Vec<String> = normalize(pred).split_whitespace().map(str::to_string).collect();
    golds
        .iter()
        .map(|g| {
            let gt: Vec<String> = normalize(g).split_whitespace().map(str::to_string).collect();
            if pt.is_empty() || gt.is_empty() {
                return (pt.is_empty() && gt.is_empty()) as u8 as f64;
            }
            let mut counts: HashMap<&str, i64> = HashMap::new();
            for t in &gt {
                *counts.entry(t.as_str()).or_insert(0) += 1;
            }
            let mut common = 0i64;
            for t in &pt {
                if let Some(c) = counts.get_mut(t.as_str()) {
                    if *c > 0 {
                        common += 1;
                        *c -= 1;
                    }
                }
            }
            if common == 0 {
                return 0.0;
            }
            let prec = common as f64 / pt.len() as f64;
            let rec = common as f64 / gt.len() as f64;
            2.0 * prec * rec / (prec + rec)
        })
        .fold(0.0, f64::max)
}

/// Gold answer contained in the prediction (normalised substring): a lenient accuracy that
/// tolerates the long answers an LLM gives; reported next to EM and F1.
pub fn contains_gold(pred: &str, golds: &[String]) -> f64 {
    let p = format!(" {} ", normalize(pred));
    golds
        .iter()
        .any(|g| {
            let n = normalize(g);
            !n.is_empty() && p.contains(&format!(" {n} "))
        }) as u8 as f64
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn normalisation_drops_articles_and_punctuation() {
        assert_eq!(normalize("The  Eiffel-Tower!"), "eiffel tower");
    }

    #[test]
    fn em_f1_and_containment() {
        let g = vec!["Eiffel Tower".to_string(), "La tour Eiffel".to_string()];
        assert_eq!(exact_match("the eiffel tower", &g), 1.0);
        assert_eq!(exact_match("tower", &g), 0.0);
        assert!((f1("eiffel", &g) - 2.0 / 3.0).abs() < 1e-9);
        assert_eq!(contains_gold("It is the Eiffel Tower in Paris.", &g), 1.0);
        assert_eq!(contains_gold("Eiffelish", &g), 0.0);
    }
}
