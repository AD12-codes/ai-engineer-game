/// Length in characters, the number Python's `len()` gives. `s.len()` would be bytes.
fn char_len(s: &str) -> usize {
    s.chars().count()
}

/// No separator left: cut every `max_chars` characters, always on a character boundary.
fn hard_split(text: &str, max_chars: usize) -> Vec<&str> {
    let mut pieces = Vec::new();
    let mut start = 0; // byte offset where the current piece begins
    for (n, (byte_idx, _)) in text.char_indices().enumerate() {
        if n > 0 && n % max_chars == 0 {
            pieces.push(&text[start..byte_idx]);
            start = byte_idx;
        }
    }
    pieces.push(&text[start..]);
    pieces
}

/// The last `n` characters of `s` (all of `s` if it is shorter).
fn tail_chars(s: &str, n: usize) -> &str {
    if n == 0 {
        return "";
    }
    match s.char_indices().rev().nth(n - 1) {
        Some((byte_idx, _)) => &s[byte_idx..],
        None => s,
    }
}
