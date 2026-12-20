mod answer;
mod metrics;
mod retrieval;

use anyhow::{Context, Result};
use clap::{Parser, Subcommand};
use frugal::corpus::{chunk_docs, load_jsonl, Chunk};
use frugal::graph::CsrGraph;
use frugal::knn::{cosine, knn_edges};
use frugal::lexical::{lexical_edges, LexConfig};
use frugal::ppr::{personalized_pagerank, PprConfig};
use frugal::retrieve::{top_by_cosine, top_k_scores};
use std::io::Write;
use std::path::PathBuf;

#[derive(Parser)]
struct Cli {
    #[command(subcommand)]
    cmd: Cmd,
}

#[derive(Subcommand)]
enum Cmd {
    Prepare {
        #[arg(long)]
        corpus: PathBuf,
        #[arg(long, default_value = "chunks.jsonl")]
        out: PathBuf,
        #[arg(long)]
        limit: Option<usize>,
        #[arg(long, default_value_t = 1800)]
        size: usize,
        #[arg(long, default_value_t = 200)]
        overlap: usize,
    },
    Smoke {
        #[arg(long)]
        chunks: PathBuf,
        #[arg(long)]
        embeddings: PathBuf,
        #[arg(long, default_value_t = 384)]
        dim: usize,
        #[arg(long, default_value_t = 8)]
        k: usize,
        #[arg(long, default_value_t = 0.35)]
        min_cos: f64,
        #[arg(long, default_value_t = 5)]
        smoke_queries: usize,
        #[arg(long, default_value_t = 3)]
        seeds: usize,
        #[arg(long, default_value_t = 5)]
        top: usize,
    },
    Query {
        #[arg(long)]
        chunks: PathBuf,
        #[arg(long)]
        embeddings: PathBuf,
        #[arg(long)]
        queries: PathBuf,
        #[arg(long)]
        qembeddings: PathBuf,
        #[arg(long, default_value_t = 384)]
        dim: usize,
        #[arg(long, default_value_t = 8)]
        k: usize,
        #[arg(long, default_value_t = 0.35)]
        min_cos: f64,
        #[arg(long, default_value_t = 5)]
        lex_k: usize,
        #[arg(long, default_value_t = 3)]
        seeds: usize,
        #[arg(long, default_value_t = 5)]
        top: usize,
        #[arg(long, default_value = "1,1")]
        layer_weights: String,
        #[arg(long)]
        limit_queries: Option<usize>,
        #[arg(long)]
        contriever: Option<PathBuf>,
        #[arg(long)]
        qid: Option<String>,
    },
    /// Our pipelines (bm25 | dense | frugal) -> contexts.jsonl (same format as the Python pipelines).
    Retrieve {
        #[arg(long)]
        pipeline: String,
        /// Label written to contexts.jsonl (e.g. frugal_A+B); default = pipeline.
        #[arg(long)]
        name: Option<String>,
        #[arg(long)]
        chunks: PathBuf,
        #[arg(long)]
        embeddings: Option<PathBuf>,
        #[arg(long)]
        queries: PathBuf,
        #[arg(long)]
        qembeddings: Option<PathBuf>,
        #[arg(long, default_value_t = 384)]
        dim: usize,
        #[arg(long, default_value_t = 5)]
        top: usize,
        #[arg(long, default_value_t = 8)]
        k: usize,
        #[arg(long, default_value_t = 0.35)]
        min_cos: f64,
        #[arg(long, default_value_t = 5)]
        lex_k: usize,
        /// Multiplex layers to build: 0 = kNN-embedding, 1 = lexical, 2 = provenance.
        #[arg(long, default_value = "0,1,2")]
        layers: String,
        #[arg(long, default_value = "1,1,1")]
        layer_weights: String,
        /// ppr | khop (ablation A2)
        #[arg(long, default_value = "ppr")]
        walk: String,
        #[arg(long, default_value_t = 3)]
        seeds: usize,
        #[arg(long, default_value_t = 8)]
        prov_group: usize,
        #[arg(long)]
        out: PathBuf,
    },
    /// Answer + judge through the cost proxy for every (pipeline, question, seed) in contexts.jsonl.
    Answer {
        #[arg(long)]
        contexts: PathBuf,
        /// queries.jsonl with gold answers: {"_id", "text", "answers": [...]}
        #[arg(long)]
        queries: PathBuf,
        #[arg(long)]
        out: PathBuf,
        #[arg(long)]
        corpus: String,
        #[arg(long, env = "PROXY_BASE_URL", default_value = "http://127.0.0.1:8090/v1")]
        base_url: String,
        #[arg(long, env = "LLM_API_KEY")]
        key: String,
        #[arg(long, env = "LLM_MODEL", default_value = "glm-5-2")]
        model: String,
        #[arg(long)]
        judge_model: Option<String>,
        #[arg(long, default_value_t = 5)]
        seeds: usize,
        #[arg(long, default_value_t = 8)]
        concurrency: usize,
        /// Context budget in characters, equal for every pipeline (parity).
        #[arg(long, default_value_t = 6000)]
        ctx_chars: usize,
        #[arg(long)]
        limit: Option<usize>,
    },
}

