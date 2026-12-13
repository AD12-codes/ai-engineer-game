// Lesson 6, challenge 2: compare floats with a tolerance, and write one generic function.

/// True when a and b differ by less than 1e-6.
fn close(a: f32, b: f32) -> bool {
    todo!("the absolute difference, compared with 1e-6")
}

/// True when both slices have the same length and every matching pair is close.
fn all_close(a: &[f32], b: &[f32]) -> bool {
    todo!("check the lengths, then every pair")
}

/// The largest item, or None for an empty slice.
fn largest<T: PartialOrd>(items: &[T]) -> Option<&T> {
    todo!("start with the first item, then keep whichever is larger")
}
