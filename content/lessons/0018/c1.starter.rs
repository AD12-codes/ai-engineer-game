// Lesson 18, challenge 1: characters, not bytes.
// Replace each todo!() with your code. Keep the signatures as they are.

/// Length in characters, the number Python's `len()` gives. `s.len()` would be bytes.
fn char_len(s: &str) -> usize {
    todo!("count the chars")
}

/// No separator left: cut every `max_chars` characters, always on a character boundary.
fn hard_split(text: &str, max_chars: usize) -> Vec<&str> {
    todo!("walk text.char_indices().enumerate() and cut where the character number is a multiple of max_chars")
}

/// The last `n` characters of `s` (all of `s` if it is shorter).
fn tail_chars(s: &str, n: usize) -> &str {
    todo!("find the byte offset of the n-th character from the back")
}
