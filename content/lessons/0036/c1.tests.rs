#[cfg(test)]
mod tests {
    use super::*;

    fn close(got: &[f32], want: &[f32]) -> bool {
        got.len() == want.len() && got.iter().zip(want).all(|(g, w)| (g - w).abs() < 1e-5)
    }

    fn tiny() -> Model {
        Model {
            mean: vec![1.0, 10.0],
            std: vec![2.0, 5.0],
            w1: vec![vec![1.0, 0.0], vec![0.0, 1.0], vec![1.0, 1.0]],
            b1: vec![0.0, 0.0, 0.5],
            w2: vec![vec![2.0, 0.0, 0.0], vec![0.0, 5.0, 5.0]],
            b2: vec![0.0, 0.9013877],
        }
    }

    /// dense gives one output per row of w: dot(row, x) plus that row's bias.
    #[test]
    fn dense_is_rows_times_input_plus_bias() {
        let w = vec![vec![1.0, 2.0], vec![0.0, -1.0], vec![0.5, 0.5]];
        let got = dense(&w, &[10.0, 0.0, -1.0], &[3.0, 4.0]);
        assert!(close(&got, &[21.0, -4.0, 2.5]), "dense gave {got:?}, expected [21.0, -4.0, 2.5]");
    }

    /// relu changes the slice in place: negatives become 0, the rest stay.
    #[test]
    fn relu_zeroes_the_negatives_in_place() {
        let mut x = vec![-2.0, 0.0, 3.5, -0.1];
        relu(&mut x);
        assert!(close(&x, &[0.0, 0.0, 3.5, 0.0]), "after relu the vector is {x:?}, expected [0.0, 0.0, 3.5, 0.0]");
    }

    /// softmax of [1, 2, 3] is about [0.0900, 0.2447, 0.6652] and adds up to 1.
    #[test]
    fn softmax_known_values() {
        let got = softmax(&[1.0, 2.0, 3.0]);
        assert!(close(&got, &[0.09003057, 0.24472847, 0.66524096]), "softmax gave {got:?}");
        let total: f32 = got.iter().sum();
        assert!((total - 1.0).abs() < 1e-5, "the probabilities add up to {total}, expected 1");
    }

    /// Equal scores give equal probabilities, whatever the scores are.
    #[test]
    fn softmax_of_equal_scores_is_uniform() {
        let got = softmax(&[-7.0, -7.0, -7.0, -7.0]);
        assert!(close(&got, &[0.25, 0.25, 0.25, 0.25]), "softmax gave {got:?}, expected four times 0.25");
    }

    /// Scores near 1000 must not overflow: subtract the largest score before exp.
    #[test]
    fn softmax_survives_big_scores() {
        let got = softmax(&[1000.0, 1001.0, 999.0]);
        assert!(got.iter().all(|p| p.is_finite()), "softmax gave {got:?}: exp(1000) is infinity in f32, so subtract the largest score first");
        assert!(close(&got, &[0.24472847, 0.66524096, 0.09003057]), "softmax gave {got:?}");
    }

    /// argmax returns the index of the largest value, and the first index on a tie.
    #[test]
    fn argmax_takes_the_first_of_a_tie() {
        assert_eq!(argmax(&[0.1, 0.2, 0.7]), 2, "the largest value is at index 2");
        assert_eq!(argmax(&[0.1, 0.7, 0.7, 0.2]), 1, "on a tie the first index wins");
        assert_eq!(argmax(&[-3.0, -1.0, -2.0]), 1, "it must work when every value is negative");
    }

    /// The brief's worked example: features [3, 0] give probabilities [0.75, 0.25].
    #[test]
    fn predict_the_worked_example() {
        let got = predict(&tiny(), &[3.0, 0.0]);
        assert!(
            close(&got, &[0.75, 0.25]),
            "predict gave {got:?}, expected [0.75, 0.25]. [0.5, 0.5] or so means the features were not standardised; a tiny first value means relu was skipped"
        );
        assert_eq!(argmax(&got), 0);
    }

    /// A second frame through the same model: the model is borrowed, not used up.
    #[test]
    fn predict_borrows_the_model() {
        let model = tiny();
        let first = predict(&model, &[3.0, 0.0]);
        let second = predict(&model, &[1.0, 12.0]);
        // standardised [0, 0.4] -> hidden [0, 0.4, 0.9] -> scores [0, 7.4013877]
        assert!(close(&second, &[0.00061003, 0.99938997]), "the second frame gave {second:?}, expected about [0.00061, 0.99939]");
        assert_eq!(argmax(&second), 1);
        assert!(close(&first, &[0.75, 0.25]), "the first result changed: {first:?}");
    }
}
