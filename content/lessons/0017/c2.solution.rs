/// The Python exception a failed call would raise, with its message.
#[derive(Debug, PartialEq)]
enum PyErr {
    ValueError(String),
    OverflowError(String),
}

/// What a #[pyfunction] returns when it can fail.
type PyResult<T> = Result<T, PyErr>;

/// Raise ValueError unless overlap is smaller than max_chars.
fn check_sizes(max_chars: usize, overlap: usize) -> PyResult<()> {
    if overlap >= max_chars {
        return Err(PyErr::ValueError(String::from("overlap must be smaller than max_chars")));
    }
    Ok(())
}

/// PyO3's argument check for a usize parameter called `param`.
fn to_usize(value: i64, param: &str) -> PyResult<usize> {
    if value < 0 {
        return Err(PyErr::OverflowError(format!(
            "can't convert negative int to unsigned (while processing '{param}')"
        )));
    }
    Ok(value as usize)
}

/// The whole call as Python makes it: convert both arguments, then run the body.
fn call_check_sizes(max_chars: i64, overlap: i64) -> PyResult<()> {
    let max_chars = to_usize(max_chars, "max_chars")?;
    let overlap = to_usize(overlap, "overlap")?;
    check_sizes(max_chars, overlap)
}

/// What the Python caller sees: "None", or "ExceptionName: message".
fn describe(result: &PyResult<()>) -> String {
    match result {
        Ok(()) => String::from("None"),
        Err(PyErr::ValueError(message)) => format!("ValueError: {message}"),
        Err(PyErr::OverflowError(message)) => format!("OverflowError: {message}"),
    }
}
