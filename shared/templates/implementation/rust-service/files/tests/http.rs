//! The HTTP interface end to end, over a real socket, with the standard library as the client.

use std::io::{Read, Write};

async fn get(path: &'static str) -> String {
    let cfg = {{pkg}}::Config::from_lookup(|k| (k == "{{env}}_ADDR").then(|| "127.0.0.1:0".into())).unwrap();
    let listener = tokio::net::TcpListener::bind(cfg.addr).await.unwrap();
    let addr = listener.local_addr().unwrap();
    tokio::spawn(async move { axum::serve(listener, {{pkg}}::app(&cfg)).await.unwrap() });
    tokio::task::spawn_blocking(move || {
        let mut s = std::net::TcpStream::connect(addr).unwrap();
        write!(s, "GET {path} HTTP/1.1\r\nHost: test\r\nConnection: close\r\n\r\n").unwrap();
        let mut out = String::new();
        s.read_to_string(&mut out).unwrap();
        out
    })
    .await
    .unwrap()
}

#[tokio::test]
async fn health_is_ok_with_security_headers() {
    let r = get("/health").await.to_ascii_lowercase();
    assert!(r.starts_with("http/1.1 200"), "{r}");
    assert!(r.contains("x-content-type-options: nosniff"));
    assert!(r.contains("content-security-policy:"));
    assert!(r.contains("x-request-id:"));
    assert!(r.contains("\"status\":\"ok\""));
}

#[tokio::test]
async fn unknown_path_is_404() {
    assert!(get("/nope").await.starts_with("HTTP/1.1 404"));
}
