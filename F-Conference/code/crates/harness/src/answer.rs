//! `harness answer`: answer + judge for every (pipeline, question, seed) through the cost proxy.
//! Same answering prompt as work C (exp_gate_r8.answer), same LLM and the same context budget for
//! every pipeline (parity rule, PLAN.md section 3). Resumable: rows already in the output CSV
//! are skipped.
use crate::metrics::{contains_gold, exact_match, f1};
use anyhow::{Context, Result};
use serde_json::{json, Value};
use std::collections::{HashMap, HashSet};
use std::path::PathBuf;
use std::sync::{Arc, Mutex};

pub struct AnswerArgs {
    pub contexts: PathBuf,
    pub queries: PathBuf,
    pub out: PathBuf,
    pub corpus: String,
    pub base_url: String,
    pub key: String,
    pub model: String,
    pub judge_model: Option<String>,
    pub seeds: usize,
    pub concurrency: usize,
    pub ctx_chars: usize,
    pub limit: Option<usize>,
}

pub fn answer_prompt(question: &str, context: &str) -> String {
    format!(
        "Answer the question based on the given contexts. Some sentences in the contexts \
are intentionally irrelevant to the question and have no factual answer contribution.\n\
Do NOT make up an answer if the contexts do not provide the answer.\n\n\
### Question: {question}\n\n### Contexts:\n{context}\n\n### Answer (short, factual):"
    )
}

pub fn judge_prompt(question: &str, golds: &[String], answer: &str) -> String {
    format!(
        "Decide whether the ANSWER correctly answers the QUESTION. The GOLD ANSWERS list \
acceptable answers; accept paraphrases and extra words, reject answers that are wrong, \
missing, or that say the context does not contain the answer.\n\n\
QUESTION: {question}\nGOLD ANSWERS: {}\nANSWER: {answer}\n\n\
Is the ANSWER correct? Reply yes or no only.",
        golds.join(" | ")
    )
}

pub fn truncate_chars(s: &str, n: usize) -> String {
    s.chars().take(n).collect()
}

#[derive(serde::Deserialize)]
struct Q {
    #[serde(rename = "_id")]
    id: String,
    text: String,
    #[serde(default)]
    answers: Vec<String>,
}

#[derive(serde::Deserialize)]
struct Ctx {
    qid: String,
    pipeline: String,
    context: String,
}

async fn chat(
    client: &reqwest::Client,
    base: &str,
    key: &str,
    model: &str,
    system: &str,
    user: &str,
    max_tokens: u32,
    seed: usize,
) -> Result<(String, f64)> {
    let url = format!("{}/chat/completions", base.trim_end_matches('/'));
    let body = json!({
        "model": model, "temperature": 0.1, "max_tokens": max_tokens, "seed": seed,
        "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}],
    });
    let mut last = anyhow::anyhow!("no attempt");
    for attempt in 0..6u32 {
        let t0 = std::time::Instant::now();
        match client.post(&url).bearer_auth(key).json(&body).send().await {
            Ok(r) if r.status().is_success() => {
                let v: Value = r.json().await?;
                let text = v["choices"][0]["message"]["content"].as_str().unwrap_or("").to_string();
                return Ok((text, t0.elapsed().as_secs_f64() * 1e3));
            }
            Ok(r) => {
                let st = r.status();
                last = anyhow::anyhow!("HTTP {st}: {}", r.text().await.unwrap_or_default());
                if !(st.as_u16() == 408 || st.as_u16() == 429 || st.is_server_error()) {
                    return Err(last);
                }
            }
            Err(e) => last = e.into(),
        }
        tokio::time::sleep(std::time::Duration::from_secs(2u64.pow(attempt + 1))).await;
    }
    Err(last)
}

const HEADER: [&str; 11] = [
    "corpus", "pipeline", "qid", "seed", "em", "f1", "contains", "judge", "latency_ms",
    "ctx_chars", "answer",
];

