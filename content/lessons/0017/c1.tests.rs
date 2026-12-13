#[cfg(test)]
mod tests {
    use super::*;

    /// char_count("café") is 4, and plain ASCII counts one per letter.
    #[test]
    fn char_count_counts_characters() {
        let got = char_count("café");
        assert_eq!(got, 4, "\"café\" has 4 characters, got {got}. Did you count bytes with .len()?");
        assert_eq!(char_count("hello"), 5);
        assert_eq!(char_count(""), 0, "the empty string has 0 characters");
    }

    /// byte_count("café") is 5, because é takes two bytes in UTF-8.
    #[test]
    fn byte_count_counts_utf8_bytes() {
        let got = byte_count("café");
        assert_eq!(got, 5, "\"café\" is 5 bytes in UTF-8 (é is 2), got {got}");
        assert_eq!(byte_count("hello"), 5, "for ASCII, bytes and characters agree");
    }

    /// The lesson's text has 16 characters and 19 bytes.
    #[test]
    fn the_lessons_example() {
        let text = "₹500 at the café";
        assert_eq!(char_count(text), 16, "expected 16 characters, the number Python's len() gives");
        assert_eq!(byte_count(text), 19, "expected 19 bytes: ₹ is 3 and é is 2");
    }

    /// first_chars takes whole characters, so "₹500" comes out intact.
    #[test]
    fn first_chars_cuts_on_character_boundaries() {
        let text = "₹500 at the café";
        let got = first_chars(text, 4);
        assert_eq!(got, "₹500", "the first 4 characters are \"₹500\", got {got:?}");
        let one = first_chars(text, 1);
        assert_eq!(one, "₹", "the first character is the 3-byte ₹, got {one:?}");
    }

    /// first_chars with n = 0 is empty, and with n past the end it is the whole text.
    #[test]
    fn first_chars_at_the_edges() {
        assert_eq!(first_chars("café", 0), "", "zero characters is the empty string");
        assert_eq!(first_chars("café", 4), "café");
        assert_eq!(first_chars("café", 99), "café", "asking for more than there is returns everything, without a panic");
    }

    /// words splits on any run of whitespace and returns no empty strings.
    #[test]
    fn words_splits_on_whitespace() {
        let got = words("  Fee is ₹500\nper \t transaction ");
        assert_eq!(got, vec!["Fee", "is", "₹500", "per", "transaction"], "got {got:?}");
        let none = words(" \n ");
        assert!(none.is_empty(), "all-whitespace text has no words, got {none:?}");
        assert!(words("").is_empty(), "the empty string has no words");
    }

    /// The returned values are owned: they are still usable after the input string is gone.
    #[test]
    fn results_outlive_the_input() {
        let (head, list) = {
            let text = String::from("₹500 at the café");
            let head = first_chars(&text, 4);
            let list = words(&text);
            assert_eq!(text.len(), 19, "text was only borrowed, so it is still usable here");
            (head, list)
        }; // text is dropped here
        assert_eq!(head, "₹500");
        assert_eq!(list, vec!["₹500", "at", "the", "café"]);
    }
}
