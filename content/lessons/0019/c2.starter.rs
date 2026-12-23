// Lesson 19, challenge 2: at most `in_flight` calls at once, answers in the order of the texts.
// Replace the todo!() body. Everything else is given.

use std::sync::Arc;
use std::thread;

/// One text in, one vector out: the shape of one request to Titan.
/// `Send + Sync` promises the compiler it is safe to share between threads.
pub trait EmbedOne: Send + Sync {
    fn embed_one(&self, text: String) -> Result<Vec<f32>, String>;
}

/// At most `in_flight` calls at once, and the vectors in the order of the texts.
fn embed_many(model: Arc<dyn EmbedOne>, texts: Vec<String>, in_flight: usize) -> Result<Vec<Vec<f32>>, String> {
    todo!("for each group of texts.chunks(in_flight): spawn a thread per text, join them in order, stop at the first error")
}
