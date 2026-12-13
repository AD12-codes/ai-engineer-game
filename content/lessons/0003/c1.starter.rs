// Lesson 3, challenge 1: vector maths over borrowed slices.
// Replace each todo!() with your code. Keep the signatures as they are.

/// Multiply matching positions and add the results.
fn dot(a: &[f32], b: &[f32]) -> f32 {
    todo!("walk both slices and add up a[i] * b[i]")
}

/// The length of a vector: the square root of the sum of its squares.
fn norm(a: &[f32]) -> f32 {
    todo!("reuse dot")
}

/// 1 for the same direction, 0 for a right angle, -1 for opposite.
fn cosine(a: &[f32], b: &[f32]) -> f32 {
    todo!("dot divided by both norms")
}
