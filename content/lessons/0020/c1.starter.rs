// Lesson 20, challenge 1: one error type, one place that maps it to HTTP, and `?` with From.
// Replace the three todo!() bodies. Everything else is given.

use std::sync::mpsc;
use std::sync::Arc;
use std::thread;
use std::time::Duration;

/// How long one request may wait for the model before we give up.
const UPSTREAM_LIMIT: Duration = Duration::from_millis(200);

/// Stands in for tokio::time::error::Elapsed: the wait ran out.
#[derive(Debug, PartialEq)]
pub struct Elapsed;

/// Stands in for `tokio::time::timeout(limit, future).await`: runs `f` on another
/// thread and waits for it, but no longer than `limit`. Err means the time ran out.
fn with_limit<T, F>(limit: Duration, f: F) -> Result<T, Elapsed>
where
    F: FnOnce() -> T + Send + 'static,
    T: Send + 'static,
{
    let (sender, receiver) = mpsc::channel();
    thread::spawn(move || {
        let _ = sender.send(f());
    });
    receiver.recv_timeout(limit).map_err(|_| Elapsed)
}

#[derive(Debug, PartialEq)]
pub enum ApiError {
    /// The caller sent something we refuse. Their fault: 400.
    BadRequest(String),
    /// Bedrock answered with an error. Our side: 500.
    Model(String),
    /// Bedrock did not answer in time. Our side: 504.
    Timeout(Elapsed),
}

impl ApiError {
    /// The one place that turns an error into HTTP: (status code, message for the
    /// `{"error": ...}` body). In the real service this is `impl IntoResponse`.
    fn into_response(self) -> (u16, String) {
        todo!("match on self: 400 with the message, 500 \"model failed\", 504 \"model timed out\"")
    }
}

/// Lets `?` turn a timeout into an ApiError without a map_err.
impl From<Elapsed> for ApiError {
    fn from(err: Elapsed) -> Self {
        todo!("wrap the Elapsed in ApiError::Timeout")
    }
}

/// Anything that can score how well each document answers the query.
/// The scores come back in the same order as `documents`.
pub trait Reranker: Send + Sync {
    fn rerank(&self, query: &str, documents: Vec<String>) -> Result<Vec<f32>, String>;
}

/// Not a real model: the share of query words that appear in the document.
pub struct FakeReranker;

impl Reranker for FakeReranker {
    fn rerank(&self, query: &str, documents: Vec<String>) -> Result<Vec<f32>, String> {
        let query = query.to_lowercase();
        let words: Vec<&str> = query.split_whitespace().collect();
        let scores = documents
            .iter()
            .map(|doc| {
                let doc = doc.to_lowercase();
                let hits = words.iter().filter(|w| doc.contains(**w)).count();
                hits as f32 / words.len().max(1) as f32
            })
            .collect();
        Ok(scores)
    }
}

#[derive(Clone)]
struct AppState {
    reranker: Arc<dyn Reranker>,
}

#[derive(Debug)]
struct RerankRequest {
    query: String,
    documents: Vec<String>,
}

#[derive(Debug, PartialEq)]
struct RerankResponse {
    scores: Vec<f32>,
}

/// The handler: a request in, a response or an ApiError out.
fn rerank(state: AppState, req: RerankRequest) -> Result<RerankResponse, ApiError> {
    todo!("refuse a blank query, answer an empty list without calling the model, then with_limit, `?`, map_err, `?`")
}
