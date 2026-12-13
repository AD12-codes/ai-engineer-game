#[cfg(test)]
mod tests {
    use super::*;

    fn record(id: u32, vector: Vec<f32>) -> Record {
        Record {
            id,
            text: format!("record {id}"),
            vector,
        }
    }

    fn records() -> Vec<Record> {
        vec![
            record(0, vec![1.0, 0.0]),
            record(1, vec![9.0, 1.0]),
            record(2, vec![0.0, 1.0]),
        ]
    }

    fn ids(hits: &[(f32, &Record)]) -> Vec<u32> {
        hits.iter().map(|(_, record)| record.id).collect()
    }

    fn close(a: f32, b: f32) -> bool {
        (a - b).abs() < 1e-5
    }

    /// Dot.score is the dot product: [1, 2, 3] with [4, 5, 6] scores 32.
    #[test]
    fn dot_scores_with_the_dot_product() {
        let got = Dot.score(&[1.0, 2.0, 3.0], &[4.0, 5.0, 6.0]);
        assert!(close(got, 32.0), "Dot.score gave {got}, expected 32");
    }

    /// Euclidean.score is minus the distance: [0, 0] with [3, 4] scores -5, and a vector with itself scores 0.
    #[test]
    fn euclidean_scores_with_minus_the_distance() {
        let got = Euclidean.score(&[0.0, 0.0], &[3.0, 4.0]);
        assert!(close(got, -5.0), "Euclidean.score gave {got}, expected -5 (minus the 3-4-5 distance)");
        let same = Euclidean.score(&[1.5, -2.0], &[1.5, -2.0]);
        assert!(close(same, 0.0), "a vector is at distance 0 from itself, got {same}");
    }

    /// top_k still ranks by cosine: ids [0, 1, 2] for the query [1, 0].
    #[test]
    fn cosine_ranks_by_direction() {
        let records = records();
        let hits = top_k(&[1.0, 0.0], &records, 3);
        assert_eq!(ids(&hits), vec![0, 1, 2]);
        assert!(close(hits[0].0, 1.0), "the best cosine score should be 1, got {}", hits[0].0);
    }

    /// top_k_by(&Dot, ...) puts the long vector first: ids [1, 0, 2].
    #[test]
    fn dot_rewards_long_vectors() {
        let records = records();
        let hits = top_k_by(&Dot, &[1.0, 0.0], &records, 3);
        assert_eq!(ids(&hits), vec![1, 0, 2]);
        assert!(close(hits[0].0, 9.0), "the best dot score should be 9, got {}", hits[0].0);
    }

    /// top_k_by(&Euclidean, ...) puts the nearest vector first: ids [0, 2, 1].
    #[test]
    fn euclidean_ranks_by_nearness() {
        let records = records();
        let hits = top_k_by(&Euclidean, &[1.0, 0.0], &records, 3);
        assert_eq!(ids(&hits), vec![0, 2, 1], "nearest first; did you negate the distance?");
    }

    /// Asking for 2 gives 2, and asking for 10 gives all 3, whichever metric is used.
    #[test]
    fn k_limits_the_result() {
        let records = records();
        assert_eq!(top_k(&[1.0, 0.0], &records, 2).len(), 2);
        assert_eq!(top_k(&[1.0, 0.0], &records, 10).len(), 3);
        assert_eq!(top_k_by(&Dot, &[1.0, 0.0], &records, 1).len(), 1);
    }

    /// A metric written in the tests works too: top_k_by accepts any type that implements Metric.
    #[test]
    fn any_metric_will_do() {
        struct SecondCoordinate;
        impl Metric for SecondCoordinate {
            fn score(&self, _a: &[f32], b: &[f32]) -> f32 {
                b[1]
            }
        }
        let records = vec![
            record(7, vec![0.0, 0.25]),
            record(8, vec![0.0, 0.75]),
            record(9, vec![0.0, 0.5]),
        ];
        let hits = top_k_by(&SecondCoordinate, &[1.0, 0.0], &records, 2);
        assert_eq!(ids(&hits), vec![8, 9], "top_k_by must rank by metric.score, whatever the metric is");
        assert!(close(hits[0].0, 0.75), "the score in the result should come from the metric, got {}", hits[0].0);
    }
}
