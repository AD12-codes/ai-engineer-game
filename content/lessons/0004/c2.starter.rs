// Lesson 4, challenge 2: several kinds of failure, one mechanism.
use std::error::Error;

#[derive(Debug)]
struct Record {
    id: u32,
    text: String,
    vector: Vec<f32>,
}

/// Given: the length every vector shares, or a message saying what is wrong.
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

/// Turn one line, such as `3|rice recipe|0.1,0.9,0.2`, into a Record.
fn parse_record(line: &str) -> Result<Record, Box<dyn Error>> {
    // Given: the pieces between the bars. parts[0] always exists.
    let parts: Vec<&str> = line.split('|').collect();
    todo!("parse the id, fetch the text and the numbers with get, parse each number, build the Record")
}

/// Parse every non-blank line, then check the dimensions.
fn load_text(text: &str) -> Result<Vec<Record>, Box<dyn Error>> {
    todo!("loop over text.lines(), push parse_record(line)?, then dimensions(&records)?")
}