pub fn cmd_answer(a: AnswerArgs) -> Result<()> {
    let queries: HashMap<String, Q> = std::fs::read_to_string(&a.queries)?
        .lines()
        .filter(|l| !l.trim().is_empty())
        .map(|l| serde_json::from_str::<Q>(l).map(|q| (q.id.clone(), q)))
        .collect::<std::result::Result<_, _>>()
        .context("parse queries")?;
    let mut ctxs: Vec<Ctx> = std::fs::read_to_string(&a.contexts)?
        .lines()
        .filter(|l| !l.trim().is_empty())
        .map(serde_json::from_str)
        .collect::<std::result::Result<_, _>>()
        .context("parse contexts")?;
    ctxs.retain(|c| queries.contains_key(&c.qid));
    if let Some(n) = a.limit {
        ctxs.truncate(n);
    }
    let mut done: HashSet<(String, String, usize)> = HashSet::new();
    if a.out.exists() {
        let mut r = csv::Reader::from_path(&a.out)?;
        for rec in r.records() {
            let rec = rec?;
            done.insert((rec[1].to_string(), rec[2].to_string(), rec[3].parse().unwrap_or(0)));
        }
    }
    let need_header = !a.out.exists();
    let file = std::fs::OpenOptions::new().create(true).append(true).open(&a.out)?;
    let writer = Arc::new(Mutex::new(csv::WriterBuilder::new().has_headers(false).from_writer(file)));
    if need_header {
        let mut w = writer.lock().unwrap();
        w.write_record(HEADER)?;
        w.flush()?;
    }
    let jobs: Vec<(Arc<Ctx>, usize)> = ctxs
        .into_iter()
        .map(Arc::new)
        .flat_map(|c| (0..a.seeds).map(move |s| (c.clone(), s)))
        .filter(|(c, s)| !done.contains(&(c.pipeline.clone(), c.qid.clone(), *s)))
        .collect();
    let total = jobs.len();
    println!("answer: {total} (pipeline, question, seed) jobs to go -> {:?}", a.out);
    let queries = Arc::new(queries);
    let a = Arc::new(a);
    let rt = tokio::runtime::Runtime::new()?;
    rt.block_on(async move {
        let client = reqwest::Client::builder()
            .timeout(std::time::Duration::from_secs(300))
            .build()?;
        let sem = Arc::new(tokio::sync::Semaphore::new(a.concurrency));
        let mut set = tokio::task::JoinSet::new();
        for (ctx, seed) in jobs {
            let (client, sem, a, queries, writer) =
                (client.clone(), sem.clone(), a.clone(), queries.clone(), writer.clone());
            set.spawn(async move {
                let _permit = sem.acquire_owned().await?;
                let q = &queries[&ctx.qid];
                let context = truncate_chars(&ctx.context, a.ctx_chars);
                let key = format!("bench:query:{}@{}:{}", ctx.pipeline, a.corpus, a.key);
                let (ans, ms) = chat(&client, &a.base_url, &key, &a.model,
                    "You are a helpful assistant.", &answer_prompt(&q.text, &context), 200, seed).await?;
                let jkey = format!("bench:query:judge@{}:{}", a.corpus, a.key);
                let jm = a.judge_model.clone().unwrap_or_else(|| a.model.clone());
                let (j, _) = chat(&client, &a.base_url, &jkey, &jm, "You are a strict grader.",
                    &judge_prompt(&q.text, &q.answers, &ans), 8, seed).await?;
                let judge = j.trim().to_lowercase().starts_with("yes") as u8;
                let row = vec![
                    a.corpus.clone(), ctx.pipeline.clone(), ctx.qid.clone(), seed.to_string(),
                    exact_match(&ans, &q.answers).to_string(), format!("{:.4}", f1(&ans, &q.answers)),
                    contains_gold(&ans, &q.answers).to_string(), judge.to_string(),
                    format!("{ms:.0}"), context.chars().count().to_string(), ans.replace('\n', " "),
                ];
                let mut w = writer.lock().unwrap();
                w.write_record(&row)?;
                w.flush()?;
                anyhow::Ok(())
            });
        }
        let (mut ok, mut failed) = (0usize, 0usize);
        while let Some(r) = set.join_next().await {
            match r? {
                Ok(()) => ok += 1,
                Err(e) => {
                    failed += 1;
                    eprintln!("job failed: {e}");
                }
            }
            if (ok + failed) % 50 == 0 {
                println!("answer: {}/{total} done ({failed} failed)", ok + failed);
            }
        }
        println!("answer: finished, {ok} ok, {failed} failed (re-run to retry the failed ones)");
        anyhow::Ok(())
    })
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn prompts_carry_question_context_and_golds() {
        let p = answer_prompt("Who?", "ctx text");
        assert!(p.contains("### Question: Who?") && p.contains("ctx text"));
        let j = judge_prompt("Who?", &["A".into(), "B".into()], "It is A");
        assert!(j.contains("GOLD ANSWERS: A | B") && j.contains("ANSWER: It is A"));
        assert_eq!(truncate_chars("zażółć", 3), "zaż");
    }
}
