//! Local gate of work F (PLAN.md Wpis 4): same seeds, same walk, only the passage graph differs.
//! Usage: gate <data/gate> <tokenizer.json> <out_dir>
use std::collections::{BTreeMap, HashMap, HashSet};
use std::fs;
use std::io::Write;
use std::path::Path;

use frugal::bm25::Bm25;
use frugal::knn::knn_edges;
use frugal::lexical::{lexical_edges, LexConfig};

const SETS: [&str; 3] = ["hotpotqa", "2wikimultihopqa", "musique"];
const SEEDS: usize = 5;
const TEMP: f64 = 0.05;
const ITERS: usize = 50;
const ANCHOR_W: f64 = 30.0;
const SHUFFLE_SEEDS: [u64; 3] = [1, 2, 3];
const B: usize = 10_000;

struct Rng(u64);
impl Rng {
    fn new(seed: u64) -> Self {
        Rng(seed.wrapping_mul(0x9E37_79B9_7F4A_7C15) | 1)
    }
    fn below(&mut self, n: usize) -> usize {
        self.0 ^= self.0 << 13;
        self.0 ^= self.0 >> 7;
        self.0 ^= self.0 << 17;
        (self.0 % n as u64) as usize
    }
}

/// Passage graph: either direct weighted edges or passage-entity incidences (p, e, w) where w
/// weights the entity -> passage step.
#[derive(Clone)]
struct Edges {
    n_right: usize,
    bipartite: bool,
    list: Vec<(usize, usize, f64)>,
}

struct Walk {
    /// passage -> (node, transition probability); node is a passage or an entity
    fwd: Vec<Vec<(usize, f64)>>,
    /// entity -> (passage, probability); empty for passage graphs
    back: Vec<Vec<(usize, f64)>>,
}

fn normalise(rows: &mut [Vec<(usize, f64)>]) {
    for r in rows {
        let s: f64 = r.iter().map(|x| x.1).sum();
        r.iter_mut().for_each(|x| x.1 /= s);
    }
}

impl Walk {
    fn new(n: usize, g: &Edges) -> Self {
        let mut fwd = vec![Vec::new(); n];
        let mut back = vec![Vec::new(); if g.bipartite { g.n_right } else { 0 }];
        for &(a, b, w) in &g.list {
            if g.bipartite {
                fwd[a].push((b, 1.0));
                back[b].push((a, w));
            } else {
                fwd[a].push((b, w));
                fwd[b].push((a, w));
            }
        }
        normalise(&mut fwd);
        normalise(&mut back);
        Walk { fwd, back }
    }

    /// x_{t+1} = (1-d) u + d (x_t T + dangling u), from x_0 = u.
    fn run(&self, u: &[f64], d: f64, iters: usize) -> Vec<f64> {
        let mut x = u.to_vec();
        let mut mid = vec![0.0; self.back.len()];
        for _ in 0..iters {
            let mut next = vec![0.0; u.len()];
            let mut dangling = 0.0;
            mid.iter_mut().for_each(|v| *v = 0.0);
            for (p, row) in self.fwd.iter().enumerate() {
                if x[p] == 0.0 {
                    continue;
                }
                if row.is_empty() {
                    dangling += x[p];
                    continue;
                }
                let target = if self.back.is_empty() { &mut next } else { &mut mid };
                for &(v, pr) in row {
                    target[v] += x[p] * pr;
                }
            }
            for (e, row) in self.back.iter().enumerate() {
                if mid[e] != 0.0 {
                    for &(p, pr) in row {
                        next[p] += mid[e] * pr;
                    }
                }
            }
            for i in 0..u.len() {
                x[i] = (1.0 - d) * u[i] + d * (next[i] + dangling * u[i]);
            }
        }
        x
    }
}

