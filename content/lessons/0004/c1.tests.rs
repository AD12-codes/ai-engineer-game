#[cfg(test)]
mod tests {
    use super::*;

    fn record(id: u32, text: &str, vector: Vec<f32>) -> Record {
        Record { id, text: String::from(text), vector }
    }

    fn tiny() -> Vec<Record> {
        vec![
            record(0, "cricket bat", vec![1.0, 0.0, 0.0]),
            record(1, "cricket ball", vec![0.9, 0.1, 0.0]),
            record(2, "dal recipe", vec![0.0, 1.0, 0.0]),
            record(3, "rice recipe", vec![0.1, 0.9, 0.2]),
            record(4, "night sky", vec![0.0, 0.2, 1.0]),
        ]
    }

    /// Five records of three floats each give Ok(3).
    #[test]
    fn matching_vectors_give_the_shared_length() {
        let got = dimensions(&tiny());
        assert_eq!(got, Ok(3), "five vectors of length 3 should give Ok(3)");
    }

    /// A single record is fine: its own length is the answer.
    #[test]
    fn one_record_is_enough() {
        let got = dimensions(&[record(0, "alone", vec![0.5, 0.5])]);
        assert_eq!(got, Ok(2), "one vector of length 2 should give Ok(2)");
    }

    /// An empty slice is Err("no records in file"), not a panic.
    #[test]
    fn empty_slice_is_an_error() {
        let got = dimensions(&[]);
        assert_eq!(got, Err(String::from("no records in file")));
    }

    /// A short vector is an Err that names the record and both lengths.
    #[test]
    fn short_vector_is_reported() {
        let mut records = tiny();
        records[4].vector.pop();
        let got = dimensions(&records);
        assert_eq!(got, Err(String::from("record 4 has 2 dimensions, expected 3")));
    }

    /// The message uses the record's id, not its position, and reports the first misfit.
    #[test]
    fn first_misfit_is_named_by_id() {
        let records = vec![
            record(10, "a", vec![1.0, 2.0]),
            record(11, "b", vec![1.0, 2.0, 3.0]),
            record(12, "c", vec![1.0]),
        ];
        let got = dimensions(&records);
        assert_eq!(got, Err(String::from("record 11 has 3 dimensions, expected 2")));
    }

    /// describe gives the index and the text when the record exists.
    #[test]
    fn describe_a_record_that_exists() {
        let got = describe(&tiny(), 1);
        assert_eq!(got, "record 1: cricket ball");
    }

    /// describe says so, without panicking, when the index is past the end.
    #[test]
    fn describe_a_record_that_does_not_exist() {
        let records = tiny();
        assert_eq!(describe(&records, 99), "there is no record 99");
        assert_eq!(describe(&records, 5), "there is no record 5", "five records have positions 0 to 4");
        assert_eq!(describe(&[], 0), "there is no record 0");
    }
}
