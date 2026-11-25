//! Adapter: logging, configuration, listener, graceful shutdown.

use std::process::ExitCode;

#[tokio::main]
async fn main() -> ExitCode {
    // One JSON object per line; level from RUST_LOG (default info). No secrets are ever logged.
    tracing_subscriber::fmt()
        .json()
        .with_env_filter(
            tracing_subscriber::EnvFilter::try_from_default_env().unwrap_or_else(|_| "info".into()),
        )
        .init();
    let cfg = match {{pkg}}::Config::from_env() {
        Ok(c) => c,
        Err(e) => {
            tracing::error!(error = %e, "invalid configuration");
            return ExitCode::from(2);
        }
    };
    let listener = match tokio::net::TcpListener::bind(cfg.addr).await {
        Ok(l) => l,
        Err(e) => {
            tracing::error!(error = %e, addr = %cfg.addr, "cannot listen");
            return ExitCode::FAILURE;
        }
    };
    tracing::info!(addr = %cfg.addr, "listening");
    let served = axum::serve(listener, {{pkg}}::app(&cfg))
        .with_graceful_shutdown({{pkg}}::shutdown_signal())
        .await;
    match served {
        Ok(()) => ExitCode::SUCCESS,
        Err(e) => {
            tracing::error!(error = %e, "server error");
            ExitCode::FAILURE
        }
    }
}
