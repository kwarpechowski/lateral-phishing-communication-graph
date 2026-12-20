use crate::{Stage, UsageLog, UsageRecord};
use axum::body::Bytes;
use axum::extract::{Path, State};
use axum::http::{HeaderMap, Method, StatusCode};
use axum::response::Response;
use axum::routing::any;
use axum::Router;
use serde_json::Value;
use std::path::PathBuf;
use std::sync::{Arc, Mutex};
use std::time::{SystemTime, UNIX_EPOCH};

pub struct ProxyState {
    pub log: Mutex<UsageLog>,
    pub upstream: String,
    pub api_key: String,
    pub csv_path: PathBuf,
    pub client: reqwest::Client,
}

impl ProxyState {
    pub fn new(upstream: String, api_key: String, csv_path: PathBuf) -> Self {
        ProxyState {
            log: Mutex::new(UsageLog::default()),
            upstream,
            api_key,
            csv_path,
            client: reqwest::Client::new(),
        }
    }
}

fn stage_of(headers: &HeaderMap) -> Stage {
    match headers
        .get("x-bench-stage")
        .and_then(|v| v.to_str().ok())
        .map(|s| s.to_ascii_lowercase())
    {
        Some(s) if s == "index" => Stage::Index,
        Some(s) if s == "update" => Stage::Update,
        _ => Stage::Query,
    }
}

fn parse_bench_key(raw: &str) -> Option<(Stage, String, String)> {
    let rest = raw.strip_prefix("bench:")?;
    let mut parts = rest.splitn(3, ':');
    let stage = match parts.next()?.to_ascii_lowercase().as_str() {
        "index" => Stage::Index,
        "update" => Stage::Update,
        "query" => Stage::Query,
        _ => Stage::Query,
    };
    let pipeline = parts.next()?.to_string();
    let real_key = parts.next()?.to_string();
    if pipeline.is_empty() || real_key.is_empty() {
        return None;
    }
    Some((stage, pipeline, real_key))
}

fn pipeline_of(headers: &HeaderMap) -> String {
    headers
        .get("x-bench-pipeline")
        .and_then(|v| v.to_str().ok())
        .unwrap_or("unknown")
        .to_string()
}

fn epoch_ms() -> u128 {
    SystemTime::now()
        .duration_since(UNIX_EPOCH)
        .map(|d| d.as_millis())
        .unwrap_or(0)
}

/// Serialises CSV appends: concurrent requests would otherwise race on the header check and on
/// interleaved writes (found by the F end-to-end test: two header rows under load).
static CSV_LOCK: Mutex<()> = Mutex::new(());

fn append_csv(path: &PathBuf, rec: &UsageRecord) -> anyhow::Result<()> {
    let _guard = CSV_LOCK.lock().unwrap_or_else(|e| e.into_inner());
    let need_header = !path.exists();
    let mut file = std::fs::OpenOptions::new().create(true).append(true).open(path)?;
    let mut w = csv::WriterBuilder::new()
        .has_headers(false)
        .from_writer(&mut file);
    if need_header {
        w.write_record(&[
            "ts_ms",
            "stage",
            "pipeline",
            "model",
            "prompt_tokens",
            "completion_tokens",
        ])?;
    }
    let stage = match rec.stage {
        Stage::Index => "index",
        Stage::Query => "query",
        Stage::Update => "update",
    };
    let row: Vec<String> = vec![
        epoch_ms().to_string(),
        stage.to_string(),
        rec.pipeline.clone(),
        rec.model.clone(),
        rec.prompt_tokens.to_string(),
        rec.completion_tokens.to_string(),
    ];
    w.write_record(&row)?;
    w.flush()?;
    Ok(())
}

