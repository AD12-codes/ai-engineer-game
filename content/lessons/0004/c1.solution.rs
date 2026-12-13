#[derive(Debug)]
struct Record {
    id: u32,
    text: String,
    vector: Vec<f32>,
}

/// The length every vector shares, or a message saying what is wrong.
fn dimensions(records: &[Record]) -> Result<usize, String> {
    let first = match records.first() {
        Some(record) => record,
        None => return Err(String::from("no records in file")),
    };
    let expected = first.vector.len();
    for record in records {
        if record.vector.len() != expected {
            return Err(format!(
                "record {} has {} dimensions, expected {}",
                record.id,
                record.vector.len(),
                expected
            ));
        }
    }
    Ok(expected)
}

/// "record 1: cricket ball", or "there is no record 99".
fn describe(records: &[Record], index: usize) -> String {
    match records.get(index) {
        Some(record) => format!("record {}: {}", index, record.text),
        None => format!("there is no record {}", index),
    }
}
