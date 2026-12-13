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
    let largest = logits.iter().copied().fold(f32::NEG_INFINITY, f32::max);
    let exps: Vec<f32> = logits.iter().map(|x| ((x - largest) / temperature).exp()).collect();
    let sum: f32 = exps.iter().sum();
    exps.iter().map(|e| e / sum).collect()
}

/// Pick an index from a random number `u` in 0..1: the first index whose running total exceeds `u`.
fn sample(probs: &[f32], u: f32) -> u32 {
    let mut total: f32 = 0.0;
    for (i, p) in probs.iter().enumerate() {
        total += *p;
        if total > u {
            return i as u32;
        }
    }
    (probs.len() - 1) as u32
}

/// Choose the next token: greedy at temperature 0 or below, otherwise sample.
fn pick(logits: &[f32], temperature: f32, u: f32) -> u32 {
    if temperature <= 0.0 {
        argmax(logits)
    } else {
        sample(&softmax(logits, temperature), u)
    }
}
