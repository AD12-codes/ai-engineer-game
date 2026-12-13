#[cfg(test)]
mod tests {
    use super::*;
    use std::num::{ParseFloatError, ParseIntError};

    const TINY: &str = "0|cricket bat|1.0,0.0,0.0
1|cricket ball|0.9,0.1,0.0
2|dal recipe|0.0,1.0,0.0
3|rice recipe|0.1,0.9,0.2
4|night sky|0.0,0.2,1.0
";

    fn close(a: &[f32], b: &[f32]) -> bool {
        a.len() == b.len() && a.iter().zip(b).all(|(x, y)| (x - y).abs() < 1e-6)
    }

    /// A good line becomes a Record with its id, text and vector.
    #[test]
    fn parses_a_good_line() {
        let got = parse_record("3|rice recipe|0.1,0.9,0.2").expect("this line is valid");
        assert_eq!(got.id, 3, "the id is the part before the first bar");
        assert_eq!(got.text, "rice recipe");
        assert!(close(&got.vector, &[0.1, 0.9, 0.2]), "vector was {:?}, expected [0.1, 0.9, 0.2]", got.vector);
    }

    /// Spaces around the id and around each number are trimmed before parsing.
    #[test]
    fn trims_numbers() {
        let got = parse_record(" 4 |night sky| 0.0, 0.2 ,1.0").expect("spaces around numbers are allowed");
        assert_eq!(got.id, 4);
        assert!(close(&got.vector, &[0.0, 0.2, 1.0]), "vector was {:?}, expected [0.0, 0.2, 1.0]", got.vector);
    }

    /// A line with no text or no vector is an Err with the message from the brief.
    #[test]
    fn missing_fields_have_messages() {
        let no_text = parse_record("7").unwrap_err();
        assert_eq!(no_text.to_string(), "missing text");
        let no_vector = parse_record("7|night sky").unwrap_err();
        assert_eq!(no_vector.to_string(), "missing vector");
    }

    /// A bad id comes back as the standard library's own ParseIntError, passed up by ?.
    #[test]
    fn bad_id_is_the_parsers_own_error() {
        let err = parse_record("three|rice recipe|0.1,0.9,0.2").unwrap_err();
        assert!(
            err.downcast_ref::<ParseIntError>().is_some(),
            "expected the ParseIntError from parse::<u32>(), got: {err}. Use ? on the parse, not a message of your own."
        );
    }

    /// A bad number in the vector comes back as a ParseFloatError.
    #[test]
    fn bad_number_is_the_parsers_own_error() {
        let err = parse_record("3|rice recipe|0.1,lots,0.2").unwrap_err();
        assert!(
            err.downcast_ref::<ParseFloatError>().is_some(),
            "expected the ParseFloatError from parse::<f32>(), got: {err}"
        );
    }

    /// Five good lines load as five records, in order.
    #[test]
    fn loads_every_line() {
        let records = load_text(TINY).expect("TINY is a valid file");
        assert_eq!(records.len(), 5, "expected 5 records");
        assert_eq!(records[1].text, "cricket ball");
        assert_eq!(records[4].id, 4);
    }

    /// Blank lines are skipped, and a file with no records is Err("no records in file").
    #[test]
    fn blank_lines_and_empty_files() {
        let records = load_text("\n0|a|1.0,2.0\n   \n1|b|3.0,4.0\n\n").expect("blank lines are not records");
        assert_eq!(records.len(), 2, "expected 2 records, the blank lines skipped");
        let err = load_text("\n\n").unwrap_err();
        assert_eq!(err.to_string(), "no records in file");
    }

    /// One bad line fails the whole load with that line's error.
    #[test]
    fn one_bad_line_fails_the_load() {
        let err = load_text("0|a|1.0,2.0\none|b|3.0,4.0\n2|c|5.0,6.0\n").unwrap_err();
        assert!(
            err.downcast_ref::<ParseIntError>().is_some(),
            "expected the ParseIntError from line 2 to be passed up, got: {err}"
        );
    }

    /// A short vector is caught by dimensions, and its String error is passed up too.
    #[test]
    fn ragged_file_is_reported() {
        let text = TINY.replace("0.0,0.2,1.0", "0.0,0.2");
        let err = load_text(&text).unwrap_err();
        assert_eq!(err.to_string(), "record 4 has 2 dimensions, expected 3");
    }
}
