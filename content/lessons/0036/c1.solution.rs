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
    let mut best = 0;
    for i in 1..logits.len() {
        if logits[i] > logits[best] {
            best = i;
        }
    }
    best as u32
}

/// Greedy generation: pick the top token, emit it, feed it back, until
/// end-of-generation, a `false` from `on_piece`, or `max_tokens`.
fn generate(
    model: &dyn Model,
    prompt: &[u32],
    params: &GenParams,
    on_piece: &mut dyn FnMut(&str) -> bool,
) -> Generation {
    let mut tokens = prompt.to_vec();
    let mut completion_tokens = 0;
    let mut finish_reason = FinishReason::Length;

    while completion_tokens < params.max_tokens {
        let token = argmax(&model.logits(&tokens));
        if model.is_eog(token) {
            finish_reason = FinishReason::Stop;
            break;
        }
        completion_tokens += 1;
        if !on_piece(model.piece(token)) {
            finish_reason = FinishReason::Stop;
            break;
        }
        tokens.push(token);
    }

    Generation { prompt_tokens: prompt.len() as u32, completion_tokens, finish_reason }
}
