use std::sync::{Arc, Mutex};
use std::thread;

/// Anything that can turn texts into vectors. Note the `&self`.
pub trait Embedder: Send + Sync {
    fn embed(&self, texts: Vec<String>) -> Result<Vec<Vec<f32>>, String>;
}

/// Stands in for fastembed's TextEmbedding: its embed needs `&mut self`.
pub struct TinyModel {
    calls: usize,
}

impl TinyModel {
    pub fn embed(&mut self, texts: Vec<String>) -> Result<Vec<Vec<f32>>, String> {
        self.calls += 1;
        if texts.iter().any(|t| t.is_empty()) {
            return Err("cannot embed an empty text".to_string());
        }
        Ok(texts.iter().map(|t| tiny_vector(t)).collect())
    }
}

/// Two numbers per text: how many bytes it has, and their sum.
fn tiny_vector(text: &str) -> Vec<f32> {
    vec![text.len() as f32, text.bytes().map(|b| b as f32).sum()]
}

/// The lesson's FastEmbedder in miniature.
pub struct SharedModel {
    // embed() needs `&mut self`, but the trait only gives us `&self`.
    // A Mutex hands out one mutable borrow at a time, checked at run time.
    model: Mutex<TinyModel>,
}

impl SharedModel {
    pub fn new() -> Self {
        Self { model: Mutex::new(TinyModel { calls: 0 }) }
    }

    /// How many times the model has been called so far.
    pub fn calls(&self) -> usize {
        match self.model.lock() {
            Ok(model) => model.calls,
            Err(poisoned) => poisoned.into_inner().calls,
        }
    }
}

impl Embedder for SharedModel {
    fn embed(&self, texts: Vec<String>) -> Result<Vec<Vec<f32>>, String> {
        let mut model = self.model.lock().map_err(|_| "model lock poisoned".to_string())?;
        model.embed(texts)
    }
}

/// Embed every batch on its own thread. Results come back in the order of `batches`.
fn embed_batches(embedder: Arc<dyn Embedder>, batches: Vec<Vec<String>>) -> Vec<Result<Vec<Vec<f32>>, String>> {
    let mut handles = Vec::new();
    for batch in batches {
        let embedder = embedder.clone();
        handles.push(thread::spawn(move || embedder.embed(batch)));
    }
    let mut results = Vec::new();
    for handle in handles {
        let result = match handle.join() {
            Ok(result) => result,
            Err(_) => Err("embedding task panicked".to_string()),
        };
        results.push(result);
    }
    results
}
