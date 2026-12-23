use std::sync::Arc;
use std::thread;

/// One text in, one vector out: the shape of one request to Titan.
/// `Send + Sync` promises the compiler it is safe to share between threads.
pub trait EmbedOne: Send + Sync {
    fn embed_one(&self, text: String) -> Result<Vec<f32>, String>;
}

/// At most `in_flight` calls at once, and the vectors in the order of the texts.
fn embed_many(model: Arc<dyn EmbedOne>, texts: Vec<String>, in_flight: usize) -> Result<Vec<Vec<f32>>, String> {
    let mut vectors = Vec::with_capacity(texts.len());
    for group in texts.chunks(in_flight) {
        // Start the whole group. Each thread owns a handle to the model and its own text.
        let handles: Vec<_> = group
            .iter()
            .cloned()
            .map(|text| {
                let model = model.clone();
                thread::spawn(move || model.embed_one(text))
            })
            .collect();
        // Join in the order of starting: that is the order of the texts.
        let results: Vec<_> = handles.into_iter().map(|handle| handle.join()).collect();
        for result in results {
            let vector = result.map_err(|_| "embedding task panicked".to_string())??;
            vectors.push(vector);
        }
    }
    Ok(vectors)
}
