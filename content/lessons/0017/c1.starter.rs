// Lesson 17, challenge 1: borrow in, own out.
// These are the plain Rust functions a #[pyfunction] would wrap.
// Replace each todo!() with your code. Keep the signatures as they are.

/// Number of characters, the same number Python's len() gives.
fn char_count(text: &str) -> usize {
    todo!("count the chars, not the bytes")
}

/// Number of UTF-8 bytes. Rust's own .len() counts these.
fn byte_count(text: &str) -> usize {
    todo!("the length in bytes")
}

/// The first n characters as a new, owned String (all of text if it is shorter).
fn first_chars(text: &str, n: usize) -> String {
    todo!("take n chars and collect them into a String")
}

/// The whitespace-separated words, each as an owned String.
fn words(text: &str) -> Vec<String> {
    todo!("split on whitespace, turn each &str into a String, collect")
}
