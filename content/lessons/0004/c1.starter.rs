// Lesson 4, challenge 1: Result for "this failed, and here is why",
// Option for "there may be nothing here".

#[derive(Debug)]
struct Record {
    id: u32,
    text: String,
    vector: Vec<f32>,
}

/// The length every vector shares, or a message saying what is wrong.
fn dimensions(records: &[Record]) -> Result<usize, String> {
    todo!("match on records.first(), then compare every vector's length with the first one's")
}

/// "record 1: cricket ball", or "there is no record 99".
fn describe(records: &[Record], index: usize) -> String {
    todo!("match on records.get(index)")
}
