// Lesson 36, challenge 2: from scores to a chosen token.
// Replace each todo!() with your code. Keep the signatures as they are.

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

/// Scores to probabilities that add up to 1. A lower temperature makes the top score dominate.
fn softmax(logits: &[f32], temperature: f32) -> Vec<f32> {
    todo!("subtract the largest logit, divide by temperature, exp, then divide by the sum")
}

/// Pick an index from a random number `u` in 0..1: the first index whose running total exceeds `u`.
fn sample(probs: &[f32], u: f32) -> u32 {
    todo!("keep a running total of the probabilities and compare it with u")
}

/// Choose the next token: greedy at temperature 0 or below, otherwise sample.
fn pick(logits: &[f32], temperature: f32, u: f32) -> u32 {
    todo!("argmax when temperature <= 0.0, else sample from softmax")
}
