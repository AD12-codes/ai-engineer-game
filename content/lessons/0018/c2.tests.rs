#[cfg(test)]
mod tests {
    use super::*;

    const SAMPLE: &str = "Fee is ₹500 per transaction. Café outlets are exempt.\n\nSee Annex é for the naïve case.";

    /// Text shorter than max_chars comes back as a single chunk.
    #[test]
    fn short_text_is_one_chunk() {
        let got = chunk_text("hello", 2000, 200);
        assert_eq!(got, Ok(vec![String::from("hello")]), "got {got:?}");
    }

    /// An overlap equal to or larger than max_chars is Err(OverlapTooLarge).
    #[test]
    fn overlap_must_be_smaller() {
        assert_eq!(chunk_text("x", 10, 10), Err(OverlapTooLarge), "overlap equal to max_chars must be rejected");
        assert_eq!(chunk_text("x", 10, 11), Err(OverlapTooLarge), "overlap larger than max_chars must be rejected");
    }

    /// split_recursive breaks at paragraphs first and keeps each separator on the end of its piece.
    #[test]
    fn split_prefers_the_earliest_separator() {
        let got = split_recursive("One two.\n\nThree four. Five six.", 12, &SEPARATORS);
        assert_eq!(got, vec!["One two.\n\n", "Three four. ", "Five six."], "got {got:?}");
        let fits = split_recursive("One two.", 12, &SEPARATORS);
        assert_eq!(fits, vec!["One two."], "a text that fits is returned whole, got {fits:?}");
    }

    /// A part that is still too long is split again with the next separators, down to a hard cut.
    #[test]
    fn split_falls_through_to_later_separators() {
        let got = split_recursive("Fee is ₹500. Café exempt.", 8, &SEPARATORS);
        assert_eq!(got, vec!["Fee ", "is ", "₹500. ", "Café ", "exempt."], "got {got:?}");
        let hard = split_recursive("abcdefghij klm", 4, &SEPARATORS);
        assert_eq!(hard, vec!["abcd", "efgh", "ij ", "klm"], "a 10-letter word has no separator and is cut every 4, got {hard:?}");
    }

    /// The pieces joined together give the text back, and none is longer than max_chars characters.
    #[test]
    fn split_loses_no_character() {
        for max_chars in [1, 5, 12, 40] {
            let pieces = split_recursive(SAMPLE, max_chars, &SEPARATORS);
            assert_eq!(pieces.concat(), SAMPLE, "max_chars {max_chars}: joining the pieces must give the text back, got {pieces:?}");
            assert!(
                pieces.iter().all(|p| p.chars().count() <= max_chars),
                "max_chars {max_chars}: a piece is too long: {pieces:?}"
            );
        }
    }

    /// is_py_space agrees with Python's str.isspace(), including U+001C to U+001F.
    #[test]
    fn is_py_space_matches_python() {
        for c in [' ', '\n', '\t', '\u{a0}', '\u{85}', '\u{2003}'] {
            assert!(is_py_space(c), "{c:?} is whitespace in Rust and in Python");
        }
        for c in ['\u{1c}', '\u{1d}', '\u{1e}', '\u{1f}'] {
            assert!(is_py_space(c), "{c:?} is whitespace for Python's isspace(), though not for Rust's is_whitespace()");
        }
        for c in ['a', '.', '₹', '\u{1b}', '\u{0}'] {
            assert!(!is_py_space(c), "{c:?} is not whitespace");
        }
    }

    /// Each chunk after the first starts with the last `overlap` characters of the chunk before it.
    #[test]
    fn chunks_overlap() {
        let got = chunk_text("one two three four five six", 10, 3).unwrap();
        assert_eq!(got, vec!["one two ", "wo three ", "ee four ", "ur five ", "ve six"], "got {got:?}");
        let none = chunk_text("aaaa bbbb cccc", 5, 0).unwrap();
        assert_eq!(none, vec!["aaaa ", "bbbb ", "cccc"], "with overlap 0 nothing is repeated, got {none:?}");
    }

    /// Lengths are counted in characters: 20 two- and three-byte characters split by 8 with overlap 2.
    #[test]
    fn counts_characters_not_bytes() {
        // "₹" is 3 bytes and "é" is 2, but each is one character.
        let text = "₹é".repeat(10); // 20 characters, 50 bytes
        let chunks = chunk_text(&text, 8, 2).unwrap();
        assert!(chunks.iter().all(|c| c.chars().count() <= 8), "a chunk is longer than 8 characters: {chunks:?}");
        assert_eq!(chunks, vec!["₹é₹é₹é", "₹é₹é₹é₹é", "₹é₹é₹é₹é", "₹é₹é"], "got {chunks:?}");
        let hard = chunk_text("abcdefghij", 4, 1).unwrap();
        assert_eq!(hard, vec!["abc", "cdef", "fghi", "ij"], "got {hard:?}");
    }

    /// Text that is only whitespace by Python's definition gives no chunks.
    #[test]
    fn whitespace_only_gives_nothing() {
        let empty: Vec<String> = Vec::new();
        assert_eq!(chunk_text("", 10, 2), Ok(empty.clone()), "the empty string gives no chunks");
        assert_eq!(chunk_text(" \n\n ", 2000, 200), Ok(empty.clone()), "spaces and newlines only give no chunks");
        let got = chunk_text("\u{1c}", 2000, 200);
        assert_eq!(got, Ok(empty.clone()), "Python's strip() removes U+001C, so Python returns []. Rust's trim() does not: use is_py_space. Got {got:?}");
        assert_eq!(chunk_text("\u{1c}\u{1f} \n", 10, 2), Ok(empty));
        let kept = chunk_text("a\u{1c}b", 10, 2).unwrap();
        assert_eq!(kept, vec!["a\u{1c}b"], "a chunk with any non-space character is kept whole, got {kept:?}");
    }

    /// A mixed text gives exactly the chunks the Python reference gives.
    #[test]
    fn same_as_python_on_mixed_text() {
        let got = chunk_text(SAMPLE, 40, 10).unwrap();
        let want = vec![
            "Fee is ₹500 per transaction. ",
            "nsaction. Café outlets are exempt.\n\nSee ",
            "mpt.\n\nSee Annex é for the naïve case.",
        ];
        assert_eq!(got, want, "max_chars 40, overlap 10");
        let got = chunk_text(SAMPLE, 30, 0).unwrap();
        let want = vec![
            "Fee is ₹500 per transaction. ",
            "Café outlets are exempt.\n\nSee ",
            "Annex é for the naïve case.",
        ];
        assert_eq!(got, want, "max_chars 30, overlap 0");
    }
}
