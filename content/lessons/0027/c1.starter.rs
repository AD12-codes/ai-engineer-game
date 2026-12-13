// Lesson 27, challenge 1: the error enum that thiserror would write for you.
// Replace each todo!() with your code. Keep the signatures as they are.

use std::fmt;

/// One passage returned by ragdocs.
#[derive(Debug, Clone, PartialEq)]
struct Hit {
    chunk_id: String,
    title: String,
    source: String,
    text: String,
    score: f32,
}

/// What ragdocs sent back: an HTTP status and the hits.
#[derive(Debug, Clone, PartialEq)]
struct Response {
    status: u16,
    hits: Vec<Hit>,
}

/// Stands in for reqwest::Error: the request never got an answer.
#[derive(Debug, Clone, PartialEq)]
struct TransportError(String);

impl fmt::Display for TransportError {
    fn fmt(&self, f: &mut fmt::Formatter) -> fmt::Result {
        write!(f, "{}", self.0)
    }
}

/// Stands in for the HTTP client. Tests pass fakes.
trait Backend {
    fn post_search(&self, query: &str, k: u32) -> Result<Response, TransportError>;
}

/// Every way a tool of this server can fail.
#[derive(Debug, PartialEq)]
enum ToolError {
    BadK(u32),
    Http(TransportError),
    Status(u16),
}

// What #[error("...")] generates: the message of each variant.
impl fmt::Display for ToolError {
    fn fmt(&self, f: &mut fmt::Formatter) -> fmt::Result {
        todo!("match self and write!(f, ...) one message per variant")
    }
}

// What #[from] generates: the conversion that ? calls.
impl From<TransportError> for ToolError {
    fn from(error: TransportError) -> Self {
        todo!("wrap the error in the Http variant")
    }
}

/// The text the model sees for a list of hits. (You wrote this in the lesson.)
fn render(hits: &[Hit]) -> String {
    if hits.is_empty() {
        return "No results.".to_string();
    }
    let mut out = String::new();
    for (i, hit) in hits.iter().enumerate() {
        out.push_str(&format!(
            "[{}] {} ({}) score={:.2}\nsource: {}\n{}\n\n",
            i + 1,
            hit.title,
            hit.chunk_id,
            hit.score,
            hit.source,
            hit.text
        ));
    }
    out.trim_end().to_string()
}

/// Validate k, ask the backend, check the status.
fn search(backend: &dyn Backend, query: &str, k: u32) -> Result<Vec<Hit>, ToolError> {
    todo!("BadK before any call, ? on the backend call, Status for a non-2xx answer")
}

/// The tool boundary: the typed error becomes text for the model.
fn search_docs(backend: &dyn Backend, query: &str, k: u32) -> Result<String, String> {
    todo!("search, then render on success or the error's message on failure")
}
