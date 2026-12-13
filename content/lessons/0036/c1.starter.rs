// Lesson 36, challenge 1: the generation loop.
// Replace each todo!() with your code. Keep the signatures as they are.

pub struct GenParams {
    pub max_tokens: u32,
    pub temperature: f32,
}

#[derive(Debug, Clone, Copy, PartialEq)]
pub enum FinishReason {
    Stop,   // the model ended its answer, or the consumer asked to stop
    Length, // max_tokens ran out first
}

/// What one generation cost. The text itself went out through the callback.
#[derive(Debug)]
pub struct Generation {
    pub prompt_tokens: u32,
    pub completion_tokens: u32,
    pub finish_reason: FinishReason,
}

/// What the loop needs from a model. The real backend wraps llama.cpp; the tests use a fake.
pub trait Model {
    /// One score per token id in the vocabulary, for the position after `tokens`.
    fn logits(&self, tokens: &[u32]) -> Vec<f32>;
    /// Is this an end-of-generation token?
    fn is_eog(&self, token: u32) -> bool;
    /// The text of one token.
    fn piece(&self, token: u32) -> &str;
}

/// The index of the largest score. On a tie, the lowest index wins.
fn argmax(logits: &[f32]) -> u32 {
    todo!("walk the slice and remember the index of the best score so far")
}

/// Greedy generation: pick the top token, emit it, feed it back, until
/// end-of-generation, a `false` from `on_piece`, or `max_tokens`.
fn generate(
    model: &dyn Model,
    prompt: &[u32],
    params: &GenParams,
    on_piece: &mut dyn FnMut(&str) -> bool,
) -> Generation {
    todo!("loop while completion_tokens < params.max_tokens")
}