/// Degree-preserving double-edge swaps: no multi-edges, no self-loops; weights stay with the
/// edge (with the entity end in the bipartite case).
fn shuffle(g: &Edges, seed: u64) -> Edges {
    let mut out = g.clone();
    let m = out.list.len();
    let key = |a: usize, b: usize, bi: bool| if bi || a < b { (a, b) } else { (b, a) };
    let mut have: HashSet<(usize, usize)> = out.list.iter().map(|&(a, b, _)| key(a, b, g.bipartite)).collect();
    let mut rng = Rng::new(seed);
    let (mut done, mut tries) = (0, 0);
    while m > 1 && done < 10 * m && tries < 100 * m {
        tries += 1;
        let (i, j) = (rng.below(m), rng.below(m));
        if i == j {
            continue;
        }
        let (a, b, wi) = out.list[i];
        let (mut c, mut d, wj) = out.list[j];
        if !g.bipartite && rng.below(2) == 1 {
            std::mem::swap(&mut c, &mut d);
        }
        // bipartite: (a,b),(c,d) -> (c,b),(a,d); passage graph: -> (a,d),(c,b)
        let (n1, n2) = if g.bipartite { ((c, b), (a, d)) } else { ((a, d), (c, b)) };
        if !g.bipartite && (n1.0 == n1.1 || n2.0 == n2.1) {
            continue;
        }
        let (k1, k2) = (key(n1.0, n1.1, g.bipartite), key(n2.0, n2.1, g.bipartite));
        if k1 == k2 || have.contains(&k1) || have.contains(&k2) {
            continue;
        }
        have.remove(&key(a, b, g.bipartite));
        have.remove(&key(c, d, g.bipartite));
        have.insert(k1);
        have.insert(k2);
        out.list[i] = (n1.0, n1.1, wi);
        out.list[j] = (n2.0, n2.1, wj);
        done += 1;
    }
    eprintln!("    shuffle seed {seed}: {done} swaps / {m} edges");
    out
}

fn base_title(t: &str) -> String {
    let t = t.to_lowercase();
    let t = match t.find(" (") {
        Some(i) if t.ends_with(')') => t[..i].to_string(),
        _ => t,
    };
    t.split_whitespace().collect::<Vec<_>>().join(" ")
}

fn entity_edges(titles: &[String], ents: &[Vec<String>], anchors: bool) -> Edges {
    let mut df: BTreeMap<&str, usize> = BTreeMap::new();
    for row in ents {
        for e in row {
            *df.entry(e).or_insert(0) += 1;
        }
    }
    let id: HashMap<&str, usize> = df.iter().filter(|x| *x.1 >= 2).enumerate().map(|(i, x)| (*x.0, i)).collect();
    let mut list = Vec::new();
    for (p, row) in ents.iter().enumerate() {
        let full = titles[p].to_lowercase().split_whitespace().collect::<Vec<_>>().join(" ");
        let base = base_title(&titles[p]);
        for e in row {
            if let Some(&i) = id.get(e.as_str()) {
                let w = if anchors && (*e == full || *e == base) { ANCHOR_W } else { 1.0 };
                list.push((p, i, w));
            }
        }
    }
    Edges { n_right: id.len(), bipartite: true, list }
}

fn passage_edges(mut e: Vec<(usize, usize, f64, u8)>) -> Edges {
    e.sort_by_key(|x| (x.0, x.1)); // frugal returns HashMap order
    let list = e.into_iter().filter(|x| x.2 > 0.0).map(|(a, b, w, _)| (a, b, w)).collect();
    Edges { n_right: 0, bipartite: false, list }
}

fn jsonl(path: &Path) -> Vec<serde_json::Value> {
    fs::read_to_string(path)
        .unwrap_or_else(|e| panic!("{}: {e}", path.display()))
        .lines()
        .map(|l| serde_json::from_str(l).unwrap())
        .collect()
}

fn f32s(path: &Path, n: usize) -> Vec<Vec<f64>> {
    let b = fs::read(path).unwrap();
    assert_eq!(b.len() % (4 * n), 0);
    let dim = b.len() / 4 / n;
    b.chunks(4 * dim)
        .map(|r| r.chunks(4).map(|c| f32::from_le_bytes(c.try_into().unwrap()) as f64).collect())
        .collect()
}

