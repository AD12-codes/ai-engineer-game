#[cfg(test)]
mod tests {
    use super::*;

    const TOO_LARGE: &str = "overlap must be smaller than max_chars";

    fn negative(param: &str) -> PyErr {
        PyErr::OverflowError(format!(
            "can't convert negative int to unsigned (while processing '{param}')"
        ))
    }

    /// check_sizes(2000, 200) is Ok(()): it worked and there is no value.
    #[test]
    fn check_sizes_accepts_a_smaller_overlap() {
        let got = check_sizes(2000, 200);
        assert_eq!(got, Ok(()), "overlap 200 is smaller than 2000, expected Ok(()), got {got:?}");
        assert_eq!(check_sizes(1, 0), Ok(()), "overlap 0 with max_chars 1 is fine");
    }

    /// An overlap equal to or larger than max_chars is a ValueError with the lesson's message.
    #[test]
    fn check_sizes_rejects_a_large_overlap() {
        let want = Err(PyErr::ValueError(String::from(TOO_LARGE)));
        let equal = check_sizes(100, 100);
        assert_eq!(equal, want, "overlap equal to max_chars must fail (>=, not >), got {equal:?}");
        let larger = check_sizes(10, 11);
        assert_eq!(larger, want, "overlap 11 with max_chars 10 must fail, got {larger:?}");
    }

    /// to_usize passes zero and positive numbers through.
    #[test]
    fn to_usize_converts_non_negative_values() {
        assert_eq!(to_usize(42, "max_chars"), Ok(42));
        let zero = to_usize(0, "overlap");
        assert_eq!(zero, Ok(0), "0 is a valid usize, got {zero:?}");
    }

    /// A negative value is an OverflowError that names the parameter.
    #[test]
    fn to_usize_rejects_negative_values() {
        let got = to_usize(-1, "max_chars");
        assert_eq!(got, Err(negative("max_chars")), "got {got:?}");
        let other = to_usize(-200, "overlap");
        assert_eq!(other, Err(negative("overlap")), "the message must use the name passed in, got {other:?}");
    }

    /// With good arguments, call_check_sizes returns whatever check_sizes returns.
    #[test]
    fn call_passes_the_bodys_result_through() {
        assert_eq!(call_check_sizes(2000, 200), Ok(()));
        let got = call_check_sizes(100, 100);
        assert_eq!(
            got,
            Err(PyErr::ValueError(String::from(TOO_LARGE))),
            "both arguments convert, so the ValueError from check_sizes comes back, got {got:?}"
        );
    }

    /// A negative argument fails at the boundary, before check_sizes can run.
    #[test]
    fn call_fails_at_the_boundary_first() {
        let got = call_check_sizes(-1, 5);
        assert_eq!(got, Err(negative("max_chars")), "got {got:?}");
        let got = call_check_sizes(5, -1);
        assert_eq!(got, Err(negative("overlap")), "got {got:?}");
        let got = call_check_sizes(-3, -1);
        assert_eq!(got, Err(negative("max_chars")), "max_chars is converted first, so it is the one reported, got {got:?}");
    }

    /// describe gives "None" for success and "Name: message" for each exception.
    #[test]
    fn describe_shows_what_python_sees() {
        let ok = describe(&call_check_sizes(2000, 200));
        assert_eq!(ok, "None", "Ok(()) is Python's None, got {ok:?}");
        let value = describe(&call_check_sizes(100, 100));
        assert_eq!(value, "ValueError: overlap must be smaller than max_chars", "got {value:?}");
        let overflow = describe(&call_check_sizes(-1, 5));
        assert_eq!(
            overflow,
            "OverflowError: can't convert negative int to unsigned (while processing 'max_chars')",
            "got {overflow:?}"
        );
    }
}
