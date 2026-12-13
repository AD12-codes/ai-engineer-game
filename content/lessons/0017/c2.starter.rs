// Lesson 17, challenge 2: errors that become exceptions.
// PyErr and PyResult are small stand-ins for the PyO3 types of the same names.
// Replace each todo!() with your code. Keep the signatures as they are.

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
    todo!("Err(PyErr::ValueError(...)) when overlap >= max_chars, otherwise Ok(())")
}

/// PyO3's argument check for a usize parameter called `param`.
fn to_usize(value: i64, param: &str) -> PyResult<usize> {
    todo!("a negative value is an OverflowError that names the parameter")
}

/// The whole call as Python makes it: convert both arguments, then run the body.
fn call_check_sizes(max_chars: i64, overlap: i64) -> PyResult<()> {
    todo!("to_usize(...)? twice, then check_sizes")
}

/// What the Python caller sees: "None", or "ExceptionName: message".
fn describe(result: &PyResult<()>) -> String {
    todo!("match on Ok(()) and on each PyErr variant")
}