fn rank(score: &[f64], dense: &[f64]) -> Vec<usize> {
    let mut i: Vec<usize> = (0..score.len()).collect();
    i.sort_by(|&a, &b| score[b].total_cmp(&score[a]).then(dense[b].total_cmp(&dense[a])).then(a.cmp(&b)));
    i.truncate(50);
    i
}

fn recall(top: &[usize], gold: &[usize], k: usize) -> f64 {
    gold.iter().filter(|g| top.iter().take(k).any(|t| t == *g)).count() as f64 / gold.len() as f64
}

/// Reciprocal rank fusion (k = 60) of two ranked lists, ties by dense score.
fn rrf(a: &[usize], b: &[usize], dense: &[f64]) -> Vec<usize> {
    let mut s = vec![0.0; dense.len()];
    for list in [a, b] {
        for (r, &i) in list.iter().enumerate() {
            s[i] += 1.0 / (61.0 + r as f64);
        }
    }
    rank(&s, dense)
}

/// Dense scores lifted so that reranked passages come first, in reranker order.
fn rr_score(rr: &[usize], dense: &[f64]) -> Vec<f64> {
    let mut s = dense.to_vec();
    for (r, &i) in rr.iter().enumerate() {
        s[i] = 100.0 - r as f64;
    }
    s
}

/// Apply f to every query index on all cores, keeping order.
fn par<T: Send, F: Fn(usize) -> T + Sync>(n: usize, f: F) -> Vec<T> {
    let cores = std::thread::available_parallelism().map_or(1, |x| x.get());
    let size = n.div_ceil(cores);
    std::thread::scope(|s| {
        let f = &f;
        let hs: Vec<_> = (0..cores)
            .map(|c| s.spawn(move || (c * size..((c + 1) * size).min(n)).map(f).collect::<Vec<T>>()))
            .collect();
        hs.into_iter().flat_map(|h| h.join().unwrap()).collect()
    })
}

/// Paired mean difference with a percentile bootstrap interval at 1 - alpha.
fn diff_ci(a: &[f64], b: &[f64], alpha: f64) -> (f64, f64, f64) {
    let d: Vec<f64> = a.iter().zip(b).map(|(x, y)| x - y).collect();
    let n = d.len();
    let mut rng = Rng::new(2026);
    let mut m: Vec<f64> = (0..B).map(|_| (0..n).map(|_| d[rng.below(n)]).sum::<f64>() / n as f64).collect();
    m.sort_by(|x, y| x.total_cmp(y));
    let q = |p: f64| m[((p * B as f64) as usize).min(B - 1)];
    (d.iter().sum::<f64>() / n as f64, q(alpha / 2.0), q(1.0 - alpha / 2.0))
}

fn mean(v: &[f64]) -> f64 {
    v.iter().sum::<f64>() / v.len() as f64
}

