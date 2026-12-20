//! `harness retrieve`: our pipelines (BM25, dense, FrugalGraph and its ablations) write the same
//! contexts.jsonl that the Python black-box pipelines write, so one answer stage serves all.
use crate::{load_chunks, load_embeddings_f32, load_queries};
use anyhow::{Context, Result};
use frugal::bm25::Bm25;
use frugal::graph::CsrGraph;
use frugal::knn::knn_edges;
use frugal::lexical::{lexical_edges, LexConfig};
use frugal::ppr::{personalized_pagerank, PprConfig};
use frugal::provenance::provenance_edges;
use frugal::retrieve::{khop_scores, top_by_cosine, top_k_scores};
use std::io::Write;
use std::path::PathBuf;

pub struct RetrieveArgs {
    pub pipeline: String,
    pub name: Option<String>,
    pub chunks: PathBuf,
    pub embeddings: Option<PathBuf>,
    pub queries: PathBuf,
    pub qembeddings: Option<PathBuf>,
    pub dim: usize,
    pub top: usize,
    pub k: usize,
    pub min_cos: f64,
    pub lex_k: usize,
    pub layers: String,
    pub layer_weights: String,
    pub walk: String,
    pub seeds: usize,
    pub prov_group: usize,
    pub out: PathBuf,
}

#[derive(serde::Serialize)]
struct CtxChunk<'a> {
    doc_id: &'a str,
    title: &'a str,
    score: f64,
}

#[derive(serde::Serialize)]
struct CtxLine<'a> {
    qid: &'a str,
    pipeline: &'a str,
    chunks: Vec<CtxChunk<'a>>,
    context: String,
    retrieve_ms: f64,
}

fn parse_list<T: std::str::FromStr>(s: &str) -> Result<Vec<T>>
where
    T::Err: std::fmt::Display,
{
    s.split(',')
        .filter(|x| !x.trim().is_empty())
        .map(|x| x.trim().parse::<T>().map_err(|e| anyhow::anyhow!("parse {x:?}: {e}")))
        .collect()
}

pub fn cmd_retrieve(a: RetrieveArgs) -> Result<()> {
    let chunks = load_chunks(&a.chunks)?;
    let queries = load_queries(&a.queries)?;
    let label = a.name.clone().unwrap_or_else(|| a.pipeline.clone());
    let needs_dense = a.pipeline != "bm25";
    let (emb, qemb) = if needs_dense {
        let e = load_embeddings_f32(a.embeddings.as_ref().context("--embeddings required")?, a.dim)?;
        let q = load_embeddings_f32(a.qembeddings.as_ref().context("--qembeddings required")?, a.dim)?;
        anyhow::ensure!(e.len() == chunks.len(), "chunks {} != embeddings {}", chunks.len(), e.len());
        anyhow::ensure!(q.len() == queries.len(), "queries {} != qembeddings {}", queries.len(), q.len());
        (e, q)
    } else {
        (Vec::new(), Vec::new())
    };

    let t_build = std::time::Instant::now();
    let bm25 = (a.pipeline == "bm25")
        .then(|| Bm25::new(&chunks.iter().map(|c| c.text.clone()).collect::<Vec<_>>(), 1.2, 0.75));
    let mut graph: Option<CsrGraph> = None;
    let layer_weights: Vec<f64> = parse_list(&a.layer_weights)?;
    if a.pipeline == "frugal" {
        let layers: Vec<u8> = parse_list(&a.layers)?;
        let mut edges = Vec::new();
        if layers.contains(&0) {
            edges.extend(knn_edges(&emb, a.k, a.min_cos));
        }
        if layers.contains(&1) {
            let tok_path = std::env::var("BGE_TOKENIZER_JSON")
                .map(PathBuf::from)
                .unwrap_or_else(|_| PathBuf::from("data/bge_tokenizer/tokenizer.json"));
            let tok = tokenizers::Tokenizer::from_file(&tok_path)
                .map_err(|e| anyhow::anyhow!("load tokenizer {tok_path:?}: {e}"))?;
            let texts: Vec<String> = chunks.iter().map(|c| c.text.clone()).collect();
            let cfg = LexConfig { max_df_frac: 0.05, k: a.lex_k, top_terms: 10 };
            edges.extend(lexical_edges(&texts, &tok, &cfg));
        }
        if layers.contains(&2) {
            edges.extend(provenance_edges(&chunks, a.prov_group));
        }
        graph = Some(CsrGraph::from_edges(chunks.len(), &edges));
    } else if a.pipeline != "dense" && a.pipeline != "bm25" {
        anyhow::bail!("unknown pipeline {:?} (bm25 | dense | frugal)", a.pipeline);
    }
    let build_s = t_build.elapsed().as_secs_f64();

    let mut ppr = PprConfig::default();
    ppr.layer_weights = layer_weights.clone();
    let mut out = std::io::BufWriter::new(std::fs::File::create(&a.out)?);
    for (qi, (qid, qtext)) in queries.iter().enumerate() {
        let t0 = std::time::Instant::now();
        let ranked: Vec<(usize, f64)> = match a.pipeline.as_str() {
            "bm25" => {
                let s = bm25.as_ref().unwrap().scores(qtext);
                top_k_scores(&s, a.top, &[]).into_iter().map(|i| (i, s[i])).collect()
            }
            "dense" => top_by_cosine(&qemb[qi], &emb, a.top),
            _ => {
                let g = graph.as_ref().unwrap();
                let seeds = top_by_cosine(&qemb[qi], &emb, a.seeds);
                let s = match a.walk.as_str() {
                    "ppr" => personalized_pagerank(g, &seeds, &ppr),
                    "khop" => khop_scores(g, &seeds, &layer_weights),
                    w => anyhow::bail!("unknown walk {w:?} (ppr | khop)"),
                };
                top_k_scores(&s, a.top, &[]).into_iter().map(|i| (i, s[i])).collect()
            }
        };
        let context = ranked
            .iter()
            .map(|&(i, _)| chunks[i].text.as_str())
            .collect::<Vec<_>>()
            .join("\n\n");
        let line = CtxLine {
            qid,
            pipeline: &label,
            chunks: ranked
                .iter()
                .map(|&(i, s)| CtxChunk { doc_id: &chunks[i].doc_id, title: &chunks[i].title, score: s })
                .collect(),
            context,
            retrieve_ms: t0.elapsed().as_secs_f64() * 1e3,
        };
        serde_json::to_writer(&mut out, &line)?;
        writeln!(&mut out)?;
    }
    out.flush()?;
    println!(
        "retrieve[{label}]: {} queries, {} chunks, build {build_s:.1}s{} -> {:?}",
        queries.len(),
        chunks.len(),
        graph.as_ref().map(|g| format!(", {} edges", g.num_edges())).unwrap_or_default(),
        a.out
    );
    Ok(())
}