fn write_chunks(path: &PathBuf, chunks: &[Chunk]) -> Result<()> {
    let mut w = std::fs::File::create(path)?;
    for c in chunks {
        serde_json::to_writer(&mut w, c)?;
        writeln!(&mut w)?;
    }
    Ok(())
}

#[derive(serde::Deserialize)]
struct QueryItem {
    #[serde(rename = "_id")]
    id: String,
    #[serde(default)]
    text: String,
}

fn load_queries(path: &PathBuf) -> Result<Vec<(String, String)>> {
    let mut out = Vec::new();
    for line in std::fs::read_to_string(path)?.lines() {
        if line.trim().is_empty() {
            continue;
        }
        let q: QueryItem = serde_json::from_str(line)?;
        out.push((q.id, q.text));
    }
    Ok(out)
}

fn load_chunks(path: &PathBuf) -> Result<Vec<Chunk>> {
    let mut chunks = Vec::new();
    for line in std::fs::read_to_string(path)?.lines() {
        if !line.trim().is_empty() {
            chunks.push(serde_json::from_str(line)?);
        }
    }
    Ok(chunks)
}

fn load_embeddings_f32(path: &PathBuf, dim: usize) -> Result<Vec<Vec<f64>>> {
    let bytes = std::fs::read(path)?;
    anyhow::ensure!(
        bytes.len() % (dim * 4) == 0,
        "embedding file size not multiple of dim*4"
    );
    let n = bytes.len() / (dim * 4);
    let mut out = Vec::with_capacity(n);
    for i in 0..n {
        let mut v = Vec::with_capacity(dim);
        for j in 0..dim {
            let off = (i * dim + j) * 4;
            let mut b = [0u8; 4];
            b.copy_from_slice(&bytes[off..off + 4]);
            v.push(f32::from_le_bytes(b) as f64);
        }
        out.push(v);
    }
    Ok(out)
}

fn cmd_prepare(
    corpus: PathBuf,
    out: PathBuf,
    limit: Option<usize>,
    size: usize,
    overlap: usize,
) -> Result<()> {
    let mut docs = load_jsonl(&corpus).with_context(|| format!("load {corpus:?}"))?;
    if let Some(n) = limit {
        docs.truncate(n);
    }
    let chunks = chunk_docs(&docs, size, overlap);
    write_chunks(&out, &chunks)?;
    println!(
        "prepare: {} docs -> {} chunks (size {size}, overlap {overlap}) -> {out:?}",
        docs.len(),
        chunks.len()
    );
    Ok(())
}

