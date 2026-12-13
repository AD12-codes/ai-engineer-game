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

    fn ids(hits: &[(f32, &Record)]) -> Vec<u32> {
        hits.iter().map(|(_, record)| record.id).collect()
    }

    fn close(a: f32, b: f32) -> bool {
        (a - b).abs() < 1e-4
    }

    /// dot(&[1, 2, 3], &[4, 5, 6]) is still 32.
    #[test]
    fn dot_adds_the_products() {
        let got = dot(&[1.0, 2.0, 3.0], &[4.0, 5.0, 6.0]);
        assert!(close(got, 32.0), "dot gave {got}, expected 32 (1*4 + 2*5 + 3*6)");
    }

    /// With slices of different lengths, dot stops at the shorter one and does not panic.
    #[test]
    fn dot_stops_at_the_shorter_slice() {
        let got = dot(&[1.0, 2.0, 3.0], &[4.0, 5.0]);
        assert!(close(got, 14.0), "dot gave {got}, expected 14 (1*4 + 2*5). zip stops at the shorter slice.");
        let empty = dot(&[], &[1.0]);
        assert!(close(empty, 0.0), "dot with an empty slice gave {empty}, expected 0");
    }

    /// The three best matches for record 0 are records 0, 1 and 3, best first.
    #[test]
    fn best_three_for_record_zero() {
        let records = tiny();
        let hits = top_k(&[1.0, 0.0, 0.0], &records, 3);
        assert_eq!(ids(&hits), vec![0, 1, 3], "expected ids [0, 1, 3], highest score first");
    }

    /// Each hit carries its cosine score: 1.0000, 0.9939 and 0.1078.
    #[test]
    fn scores_come_with_the_records() {
        let records = tiny();
        let hits = top_k(&[1.0, 0.0, 0.0], &records, 3);
        let scores: Vec<f32> = hits.iter().map(|hit| hit.0).collect();
        assert_eq!(scores.len(), 3, "expected 3 hits, got {}", scores.len());
        assert!(
            close(scores[0], 1.0) && close(scores[1], 0.9939) && close(scores[2], 0.1078),
            "scores were {scores:?}, expected about [1.0, 0.9939, 0.1078]"
        );
    }

    /// A different query gives a different order: the night sky comes first for [0, 0, 1].
    #[test]
    fn another_query_another_order() {
        let records = tiny();
        let hits = top_k(&[0.0, 0.0, 1.0], &records, 2);
        assert_eq!(ids(&hits), vec![4, 3], "expected ids [4, 3] for the query [0, 0, 1]");
    }

    /// k larger than the number of records returns them all; k of 0 returns none.
    #[test]
    fn k_limits_the_result() {
        let records = tiny();
        assert_eq!(top_k(&[1.0, 0.0, 0.0], &records, 10).len(), 5, "asking for 10 of 5 records gives 5");
        assert_eq!(top_k(&[1.0, 0.0, 0.0], &records, 0).len(), 0, "asking for 0 gives an empty Vec");
        assert_eq!(top_k(&[1.0, 0.0, 0.0], &[], 3).len(), 0, "no records, no hits");
    }

    /// Records with equal scores keep their original order (2 before 4, both score 0).
    #[test]
    fn ties_keep_file_order() {
        let records = tiny();
        let hits = top_k(&[1.0, 0.0, 0.0], &records, 5);
        assert_eq!(ids(&hits), vec![0, 1, 3, 2, 4], "records 2 and 4 both score 0, so 2 stays ahead of 4");
    }

    /// Hits are references into the caller's records, not copies.
    #[test]
    fn hits_borrow_the_records() {
        let records = tiny();
        let hits = top_k(&[0.0, 1.0, 0.0], &records, 1);
        assert_eq!(hits.len(), 1);
        assert!(
            std::ptr::eq(hits[0].1, &records[2]),
            "the best hit for [0, 1, 0] should be a reference to records[2] itself"
        );
    }
}
