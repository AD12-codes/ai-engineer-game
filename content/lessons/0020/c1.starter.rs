// Lesson 20, challenge 1: one error type for every handler, and the /rerank handler.
// Replace the three todo!() bodies. Everything else is given.

use std::sync::Arc;
use std::thread;

/// Stands in for tokio::task::JoinError: the blocking task panicked.
#[derive(Debug, PartialEq)]
pub struct JoinError(pub String);

/// Stands in for `tokio::task::spawn_blocking(f).await`: runs `f` on another
/// thread and waits for it. Err means the task panicked.
fn run_blocking<T, F>(f: F) -> Result<T, JoinError>
where
    F: FnOnce() -> T + Send + 'static,
    T: Send + 'static,
{
    thread::spawn(f).join().map_err(|_| JoinError("task panicked".to_string()))
}

#[derive(Debug, PartialEq)]
pub enum ApiError {
    /// The caller sent something we refuse. Their fault: 400.
    BadRequest(String),
    /// The model failed. Our fault: 500.
    Model(String),
    /// The blocking task panicked. Our fault: 500.
    Task(JoinError),
}

impl ApiError {
    /// The one place that turns an error into HTTP: (status code, message for the
    /// `{"error": ...}` body). In the real service this is `impl IntoResponse`.
    fn into_response(self) -> (u16, String) {
        todo!("match on self: 400 with the caller's message, or 500 with a fixed message")
    }
}

/// Lets `?` turn a JoinError into an ApiError without a map_err.
impl From<JoinError> for ApiError {
    fn from(err: JoinError) -> Self {
        todo!("wrap the JoinError in the right variant")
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
    todo!("check the query, short-cut empty documents, run the model with run_blocking, use ? twice")
}