fn build_response(
    status: StatusCode,
    headers: &reqwest::header::HeaderMap,
    body: Bytes,
) -> Response {
    let mut builder = Response::builder().status(status);
    for (name, value) in headers.iter() {
        if name.as_str() == "content-length" || name.as_str() == "transfer-encoding" {
            continue;
        }
        builder = builder.header(name.as_str(), value.as_bytes());
    }
    builder
        .body(axum::body::Body::from(body))
        .unwrap_or_else(|e| {
            Response::builder()
                .status(StatusCode::INTERNAL_SERVER_ERROR)
                .body(axum::body::Body::from(e.to_string()))
                .unwrap()
        })
}

async fn forward(
    State(state): State<Arc<ProxyState>>,
    Path(path): Path<String>,
    method: Method,
    headers: HeaderMap,
    body: Bytes,
) -> Response {
    let url = format!("{}/{}", state.upstream.trim_end_matches('/'), path);
    let Ok(m) = reqwest::Method::from_bytes(method.as_str().as_bytes()) else {
        return build_response(StatusCode::BAD_REQUEST, &Default::default(), Bytes::new());
    };
    let mut req = state.client.request(m, &url).body(body.to_vec());
    for (name, value) in headers.iter() {
        let n = name.as_str();
        if n.starts_with("x-bench-") || n == "host" || n == "content-length" {
            continue;
        }
        if let Ok(v) = reqwest::header::HeaderValue::from_bytes(value.as_bytes()) {
            req = req.header(name.as_str(), v);
        }
    }
    let auth = headers
        .get("authorization")
        .and_then(|v| v.to_str().ok())
        .unwrap_or("");
    let raw_key = auth.strip_prefix("Bearer ").unwrap_or("");
    let bench = parse_bench_key(raw_key);
    let (stage, pipeline, real_key) = match bench {
        Some((s, p, k)) => (Some(s), Some(p), k),
        None => (None, None, state.api_key.clone()),
    };
    let stage = stage.unwrap_or_else(|| stage_of(&headers));
    let pipeline = pipeline.unwrap_or_else(|| pipeline_of(&headers));
    req = req.header("authorization", format!("Bearer {real_key}"));
    let Ok(resp) = req.send().await else {
        return build_response(StatusCode::BAD_GATEWAY, &Default::default(), Bytes::new());
    };
    let status = StatusCode::from_u16(resp.status().as_u16()).unwrap_or(StatusCode::BAD_GATEWAY);
    let resp_headers = resp.headers().clone();
    let Ok(resp_body) = resp.bytes().await else {
        return build_response(StatusCode::BAD_GATEWAY, &Default::default(), Bytes::new());
    };
    let resp_body: Bytes = resp_body.into();

    if let Ok(json) = serde_json::from_slice::<Value>(&resp_body) {
        let usage = &json["usage"];
        let prompt = usage["prompt_tokens"].as_u64().unwrap_or(0);
        let completion = usage["completion_tokens"].as_u64().unwrap_or(0);
        if prompt > 0 || completion > 0 {
            let rec = UsageRecord {
                stage,
                pipeline,
                prompt_tokens: prompt,
                completion_tokens: completion,
                model: json["model"].as_str().unwrap_or("unknown").to_string(),
            };
            if let Ok(mut log) = state.log.lock() {
                log.add(rec.clone());
            }
            if let Err(e) = append_csv(&state.csv_path, &rec) {
                tracing::warn!("csv append failed: {e}");
            }
        }
    }

    build_response(status, &resp_headers, resp_body)
}

async fn not_found() -> Response {
    build_response(StatusCode::NOT_FOUND, &Default::default(), Bytes::new())
}

pub fn build_router(state: Arc<ProxyState>) -> Router {
    Router::new()
        .route("/*path", any(forward))
        .fallback(not_found)
        .with_state(state)
}

#[cfg(test)]
mod tests {
    use super::*;
    use axum::Json;
    use serde_json::json;

    async fn spawn_app(app: Router) -> String {
        let listener = tokio::net::TcpListener::bind("127.0.0.1:0").await.unwrap();
        let addr = listener.local_addr().unwrap();
        tokio::spawn(async move {
            axum::serve(listener, app).await.unwrap();
        });
        format!("http://{addr}")
    }

