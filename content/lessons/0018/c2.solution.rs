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
    if char_len(text) <= max_chars {
        return vec![text];
    }
    let Some((sep, rest)) = separators.split_first() else {
        return hard_split(text, max_chars);
    };
    let mut pieces = Vec::new();
    // split_inclusive keeps the separator on the end of each part, so no character is lost.
    for part in text.split_inclusive(sep) {
        if char_len(part) <= max_chars {
            pieces.push(part);
        } else {
            pieces.extend(split_recursive(part, max_chars, rest));
        }
    }
    pieces
}

/// Python's `str.isspace()` for one character. Rust's `is_whitespace` covers the
/// Unicode White_Space set; Python also counts the four separators U+001C to U+001F.
fn is_py_space(c: char) -> bool {
    c.is_whitespace() || ('\u{1c}'..='\u{1f}').contains(&c)
}

/// Greedy-merge pieces into chunks of at most `max_chars`; each chunk after the
/// first starts with the last `overlap` characters of the chunk before it.
pub fn chunk_text(text: &str, max_chars: usize, overlap: usize) -> Result<Vec<String>, OverlapTooLarge> {
    if overlap >= max_chars {
        return Err(OverlapTooLarge);
    }
    let pieces = split_recursive(text, max_chars - overlap, &SEPARATORS);
    let mut chunks: Vec<String> = Vec::new();
    let mut current = String::new();
    let mut current_len = 0; // characters in `current`, so we never recount it
    for piece in pieces {
        let piece_len = char_len(piece);
        if !current.is_empty() && current_len + piece_len > max_chars {
            let tail = tail_chars(&current, overlap).to_string();
            chunks.push(current);
            current_len = char_len(&tail);
            current = tail;
        }
        current.push_str(piece);
        current_len += piece_len;
    }
    if !current.chars().all(is_py_space) {
        chunks.push(current);
    }
    Ok(chunks)
}