fn main() {
    let args: Vec<String> = std::env::args().collect();
    let (data, out) = (Path::new(&args[1]), Path::new(&args[3]));
    let tok = tokenizers::Tokenizer::from_file(&args[2]).unwrap();
    fs::create_dir_all(out).unwrap();
    let mut per_q = fs::File::create(out.join("per_question.csv")).unwrap();
    writeln!(per_q, "set,system,question,r5,r10").unwrap();
    let mut summary = fs::File::create(out.join("summary.csv")).unwrap();
    writeln!(summary, "set,system,r5,r10").unwrap();
    let mut contrasts = fs::File::create(out.join("contrasts.csv")).unwrap();
    writeln!(contrasts, "set,graph,versus,diff_r5,lo,hi").unwrap();
    let mut passed: BTreeMap<&str, usize> = BTreeMap::new();

    for set in SETS {
        eprintln!("{set}");
        let dir = data.join(set);
        let ps = jsonl(&dir.join("passages.jsonl"));
        let titles: Vec<String> = ps.iter().map(|p| p["title"].as_str().unwrap().into()).collect();
        let texts: Vec<String> = ps.iter().map(|p| p["text"].as_str().unwrap().into()).collect();
        let qs = jsonl(&dir.join("queries.jsonl"));
        let n = ps.len();
        let nq = qs.len();
        let emb = f32s(&dir.join("emb.f32"), n);
        let qemb = f32s(&dir.join("qemb.f32"), nq);
        let gold: Vec<Vec<usize>> = qs
            .iter()
            .map(|q| q["gold"].as_array().unwrap().iter().map(|x| x.as_u64().unwrap() as usize).collect())
            .collect();
        let dense: Vec<Vec<f64>> = par(nq, |q| {
            emb.iter().map(|e| e.iter().zip(&qemb[q]).map(|(a, b)| a * b).sum()).collect()
        });
        let seeds: Vec<Vec<f64>> = par(nq, |q| {
            let top = rank(&dense[q], &dense[q]);
            let best = dense[q][top[0]];
            let mut u = vec![0.0; n];
            for &i in &top[..SEEDS] {
                u[i] = ((dense[q][i] - best) / TEMP).exp();
            }
            let s: f64 = u.iter().sum();
            u.iter_mut().for_each(|x| *x /= s);
            u
        });

        let mut res: BTreeMap<String, (Vec<f64>, Vec<f64>)> = BTreeMap::new();
        let score = |tops: Vec<Vec<usize>>| -> (Vec<f64>, Vec<f64>) {
            (
                tops.iter().zip(&gold).map(|(t, g)| recall(t, g, 5)).collect(),
                tops.iter().zip(&gold).map(|(t, g)| recall(t, g, 10)).collect(),
            )
        };
        res.insert("dense".into(), score(par(nq, |q| rank(&dense[q], &dense[q]))));
        let bm = Bm25::new(&texts, 1.2, 0.75);
        res.insert("bm25".into(), score(par(nq, |q| rank(&bm.scores(qs[q]["text"].as_str().unwrap()), &dense[q]))));
        let rr: Vec<Vec<usize>> = jsonl(&dir.join("rerank.jsonl"))
            .iter()
            .map(|r| r.as_array().unwrap().iter().map(|x| x.as_u64().unwrap() as usize).collect())
            .collect();
        res.insert("rerank".into(), score(rr.clone()));

        let ents: Vec<Vec<String>> = jsonl(&dir.join("ents.jsonl"))
            .into_iter()
            .map(|v| serde_json::from_value(v).unwrap())
            .collect();
        eprintln!("  building graphs");
        let graphs: Vec<(&str, Edges)> = vec![
            ("ner", entity_edges(&titles, &ents, false)),
            ("ner_anchor", entity_edges(&titles, &ents, true)),
            ("knn", passage_edges(knn_edges(&emb, 8, 0.0))),
            ("lex", passage_edges(lexical_edges(&texts, &tok, &LexConfig::default()))),
        ];
        if args.get(4).is_some_and(|a| a == "explore") {
            // Post hoc, after the failed gate: development only, never confirmatory.
            let dtop: Vec<Vec<usize>> = par(nq, |q| rank(&dense[q], &dense[q]));
            let btop: Vec<Vec<usize>> = par(nq, |q| rank(&bm.scores(qs[q]["text"].as_str().unwrap()), &dense[q]));
            res.insert("rrf(rerank,dense)".into(), score(par(nq, |q| rrf(&rr[q], &dtop[q], &dense[q]))));
            res.insert("rrf(rerank,bm25)".into(), score(par(nq, |q| rrf(&rr[q], &btop[q], &dense[q]))));
            let rseeds: Vec<Vec<f64>> = (0..nq)
                .map(|q| {
                    let mut u = vec![0.0; n];
                    let h: f64 = (1..=SEEDS).map(|r| 1.0 / r as f64).sum();
                    for (r, &i) in rr[q].iter().take(SEEDS).enumerate() {
                        u[i] = 1.0 / (r + 1) as f64 / h;
                    }
                    u
                })
                .collect();
            for (name, g) in &graphs {
                let real = vec![Walk::new(n, g)];
                let shuf: Vec<Walk> = SHUFFLE_SEEDS.iter().map(|&s| Walk::new(n, &shuffle(g, s))).collect();
                for (tag, ws) in [("", &real), ("_shuf", &shuf)] {
                    let mut acc: BTreeMap<&str, (Vec<f64>, Vec<f64>)> = BTreeMap::new();
                    for w in ws.iter() {
                        let dg: Vec<Vec<usize>> = par(nq, |q| rank(&w.run(&seeds[q], 0.5, 1), &dense[q]));
                        let rg: Vec<Vec<usize>> = par(nq, |q| rank(&w.run(&rseeds[q], 0.5, 1), &rr_score(&rr[q], &dense[q])));
                        let vs: [(&str, Vec<Vec<usize>>); 3] = [
                            ("rrf(rerank,graph)", par(nq, |q| rrf(&rr[q], &dg[q], &dense[q]))),
                            ("expand_rerank", rg.clone()),
                            ("rrf(rerank,expand)", par(nq, |q| rrf(&rr[q], &rg[q], &dense[q]))),
                        ];
                        for (v, tops) in vs {
                            let (a, b) = score(tops);
                            let e = acc.entry(v).or_insert_with(|| (vec![0.0; nq], vec![0.0; nq]));
                            for q in 0..nq {
                                e.0[q] += a[q] / ws.len() as f64;
                                e.1[q] += b[q] / ws.len() as f64;
                            }
                        }
                    }
                    for (v, r) in acc {
                        res.insert(format!("{name}{tag}:{v}"), r);
                    }
                }
            }
            // Control without a graph: the same mixing, but mass from seed i goes to the
            // neighbours of the query "question + passage i" (scripts/hop2.py).
            let h2 = jsonl(&dir.join("hop2.jsonl"));
            for k in [1usize, 3, 8, 20] {
                let tops: Vec<Vec<usize>> = par(nq, |q| {
                    let mut x: Vec<f64> = rseeds[q].iter().map(|u| 0.5 * u).collect();
                    for (r, &i) in rr[q].iter().take(SEEDS).enumerate() {
                        let row: Vec<(usize, f64)> = h2[q][r].as_array().unwrap()[..k]
                            .iter()
                            .map(|v| (v[0].as_u64().unwrap() as usize, v[1].as_f64().unwrap()))
                            .collect();
                        let w: Vec<f64> = row.iter().map(|v| ((v.1 - row[0].1) / TEMP).exp()).collect();
                        let z: f64 = w.iter().sum();
                        for (v, w) in row.iter().zip(&w) {
                            x[v.0] += 0.5 * rseeds[q][i] * w / z;
                        }
                    }
                    rank(&x, &rr_score(&rr[q], &dense[q]))
                });
                res.insert(format!("hop2_k{k}:expand_rerank"), score(tops));
            }
            for g in ["ner", "ner_anchor", "lex"] {
                for k in [1, 3, 8, 20] {
                    let (a, b) = (&res[&format!("{g}:expand_rerank")], &res[&format!("hop2_k{k}:expand_rerank")]);
                    for (metric, x, y) in [("r5", &a.0, &b.0), ("r10", &a.1, &b.1)] {
                        let (m, lo, hi) = diff_ci(x, y, 0.05);
                        writeln!(contrasts, "{set},{g},hop2_k{k}_{metric},{m:.4},{lo:.4},{hi:.4}").unwrap();
                    }
                }
            }
            for (sys, (r5, r10)) in &res {
                writeln!(summary, "{set},{sys},{:.4},{:.4}", mean(r5), mean(r10)).unwrap();
                if sys != "rerank" {
                    let (m, lo, hi) = diff_ci(r5, &res["rerank"].0, 0.05);
                    writeln!(contrasts, "{set},{sys},rerank,{m:.4},{lo:.4},{hi:.4}").unwrap();
                }
            }
            continue;
        }

        // (label, damping, iterations)
        let walks = [("ppr", 0.5, ITERS), ("hop1", 0.5, 1), ("ppr_d07", 0.7, ITERS), ("ppr_d085", 0.85, ITERS)];
        for (name, g) in &graphs {
            eprintln!("  {name}: {} edges, {} entities", g.list.len(), g.n_right);
            let mut variants = vec![(name.to_string(), vec![Walk::new(n, g)])];
            variants.push((format!("{name}_shuf"), SHUFFLE_SEEDS.iter().map(|&s| Walk::new(n, &shuffle(g, s))).collect()));
            for (label, ws) in &variants {
                for (wl, d, it) in walks {
                    let (mut r5, mut r10) = (vec![0.0; nq], vec![0.0; nq]);
                    for w in ws {
                        let (a, b) = score(par(nq, |q| rank(&w.run(&seeds[q], d, it), &dense[q])));
                        for q in 0..nq {
                            r5[q] += a[q] / ws.len() as f64;
                            r10[q] += b[q] / ws.len() as f64;
                        }
                    }
                    res.insert(format!("{label}:{wl}"), (r5, r10));
                }
            }
        }

        for (sys, (r5, r10)) in &res {
            writeln!(summary, "{set},{sys},{:.4},{:.4}", mean(r5), mean(r10)).unwrap();
            for q in 0..nq {
                writeln!(per_q, "{set},{sys},{},{:.4},{:.4}", qs[q]["id"].as_str().unwrap(), r5[q], r10[q]).unwrap();
            }
        }
        for (name, _) in &graphs {
            for (wl, _, _) in walks {
                let a = &res[&format!("{name}:{wl}")].0;
                let mut both = true;
                for (vs, key) in [("shuffled", format!("{name}_shuf:{wl}")), ("rerank", "rerank".to_string()), ("dense", "dense".to_string())] {
                    let (m, lo, hi) = diff_ci(a, &res[&key].0, 0.0125);
                    writeln!(contrasts, "{set},{name}:{wl},{vs},{m:.4},{lo:.4},{hi:.4}").unwrap();
                    if vs != "dense" {
                        both &= lo > 0.0;
                    }
                }
                if wl == "ppr" {
                    *passed.entry(name).or_insert(0) += both as usize;
                }
            }
        }
    }
    if args.get(4).is_some_and(|a| a == "explore") {
        return;
    }
    println!("sets passed per graph (PPR, d=0.5): {passed:?}");
    println!("GATE: {}", if passed.values().any(|&c| c >= 2) { "PASS" } else { "FAIL" });
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn one_step_reaches_neighbour_only_and_keeps_mass() {
        let g = Edges { n_right: 0, bipartite: false, list: vec![(0, 1, 1.0), (1, 2, 1.0)] };
        let w = Walk::new(4, &g);
        let u = [1.0, 0.0, 0.0, 0.0];
        assert_eq!(w.run(&u, 0.5, 1), vec![0.5, 0.5, 0.0, 0.0]);
        let x = w.run(&u, 0.5, 50);
        assert!(x[2] > 0.0 && x[3] == 0.0);
        assert!((x.iter().sum::<f64>() - 1.0).abs() < 1e-9);
    }

    #[test]
    fn anchor_weight_pulls_walk_to_title_passage() {
        let titles: Vec<String> = ["Paris (band)", "A", "B"].map(String::from).into();
        let ents = vec![vec!["paris".to_string()]; 3];
        let w = Walk::new(3, &entity_edges(&titles, &ents, true));
        let x = w.run(&[0.0, 1.0, 0.0], 0.5, 1);
        assert!(x[0] > 10.0 * x[2], "{x:?}");
    }

    #[test]
    fn shuffle_preserves_degrees() {
        for bipartite in [false, true] {
            let list: Vec<_> = (0..40).map(|i| (i, if bipartite { i % 7 } else { (i + 1) % 40 }, 1.0)).collect();
            let g = Edges { n_right: 7, bipartite, list };
            let s = shuffle(&g, 1);
            let deg = |e: &Edges| {
                let mut d = BTreeMap::new();
                for &(a, b, _) in &e.list {
                    *d.entry((false, a)).or_insert(0) += 1;
                    *d.entry((e.bipartite, b)).or_insert(0) += 1;
                }
                d
            };
            assert_eq!(deg(&g), deg(&s));
            let pairs: HashSet<_> = s.list.iter().map(|&(a, b, _)| (a.min(if bipartite { a } else { b }), b.max(if bipartite { b } else { a }))).collect();
            assert_eq!(pairs.len(), s.list.len());
            assert_ne!(g.list, s.list);
        }
    }
}
