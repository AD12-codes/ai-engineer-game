/// Multiply matching positions and add the results.
fn dot(a: &[f32], b: &[f32]) -> f32 {
    let mut sum = 0.0;
    for i in 0..a.len() {
        sum += a[i] * b[i];
    }
    sum
}

/// The length of a vector: the square root of the sum of its squares.
fn norm(a: &[f32]) -> f32 {
    dot(a, a).sqrt()
}

/// 1 for the same direction, 0 for a right angle, -1 for opposite.
fn cosine(a: &[f32], b: &[f32]) -> f32 {
    dot(a, b) / (norm(a) * norm(b))
}
