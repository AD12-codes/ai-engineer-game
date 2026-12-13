/// Number of characters, the same number Python's len() gives.
fn char_count(text: &str) -> usize {
    text.chars().count()
}

/// Number of UTF-8 bytes. Rust's own .len() counts these.
fn byte_count(text: &str) -> usize {
    text.len()
}

/// The first n characters as a new, owned String (all of text if it is shorter).
fn first_chars(text: &str, n: usize) -> String {
    text.chars().take(n).collect()
}

/// The whitespace-separated words, each as an owned String.
fn words(text: &str) -> Vec<String> {
    text.split_whitespace().map(|word| word.to_string()).collect()
}