fn cmd_smoke(args: SmokeArgs) -> Result<()> {
    let chunks = load_chunks(&args.chunks)?;
    let embeddings = load_embeddings_f32(&args.embeddings, args.dim)?;
    anyhow::ensure!(
        chunks.len() == embeddings.len(),
        "chunks {} != embeddings {}",
        chunks.len(),
        embeddings.len()
    );

    let t0 = std::time::Instant::now();
    let edges = knn_edges(&embeddings, args.k, args.min_cos);
    let graph = CsrGraph::from_edges(embeddings.len(), &edges);
    let t_build = t0.elapsed();

    let step = (chunks.len() / args.smoke_queries).max(1);
    let mut hit_at_1 = 0usize;
    let mut n_queries = 0usize;
    for qi in (0..chunks.len()).step_by(step).take(args.smoke_queries) {
        n_queries += 1;
        let seed_rank = top_by_cosine(&embeddings[qi], &embeddings, args.seeds + 1);
        let seeds: Vec<(usize, f64)> = seed_rank
            .into_iter()
            .filter(|&(i, _)| i != qi)
            .take(args.seeds)
            .collect();
        let cfg = PprConfig::default();
        let scores = personalized_pagerank(&graph, &seeds, &cfg);
        let top = top_k_scores(&scores, args.top, &[qi]);
        let same_doc = top
            .iter()
            .filter(|&&i| chunks[i].title == chunks[qi].title)
            .count();
        if !top.is_empty() && chunks[top[0]].title == chunks[qi].title {
            hit_at_1 += 1;
        }
        println!(
            "q[{}] doc={} '{}' -> top: {} (same-doc: {}/{})",
            qi,
            chunks[qi].doc_id,
            truncate(&chunks[qi].text, 40),
            top.iter()
                .map(|&i| chunks[i].doc_id.clone())
                .collect::<Vec<_>>()
                .join(","),
            same_doc,
            args.top
        );
        println!(
            "    seeds: {}",
            seeds
                .iter()
                .map(|&(i, s)| format!("{}({:.3})", chunks[i].doc_id, s))
                .collect::<Vec<_>>()
                .join(" ")
        );
    }
    let avg_seed_cos: f64 = (0..chunks.len())
        .map(|i| cosine(&embeddings[i], &embeddings[(i + 1) % chunks.len()]))
        .sum::<f64>()
        / chunks.len() as f64;
    println!(
            "\nsmoke: {} chunks, {} edges (kNN k={} min_cos={}), build {:?}, queries: {}, hit@1(same-title): {}/{}",
            chunks.len(),
            graph.num_edges(),
            args.k,
            args.min_cos,
            t_build,
            n_queries,
            hit_at_1,
            n_queries
        );
    println!("sanity: mean cosine of adjacent-chunk pairs (should be low): {avg_seed_cos:.4}");
    Ok(())
}

struct SmokeArgs {
    chunks: PathBuf,
    embeddings: PathBuf,
    dim: usize,
    k: usize,
    min_cos: f64,
    smoke_queries: usize,
    seeds: usize,
    top: usize,
}

struct QueryArgs {
    chunks: PathBuf,
    embeddings: PathBuf,
    queries: PathBuf,
    qembeddings: PathBuf,
    dim: usize,
    k: usize,
    min_cos: f64,
    lex_k: usize,
    seeds: usize,
    top: usize,
    layer_weights: String,
    limit_queries: Option<usize>,
    contriever: Option<PathBuf>,
    qid: Option<String>,
}

