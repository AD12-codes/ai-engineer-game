#[cfg(test)]
mod tests {
    use super::*;

    fn result(index: usize, score: f32) -> RerankResult {
        RerankResult { index, score }
    }

    /// Results sorted best first are written back at their own index.
    #[test]
    fn scores_return_to_input_order() {
        let results = vec![result(1, 0.9), result(2, 0.4), result(0, 0.1)];
        let got = scores_in_input_order(results, 3);
        assert_eq!(got, vec![0.1, 0.9, 0.4], "document 0 scored 0.1, document 1 scored 0.9, document 2 scored 0.4");
    }

    /// Results that already are in input order come back unchanged.
    #[test]
    fn already_ordered_results_are_unchanged() {
        let got = scores_in_input_order(vec![result(0, 0.7), result(1, 0.2)], 2);
        assert_eq!(got, vec![0.7, 0.2]);
    }

    /// The answer always has n scores; a document the library did not report keeps 0.0.
    #[test]
    fn missing_results_stay_zero() {
        let got = scores_in_input_order(vec![result(3, 0.8), result(0, 0.5)], 4);
        assert_eq!(got, vec![0.5, 0.0, 0.0, 0.8], "the answer must have one score per document");
        let got = scores_in_input_order(vec![], 0);
        assert!(got.is_empty(), "no documents, no scores");
    }

    /// top_n returns positions, best score first.
    #[test]
    fn top_n_ranks_best_first() {
        let got = top_n(&[0.0, 1.0, 0.33333334], 2);
        assert_eq!(got, vec![1, 2], "the best score is at position 1, the next at position 2");
    }

    /// Asking for more than there are returns every position, still best first.
    #[test]
    fn top_n_with_large_n_returns_everything() {
        let got = top_n(&[0.2, 0.9, 0.5], 10);
        assert_eq!(got, vec![1, 2, 0]);
        assert!(top_n(&[], 3).is_empty(), "no scores, no positions");
        assert!(top_n(&[0.2, 0.9], 0).is_empty(), "n = 0 asks for nothing");
    }

    /// Equal scores keep their input order: the earlier document wins the tie.
    #[test]
    fn ties_keep_input_order() {
        let got = top_n(&[0.5, 0.9, 0.5, 0.9, 0.5], 5);
        assert_eq!(got, vec![1, 3, 0, 2, 4], "among equal scores the lower position must come first");
        let got = top_n(&[0.5, 0.5, 0.5], 2);
        assert_eq!(got, vec![0, 1], "three equal scores, top 2: positions 0 and 1");
    }

    /// Negative scores, which real rerankers produce, rank below positive ones.
    #[test]
    fn negative_scores_sort_correctly() {
        let got = top_n(&[-3.5, 2.0, -0.5, 7.25], 3);
        assert_eq!(got, vec![3, 1, 2]);
    }

    /// The two halves together: library order in, ranked positions out.
    #[test]
    fn service_and_caller_agree() {
        let from_library = vec![result(2, 0.95), result(0, 0.60), result(1, 0.05)];
        let scores = scores_in_input_order(from_library, 3);
        assert_eq!(top_n(&scores, 3), vec![2, 0, 1], "ranking the restored scores gives the library's order back");
        assert_eq!(scores.len(), 3, "top_n only borrows the scores, so they are still here");
    }
}
