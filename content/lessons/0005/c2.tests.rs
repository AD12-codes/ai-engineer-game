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

    /// The three neighbours of record 0 are records 1, 3 and 2: the query itself is left out.
    #[test]
    fn neighbours_of_record_zero() {
        let records = tiny();
        let hits = neighbours(&records, 0, 3).expect("record 0 exists");
        assert_eq!(ids(&hits), vec![1, 3, 2], "expected ids [1, 3, 2]: three results, none of them record 0");
    }

    /// The scores travel with the hits: 0.9939, 0.1078 and 0.0000.
    #[test]
    fn scores_are_kept() {
        let records = tiny();
        let hits = neighbours(&records, 0, 3).expect("record 0 exists");
        let scores: Vec<f32> = hits.iter().map(|hit| hit.0).collect();
        let want = [0.9939, 0.1078, 0.0];
        assert!(
            scores.len() == 3 && scores.iter().zip(want).all(|(got, want)| (got - want).abs() < 1e-4),
            "scores were {scores:?}, expected about {want:?}"
        );
    }

    /// The query is found by its id field, not by its position in the slice.
    #[test]
    fn query_is_found_by_id() {
        let records = vec![
            record(40, "night sky", vec![0.0, 0.2, 1.0]),
            record(10, "cricket bat", vec![1.0, 0.0, 0.0]),
            record(30, "rice recipe", vec![0.1, 0.9, 0.2]),
            record(20, "cricket ball", vec![0.9, 0.1, 0.0]),
        ];
        let hits = neighbours(&records, 10, 2).expect("record 10 exists");
        assert_eq!(ids(&hits), vec![20, 30], "the neighbours of id 10 are ids [20, 30]");
    }

    /// An id that is not in the records is Err("no record with id 9").
    #[test]
    fn unknown_id_is_an_error() {
        let records = tiny();
        let got = neighbours(&records, 9, 3).map(|hits| ids(&hits));
        assert_eq!(got, Err(String::from("no record with id 9")));
    }

    /// Asking for more neighbours than exist returns all the others; asking for 0 returns none.
    #[test]
    fn k_at_the_edges() {
        let records = tiny();
        let all = neighbours(&records, 2, 10).expect("record 2 exists");
        assert_eq!(all.len(), 4, "five records minus the query leaves 4, got {}", all.len());
        assert!(!ids(&all).contains(&2), "the query record must not be in its own results");
        let none = neighbours(&records, 2, 0).expect("record 2 exists");
        assert_eq!(none.len(), 0, "k of 0 gives no results");
    }

    /// A different record with the same vector as the query is kept: only the query's id is dropped.
    #[test]
    fn a_twin_is_kept() {
        let mut records = tiny();
        records.push(record(5, "cricket bat again", vec![1.0, 0.0, 0.0]));
        let hits = neighbours(&records, 5, 2).expect("record 5 exists");
        assert_eq!(
            ids(&hits),
            vec![0, 1],
            "record 0 has the same vector as record 5 and sorts ahead of it; filter by id, do not skip the first hit"
        );
    }
}