fn cmd_query(args: QueryArgs) -> Result<()> {
    let chunks = load_chunks(&args.chunks)?;
    let embeddings = load_embeddings_f32(&args.embeddings, args.dim)?;
    anyhow::ensure!(chunks.len() == embeddings.len());
    let queries = load_queries(&args.queries)?;
    let qembeddings = load_embeddings_f32(&args.qembeddings, args.dim)?;
    anyhow::ensure!(queries.len() == qembeddings.len());

    let tok_path = std::env::var("BGE_TOKENIZER_JSON")
        .map(PathBuf::from)
        .unwrap_or_else(|_| PathBuf::from("data/bge_tokenizer/tokenizer.json"));
    let tokenizer = tokenizers::Tokenizer::from_file(&tok_path)
        .map_err(|e| anyhow::anyhow!("load tokenizer {tok_path:?}: {e}"))?;

    let t0 = std::time::Instant::now();
    let mut edges = knn_edges(&embeddings, args.k, args.min_cos);
    let n_embed_edges = edges.len();
    let texts: Vec<String> = chunks.iter().map(|c| c.text.clone()).collect();
    let lex_cfg = LexConfig {
        max_df_frac: 0.05,
        k: args.lex_k,
        top_terms: 10,
    };
    edges.extend(lexical_edges(&texts, &tokenizer, &lex_cfg));
    let graph = CsrGraph::from_edges(chunks.len(), &edges);
    let t_build = t0.elapsed();

    let layer_weights: Vec<f64> = args
        .layer_weights
        .split(',')
        .map(|s| s.trim().parse::<f64>())
        .collect::<std::result::Result<Vec<_>, _>>()
        .context("parse layer weights")?;
    let mut ppr_cfg = PprConfig::default();
    ppr_cfg.layer_weights = layer_weights;

    let contriever: Option<std::collections::HashMap<String, Vec<String>>> = args
        .contriever
        .map(|p| -> Result<_> {
            let raw = std::fs::read_to_string(&p)?;
            let parsed: std::collections::HashMap<String, std::collections::HashMap<String, f64>> =
                serde_json::from_str(&raw)?;
            Ok(parsed
                .into_iter()
                .map(|(qid, docs)| {
                    let mut d: Vec<(String, f64)> = docs.into_iter().collect();
                    d.sort_by(|a, b| b.1.partial_cmp(&a.1).unwrap_or(std::cmp::Ordering::Equal));
                    (qid, d.into_iter().map(|(id, _)| id).collect())
                })
                .collect())
        })
        .transpose()?;

    let selected: Vec<usize> = match &args.qid {
        Some(id) => queries
            .iter()
            .enumerate()
            .filter(|(_, (qid, _))| qid == id)
            .map(|(i, _)| i)
            .collect(),
        None => {
            let n_q = args
                .limit_queries
                .unwrap_or(queries.len())
                .min(queries.len());
            let step = (queries.len() / n_q).max(1);
            (0..queries.len()).step_by(step).take(n_q).collect()
        }
    };
    let n_q = selected.len();
    let mut agreement: Vec<f64> = Vec::new();
    for qi in selected {
        let (qid, qtext) = &queries[qi];
        let seed_rank = top_by_cosine(&qembeddings[qi], &embeddings, args.seeds);
        let seeds: Vec<(usize, f64)> = seed_rank.into_iter().take(args.seeds).collect();
        let scores = personalized_pagerank(&graph, &seeds, &ppr_cfg);
        let top = top_k_scores(&scores, args.top, &[]);
        let top_docs: Vec<String> = top.iter().map(|&i| chunks[i].doc_id.clone()).collect();
        if let Some(rank_map) = &contriever {
            if let Some(c_top) = rank_map.get(qid) {
                let c5: std::collections::HashSet<&String> = c_top.iter().take(args.top).collect();
                let hits = top_docs.iter().filter(|d| c5.contains(d)).count();
                agreement.push(hits as f64 / args.top as f64);
            }
        }
        println!(
            "[{qid}] {qtext:?}\n  -> {}",
            top.iter()
                .map(|&i| format!("{}({})", chunks[i].doc_id, truncate(&chunks[i].title, 40)))
                .collect::<Vec<_>>()
                .join(", ")
        );
    }
    println!(
        "\nquery: {} chunks, embed-edges {n_embed_edges} + lex-edges (k={}), build {:?}, layer weights {:?}, queries {n_q}",
        chunks.len(),
        args.lex_k,
        t_build,
        ppr_cfg.layer_weights
    );
    if !agreement.is_empty() {
        let mean = agreement.iter().sum::<f64>() / agreement.len() as f64;
        println!(
            "top-{} doc agreement with contriever top-{}: mean {:.3} over {} comparable queries",
            args.top,
            args.top,
            mean,
            agreement.len()
        );
    }
    Ok(())
}

fn main() -> Result<()> {
    let cli = Cli::parse();
    match cli.cmd {
        Cmd::Prepare {
            corpus,
            out,
            limit,
            size,
            overlap,
        } => cmd_prepare(corpus, out, limit, size, overlap),
        Cmd::Smoke {
            chunks,
            embeddings,
            dim,
            k,
            min_cos,
            smoke_queries,
            seeds,
            top,
        } => cmd_smoke(SmokeArgs {
            chunks,
            embeddings,
            dim,
            k,
            min_cos,
            smoke_queries,
            seeds,
            top,
        }),
        Cmd::Retrieve {
            pipeline, name, chunks, embeddings, queries, qembeddings, dim, top, k, min_cos,
            lex_k, layers, layer_weights, walk, seeds, prov_group, out,
        } => retrieval::cmd_retrieve(retrieval::RetrieveArgs {
            pipeline, name, chunks, embeddings, queries, qembeddings, dim, top, k, min_cos,
            lex_k, layers, layer_weights, walk, seeds, prov_group, out,
        }),
        Cmd::Answer {
            contexts, queries, out, corpus, base_url, key, model, judge_model, seeds,
            concurrency, ctx_chars, limit,
        } => answer::cmd_answer(answer::AnswerArgs {
            contexts, queries, out, corpus, base_url, key, model, judge_model, seeds,
            concurrency, ctx_chars, limit,
        }),
        Cmd::Query {
            chunks,
            embeddings,
            queries,
            qembeddings,
            dim,
            k,
            min_cos,
            lex_k,
            seeds,
            top,
            layer_weights,
            limit_queries,
            contriever,
            qid,
        } => cmd_query(QueryArgs {
            chunks,
            embeddings,
            queries,
            qembeddings,
            dim,
            k,
            min_cos,
            lex_k,
            seeds,
            top,
            layer_weights,
            limit_queries,
            contriever,
            qid,
        }),
    }
}

fn truncate(s: &str, n: usize) -> String {
    s.chars().take(n).collect()
}
