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
        match self {
            ApiError::BadRequest(msg) => (400, msg),
            ApiError::Model(msg) => {
                eprintln!("model error: {msg}");
                (500, "model failed".to_string())
            }
            ApiError::Timeout(err) => {
                eprintln!("timeout: {err:?}");
                (504, "model timed out".to_string())
            }
        }
    }
}

/// Lets `?` turn a timeout into an ApiError without a map_err.
impl From<Elapsed> for ApiError {
    fn from(err: Elapsed) -> Self {
        ApiError::Timeout(err)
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
    if req.query.trim().is_empty() {
        return Err(ApiError::BadRequest("query must not be empty".to_string()));
    }
    if req.documents.is_empty() {
        return Ok(RerankResponse { scores: vec![] });
    }
    let reranker = state.reranker.clone();
    let scores = with_limit(UPSTREAM_LIMIT, move || reranker.rerank(&req.query, req.documents))? // Elapsed -> ApiError::Timeout, through the From impl
        .map_err(ApiError::Model)?;
    Ok(RerankResponse { scores })
}
