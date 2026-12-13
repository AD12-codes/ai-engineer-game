use std::sync::Arc;
use std::thread;

const BAD_REQUEST: u16 = 400;
const INTERNAL_SERVER_ERROR: u16 = 500;

/// Anything that can turn texts into vectors.
/// `Send + Sync` promises the compiler it is safe to share between threads.
pub trait Embedder: Send + Sync {
    fn embed(&self, texts: Vec<String>) -> Result<Vec<Vec<f32>>, String>;
}

pub const DIM: usize = 384;

/// Not a real model: a repeatable vector made from the bytes of the text.
pub struct FakeEmbedder;

impl Embedder for FakeEmbedder {
    fn embed(&self, texts: Vec<String>) -> Result<Vec<Vec<f32>>, String> {
        Ok(texts.iter().map(|t| fake_vector(t)).collect())
    }
}

fn fake_vector(text: &str) -> Vec<f32> {
    let mut v = vec![0.0_f32; DIM];
    for (i, byte) in text.bytes().enumerate() {
        v[(i * 31 + byte as usize) % DIM] += 1.0;
    }
    let norm = v.iter().map(|x| x * x).sum::<f32>().sqrt();
    if norm > 0.0 {
        for x in &mut v {
            *x /= norm;
        }
    }
    v
}

/// Everything a handler may need. Cloned for every request, so it must be cheap
/// to clone: an Arc clone only bumps a counter, the model itself is never copied.
#[derive(Clone)]
struct AppState {
    embedder: Arc<dyn Embedder>,
}

#[derive(Debug)]
struct EmbedRequest {
    texts: Vec<String>,
}

#[derive(Debug)]
struct EmbedResponse {
    vectors: Vec<Vec<f32>>,
}

/// The handler: a request in, a response or (status, message) out.
fn embed(state: AppState, req: EmbedRequest) -> Result<EmbedResponse, (u16, String)> {
    if req.texts.is_empty() {
        return Err((BAD_REQUEST, "texts must not be empty".to_string()));
    }
    let embedder = state.embedder.clone();
    // The model is CPU work. Run it on another thread, as spawn_blocking does,
    // and wait for the result.
    let vectors = thread::spawn(move || embedder.embed(req.texts))
        .join()
        .map_err(|_| (INTERNAL_SERVER_ERROR, "embedding task panicked".to_string()))?
        .map_err(|e| (INTERNAL_SERVER_ERROR, e))?;
    Ok(EmbedResponse { vectors })
}
