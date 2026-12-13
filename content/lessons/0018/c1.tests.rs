#[cfg(test)]
mod tests {
    use super::*;

    /// char_len("₹500 café") is 9, although the string is 12 bytes long.
    #[test]
    fn char_len_counts_characters() {
        let s = "₹500 café";
        assert_eq!(s.len(), 12, "the test text is 12 bytes");
        let got = char_len(s);
        assert_eq!(got, 9, "expected 9 characters, got {got}. Did you use .len(), which counts bytes?");
        assert_eq!(char_len(""), 0);
        assert_eq!(char_len("abc"), 3);
    }

    /// hard_split("abcdefgh", 3) is ["abc", "def", "gh"].
    #[test]
    fn hard_split_cuts_every_max_chars() {
        let got = hard_split("abcdefgh", 3);
        assert_eq!(got, vec!["abc", "def", "gh"], "got {got:?}");
    }

    /// A length that is an exact multiple of max_chars gives no empty last piece.
    #[test]
    fn hard_split_exact_multiple() {
        let got = hard_split("abcdef", 3);
        assert_eq!(got, vec!["abc", "def"], "6 characters in threes is two pieces, got {got:?}");
        let ones = hard_split("abc", 1);
        assert_eq!(ones, vec!["a", "b", "c"], "max_chars = 1 gives one piece per character, got {ones:?}");
        let whole = hard_split("abc", 10);
        assert_eq!(whole, vec!["abc"], "a text shorter than max_chars is one piece, got {whole:?}");
    }

    /// Multi-byte characters are counted as one each and never cut in half.
    #[test]
    fn hard_split_respects_character_boundaries() {
        let got = hard_split("₹é₹é₹", 2);
        assert_eq!(got, vec!["₹é", "₹é", "₹"], "got {got:?}");
        let text = "naïve café ₹1,00,000";
        let pieces = hard_split(text, 7);
        assert_eq!(pieces, vec!["naïve c", "afé ₹1,", "00,000"], "got {pieces:?}");
    }

    /// The pieces are views into the text: joined they give it back, and the first starts at the same address.
    #[test]
    fn hard_split_borrows_and_loses_nothing() {
        let text = String::from("₹500 per transaction at the café");
        let pieces = hard_split(&text, 5);
        assert_eq!(pieces.concat(), text, "joining the pieces must give the text back, got {pieces:?}");
        assert!(pieces.iter().all(|p| char_len(p) <= 5), "a piece is longer than 5 characters: {pieces:?}");
        assert_eq!(pieces[0].as_ptr(), text.as_ptr(), "the first piece should point into text, not at a copy");
    }

    /// tail_chars("hello", 2) is "lo".
    #[test]
    fn tail_chars_takes_from_the_end() {
        let got = tail_chars("hello", 2);
        assert_eq!(got, "lo", "the last 2 characters of \"hello\" are \"lo\", got {got:?}");
        let multi = tail_chars("café ₹5", 3);
        assert_eq!(multi, " ₹5", "the last 3 characters of \"café ₹5\" are \" ₹5\", got {multi:?}");
        let e = tail_chars("café", 1);
        assert_eq!(e, "é", "the last character is the 2-byte é, got {e:?}");
    }

    /// tail_chars with n = 0 is empty, and with n at or past the length it is the whole string.
    #[test]
    fn tail_chars_at_the_edges() {
        assert_eq!(tail_chars("hello", 0), "", "zero characters is the empty string");
        assert_eq!(tail_chars("₹é", 2), "₹é", "n equal to the length returns everything");
        assert_eq!(tail_chars("₹é", 9), "₹é", "n past the length returns everything, without a panic");
        assert_eq!(tail_chars("", 3), "", "the tail of an empty string is empty");
    }
}
