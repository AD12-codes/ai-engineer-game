#[cfg(test)]
mod tests {
    use super::*;

    fn parse(words: &[&str]) -> Result<Args, String> {
        let args: Vec<String> = words.iter().map(|word| word.to_string()).collect();
        parse_args(&args)
    }

    fn err(message: &str) -> Result<Args, String> {
        Err(String::from(message))
    }

    /// All three flags are read into the struct.
    #[test]
    fn reads_all_three_flags() {
        let got = parse(&["--file", "tiny.json", "--like", "0", "-k", "3"]);
        let want = Args { file: PathBuf::from("tiny.json"), like: 0, k: 3 };
        assert_eq!(got, Ok(want));
    }

    /// Without -k, k is 5.
    #[test]
    fn k_defaults_to_five() {
        let got = parse(&["--file", "embeddings.json", "--like", "17"]);
        let want = Args { file: PathBuf::from("embeddings.json"), like: 17, k: 5 };
        assert_eq!(got, Ok(want));
    }

    /// The flags may come in any order.
    #[test]
    fn flags_in_any_order() {
        let got = parse(&["-k", "2", "--like", "8", "--file", "data/e.json"]);
        let want = Args { file: PathBuf::from("data/e.json"), like: 8, k: 2 };
        assert_eq!(got, Ok(want));
    }

    /// Leaving out --file or --like is an error that names the flag, --file first.
    #[test]
    fn required_flags() {
        assert_eq!(parse(&["--file", "tiny.json", "-k", "3"]), err("--like is required"));
        assert_eq!(parse(&["--like", "0"]), err("--file is required"));
        assert_eq!(parse(&[]), err("--file is required"), "with nothing given, --file is reported first");
    }

    /// A flag at the end with no value after it is an error.
    #[test]
    fn flag_without_a_value() {
        assert_eq!(parse(&["--file", "tiny.json", "--like"]), err("--like needs a value"));
        assert_eq!(parse(&["-k"]), err("-k needs a value"));
    }

    /// A value that is not a number of the right type is an error that quotes it.
    #[test]
    fn value_that_is_not_a_number() {
        assert_eq!(parse(&["--file", "tiny.json", "--like", "abc"]), err("invalid value 'abc' for --like"));
        assert_eq!(
            parse(&["--file", "tiny.json", "--like", "0", "-k", "-2"]),
            err("invalid value '-2' for -k"),
            "k is a usize, so -2 does not parse"
        );
    }

    /// A word that is not a known flag is an error, and the first error from the left wins.
    #[test]
    fn unknown_argument() {
        assert_eq!(parse(&["--verbose", "--file", "tiny.json"]), err("unexpected argument '--verbose'"));
        assert_eq!(
            parse(&["--like", "x", "--colour", "red"]),
            err("invalid value 'x' for --like"),
            "the bad --like value comes before the unknown flag, so it is reported"
        );
    }
}
