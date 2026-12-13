// Lesson 18, challenge 2: the chunker, ported from Python.
// Replace each todo!() with your code. Keep the signatures as they are.

const SEPARATORS: [&str; 4] = ["\n\n", "\n", ". ", " "];

/// Returned when overlap is not smaller than max_chars.
#[derive(Debug, PartialEq)]
pub struct OverlapTooLarge;

/// Length in characters, the number Python's `len()` gives. (Challenge 1.)
fn char_len(s: &str) -> usize {
    s.chars().count()
}

/// No separator left: cut every `max_chars` characters, always on a character boundary. (Challenge 1.)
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

/// The last `n` characters of `s` (all of `s` if it is shorter). (Challenge 1.)
fn tail_chars(s: &str, n: usize) -> &str {
    if n == 0 {
        return "";
    }
    match s.char_indices().rev().nth(n - 1) {
        Some((byte_idx, _)) => &s[byte_idx..],
        None => s,
    }
}

/// Split `text` into pieces of at most `max_chars` characters, preferring the
/// earliest separator. Every piece is a borrowed slice of `text`: nothing is copied.
fn split_recursive<'a>(text: &'a str, max_chars: usize, separators: &[&str]) -> Vec<&'a str> {
    todo!("fits? one piece. No separators? hard_split. Otherwise split_inclusive and recurse on long parts")
}

/// Python's `str.isspace()` for one character.
fn is_py_space(c: char) -> bool {
    todo!("Rust's is_whitespace, plus U+001C to U+001F")
}

/// Greedy-merge pieces into chunks of at most `max_chars`; each chunk after the
/// first starts with the last `overlap` characters of the chunk before it.
pub fn chunk_text(text: &str, max_chars: usize, overlap: usize) -> Result<Vec<String>, OverlapTooLarge> {
    todo!("check the sizes, split, then merge the pieces with an overlap tail")
}