    #[tokio::test]
    async fn counts_usage_and_appends_csv() {
        let tmp = std::env::temp_dir().join(format!("proxy_test_{}.csv", std::process::id()));
        let _ = std::fs::remove_file(&tmp);

        let upstream = Router::new().route(
            "/v1/chat/completions",
            axum::routing::post(|| async {
                Json(json!({
                    "model": "glm-5.2",
                    "choices": [],
                    "usage": {"prompt_tokens": 100, "completion_tokens": 50}
                }))
            }),
        );
        let upstream_url = spawn_app(upstream).await;

        let state = Arc::new(ProxyState::new(upstream_url, "key".into(), tmp.clone()));
        let proxy_url = spawn_app(build_router(state.clone())).await;

        let client = reqwest::Client::new();
        let resp = client
            .post(format!("{proxy_url}/v1/chat/completions"))
            .header("x-bench-stage", "index")
            .header("x-bench-pipeline", "graphrag")
            .json(&json!({"model": "glm-5.2", "messages": []}))
            .send()
            .await
            .unwrap();
        assert_eq!(resp.status(), reqwest::StatusCode::OK);

        let totals = state.log.lock().unwrap().totals();
        let (calls, pt, ct) = totals[&(Stage::Index, "graphrag".to_string())];
        assert_eq!((calls, pt, ct), (1, 100, 50));

        let csv = std::fs::read_to_string(&tmp).unwrap();
        assert!(csv.contains("index,graphrag,glm-5.2,100,50"), "csv: {csv}");
        let _ = std::fs::remove_file(&tmp);
    }

    #[tokio::test]
    async fn bench_key_overrides_stage_and_pipeline() {
        let tmp = std::env::temp_dir().join(format!("proxy_test_bench_{}.csv", std::process::id()));
        let _ = std::fs::remove_file(&tmp);

        let upstream = Router::new().route(
            "/v1/chat/completions",
            axum::routing::post(|| async {
                Json(json!({"usage": {"prompt_tokens": 7, "completion_tokens": 3}}))
            }),
        );
        let upstream_url = spawn_app(upstream).await;
        let state = Arc::new(ProxyState::new(upstream_url, "realkey".into(), tmp.clone()));
        let proxy_url = spawn_app(build_router(state.clone())).await;

        let client = reqwest::Client::new();
        let resp = client
            .post(format!("{proxy_url}/v1/chat/completions"))
            .bearer_auth("bench:index:lightrag:realkey")
            .json(&json!({}))
            .send()
            .await
            .unwrap();
        assert_eq!(resp.status(), reqwest::StatusCode::OK);

        let totals = state.log.lock().unwrap().totals();
        assert!(totals.contains_key(&(Stage::Index, "lightrag".to_string())));
        let csv = std::fs::read_to_string(&tmp).unwrap();
        assert!(csv.contains("index,lightrag"), "csv: {csv}");
        let _ = std::fs::remove_file(&tmp);
    }

    #[tokio::test]
    async fn unknown_stage_defaults_to_query() {
        let tmp = std::env::temp_dir().join(format!("proxy_test_q_{}.csv", std::process::id()));
        let _ = std::fs::remove_file(&tmp);

        let upstream = Router::new().route(
            "/v1/chat/completions",
            axum::routing::post(|| async {
                Json(json!({"usage": {"prompt_tokens": 10, "completion_tokens": 5}}))
            }),
        );
        let upstream_url = spawn_app(upstream).await;
        let state = Arc::new(ProxyState::new(upstream_url, "key".into(), tmp.clone()));
        let proxy_url = spawn_app(build_router(state.clone())).await;

        let client = reqwest::Client::new();
        client
            .post(format!("{proxy_url}/v1/chat/completions"))
            .header("x-bench-pipeline", "lightrag")
            .json(&json!({}))
            .send()
            .await
            .unwrap();

        let totals = state.log.lock().unwrap().totals();
        assert!(totals.contains_key(&(Stage::Query, "lightrag".to_string())));
        let _ = std::fs::remove_file(&tmp);
    }
}
