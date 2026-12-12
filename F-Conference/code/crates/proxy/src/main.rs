use anyhow::{Context, Result};
use proxy::server::{build_router, ProxyState};
use std::sync::Arc;

fn env_or(key: &str, default: &str) -> String {
    std::env::var(key).unwrap_or_else(|_| default.to_string())
}

#[tokio::main]
async fn main() -> Result<()> {
    tracing_subscriber::fmt::init();
    let upstream = env_or("LLM_BASE_URL", "http://127.0.0.1:9999")
        .trim_end_matches('/')
        .trim_end_matches("/v1")
        .trim_end_matches('/')
        .to_string();
    let api_key = env_or("LLM_API_KEY", "");
    let csv_path = std::path::PathBuf::from(env_or("PROXY_CSV", "usage.csv"));
    let addr = env_or("PROXY_ADDR", "127.0.0.1:8080");

    let state = Arc::new(ProxyState::new(upstream, api_key, csv_path));
    let app = build_router(state);
    let listener = tokio::net::TcpListener::bind(&addr)
        .await
        .with_context(|| format!("bind {addr}"))?;
    tracing::info!("cost proxy listening on {addr}");
    axum::serve(listener, app).await?;
    Ok(())
}
