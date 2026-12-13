#[cfg(test)]
mod tests {
    use super::*;

    fn rec(id: u32, vector: &[f32]) -> Record {
        Record { id, text: format!("sentence {id}"), vector: vector.to_vec() }
    }

    fn ids(found: &[(f32, &Record)]) -> Vec<u32> {
        found.iter().map(|(_, r)| r.id).collect()
    }

    /// cosine is 1 for the same direction, 0 for a right angle and -1 for opposite, whatever the lengths.
    #[test]
    fn cosine_measures_direction() {
        let same = cosine(&[1.0, 2.0, 3.0], &[2.0, 4.0, 6.0]);
        assert!((same - 1.0).abs() < 1e-5, "same direction should score 1, got {same}. Did you divide by both norms?");
        let right = cosine(&[1.0, 0.0], &[0.0, 5.0]);
        assert!(right.abs() < 1e-5, "a right angle should score 0, got {right}");
        let opposite = cosine(&[1.0, 2.0], &[-2.0, -4.0]);
        assert!((opposite + 1.0).abs() < 1e-5, "opposite directions should score -1, got {opposite}");
    }

    /// search returns every record, best first, when k is at least the number of records.
    #[test]
    fn search_orders_best_first() {
        let records = vec![rec(0, &[0.0, 1.0]), rec(1, &[1.0, 0.0]), rec(2, &[1.0, 1.0])];
        let found = search(&[1.0, 0.0], &records, 10).expect("a valid search should be Ok");
        assert_eq!(ids(&found), vec![1, 2, 0], "east matches east, then north-east, then north");
        assert!((found[0].0 - 1.0).abs() < 1e-5, "the best score should be 1, got {}", found[0].0);
        assert!((found[1].0 - 0.70710677).abs() < 1e-5, "the second score should be about 0.7071, got {}", found[1].0);
    }

    /// search keeps only the k best, and k = 0 gives an empty list.
    #[test]
    fn search_truncates_to_k() {
        let records = vec![rec(0, &[0.0, 1.0]), rec(1, &[1.0, 0.0]), rec(2, &[1.0, 1.0]), rec(3, &[-1.0, 0.0])];
        let found = search(&[1.0, 0.0], &records, 2).unwrap();
        assert_eq!(ids(&found), vec![1, 2], "expected the two best records");
        let none = search(&[1.0, 0.0], &records, 0).unwrap();
        assert!(none.is_empty(), "k = 0 should give no results, got {}", none.len());
    }

    /// The results borrow the records: no clone, and the records are still usable afterwards.
    #[test]
    fn results_point_into_the_callers_records() {
        let records = vec![rec(7, &[3.0, 4.0]), rec(8, &[4.0, 3.0])];
        let found = search(&[3.0, 4.0], &records, 1).unwrap();
        assert!(std::ptr::eq(found[0].1, &records[0]), "the result should be a reference to the caller's record, not a copy");
        assert_eq!(found[0].1.text, "sentence 7");
        assert_eq!(records.len(), 2, "records were only lent out");
    }

    /// An empty query is Err(EmptyQuery), even when there are no records.
    #[test]
    fn empty_query_is_an_error() {
        let records = vec![rec(0, &[1.0, 0.0])];
        assert_eq!(search(&[], &records, 3), Err(SearchError::EmptyQuery));
        assert_eq!(search(&[], &[], 3), Err(SearchError::EmptyQuery));
    }

    /// The first record whose vector has the wrong length is reported with its id and both lengths.
    #[test]
    fn wrong_dimensions_are_reported() {
        let records = vec![rec(0, &[1.0, 0.0]), rec(5, &[1.0, 0.0, 0.0]), rec(6, &[1.0])];
        let got = search(&[1.0, 0.0], &records, 3);
        assert_eq!(
            got,
            Err(SearchError::DimensionMismatch { id: 5, expected: 2, found: 3 }),
            "record 5 has 3 dimensions where the query has 2"
        );
    }

    /// A wrong-length record is an error even if it would not have made the top k.
    #[test]
    fn every_record_is_checked_not_only_the_winners() {
        let records = vec![rec(0, &[1.0, 0.0]), rec(1, &[0.9, 0.1]), rec(2, &[0.5])];
        let got = search(&[1.0, 0.0], &records, 1);
        assert_eq!(got, Err(SearchError::DimensionMismatch { id: 2, expected: 2, found: 1 }));
    }

    /// A record whose vector is all zeros has no direction: it is left out, with no NaN in the results.
    #[test]
    fn zero_vectors_are_skipped() {
        let records = vec![rec(0, &[0.0, 0.0]), rec(1, &[-1.0, 0.0]), rec(2, &[1.0, 0.0])];
        let found = search(&[1.0, 0.0], &records, 3).unwrap();
        assert!(found.iter().all(|(s, _)| !s.is_nan()), "a NaN score reached the results");
        assert_eq!(ids(&found), vec![2, 1], "the zero vector should be dropped, leaving records 2 and 1");
    }

    /// Records with equal scores keep the order they had in the input.
    #[test]
    fn ties_keep_input_order() {
        let records = vec![rec(3, &[2.0, 0.0]), rec(1, &[0.0, 1.0]), rec(2, &[5.0, 0.0]), rec(0, &[1.0, 0.0])];
        let found = search(&[1.0, 0.0], &records, 3).unwrap();
        assert_eq!(ids(&found), vec![3, 2, 0], "three records score exactly 1; they should come out in input order");
    }
}
