/// True when a and b differ by less than 1e-6.
fn close(a: f32, b: f32) -> bool {
    (a - b).abs() < 1e-6
}

/// True when both slices have the same length and every matching pair is close.
fn all_close(a: &[f32], b: &[f32]) -> bool {
    a.len() == b.len() && a.iter().zip(b).all(|(x, y)| close(*x, *y))
}

/// The largest item, or None for an empty slice.
fn largest<T: PartialOrd>(items: &[T]) -> Option<&T> {
    let mut best = match items.first() {
        Some(item) => item,
        None => return None,
    };
    for item in items {
        if item > best {
            best = item;
        }
    }
    Some(best)
}
