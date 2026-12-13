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
        match self {
            ApiError::BadRequest(msg) => (400, msg),
            ApiError::Model(msg) => {
                eprintln!("model error: {msg}");
                (500, "model failed".to_string())
            }
            ApiError::Task(err) => {
                eprintln!("task error: {err:?}");
                (500, "internal error".to_string())
            }
        }
    }
}

/// Lets `?` turn a JoinError into an ApiError without a map_err.
impl From<JoinError> for ApiError {
    fn from(err: JoinError) -> Self {
        ApiError::Task(err)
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
    let scores = run_blocking(move || reranker.rerank(&req.query, req.documents))? // JoinError -> ApiError::Task, through the From impl
        .map_err(ApiError::Model)?;
    Ok(RerankResponse { scores })
}
