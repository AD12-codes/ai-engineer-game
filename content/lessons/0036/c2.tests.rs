#[cfg(test)]
mod tests {
    use super::*;

    fn close(got: f32, want: f32) -> bool {
        (got - want).abs() < 1e-4
    }

    fn all_close(got: &[f32], want: &[f32]) -> bool {
        got.len() == want.len() && got.iter().zip(want).all(|(g, w)| close(*g, *w))
    }

    /// softmax(&[1, 2, 3], 1.0) is about [0.0900, 0.2447, 0.6652].
    #[test]
    fn softmax_known_values() {
        let got = softmax(&[1.0, 2.0, 3.0], 1.0);
        assert!(all_close(&got, &[0.09003, 0.24473, 0.66524]), "expected about [0.0900, 0.2447, 0.6652], got {got:?}");
    }

    /// The probabilities add up to 1 and equal scores get equal shares.
    #[test]
    fn softmax_sums_to_one() {
        let got = softmax(&[0.3, -1.2, 4.0, 2.2, 0.0], 0.7);
        let sum: f32 = got.iter().sum();
        assert!(close(sum, 1.0), "probabilities must add up to 1, they add up to {sum}");
        let even = softmax(&[2.0, 2.0, 2.0, 2.0], 1.0);
        assert!(all_close(&even, &[0.25, 0.25, 0.25, 0.25]), "four equal scores should each get 0.25, got {even:?}");
    }

    /// Temperature divides the logits: [1, 2, 3] at 0.5 is the same as [2, 4, 6] at 1.0.
    #[test]
    fn softmax_temperature_divides_the_logits() {
        let sharp = softmax(&[1.0, 2.0, 3.0], 0.5);
        assert!(all_close(&sharp, &[0.01588, 0.11731, 0.86681]), "expected about [0.0159, 0.1173, 0.8668], got {sharp:?}");
        let same = softmax(&[2.0, 4.0, 6.0], 1.0);
        assert!(all_close(&sharp, &same), "dividing by 0.5 doubles every logit: {sharp:?} should equal {same:?}");
    }

    /// A low temperature sharpens the distribution and a high one flattens it.
    #[test]
    fn softmax_temperature_sharpens_or_flattens() {
        let cold = softmax(&[2.0, 1.0, 0.0], 0.1);
        assert!(cold[0] > 0.999, "at temperature 0.1 the top token should take almost everything, got {cold:?}");
        let hot = softmax(&[2.0, 1.0, 0.0], 100.0);
        assert!(all_close(&hot, &[0.33668, 0.33333, 0.32998]), "at temperature 100 the three should be nearly equal, got {hot:?}");
    }

    /// Large logits do not overflow: [1000, 1001, 1002] gives the same answer as [1, 2, 3].
    #[test]
    fn softmax_survives_large_logits() {
        let got = softmax(&[1000.0, 1001.0, 1002.0], 1.0);
        assert!(
            got.iter().all(|p| p.is_finite()),
            "got {got:?}: exp(1000) overflows f32, so subtract the largest logit before calling exp"
        );
        assert!(all_close(&got, &[0.09003, 0.24473, 0.66524]), "expected about [0.0900, 0.2447, 0.6652], got {got:?}");
    }

    /// sample walks the running total: with [0.1, 0.2, 0.7], u = 0.05 is 0, 0.25 is 1, 0.31 and 0.99 are 2.
    #[test]
    fn sample_uses_the_running_total() {
        let probs = [0.1, 0.2, 0.7];
        assert_eq!(sample(&probs, 0.05), 0, "u = 0.05 falls in the first 10% of the line");
        assert_eq!(sample(&probs, 0.25), 1, "u = 0.25 falls between 0.1 and 0.3, which belongs to index 1");
        assert_eq!(sample(&probs, 0.31), 2, "u = 0.31 is past 0.3, so index 2");
        assert_eq!(sample(&probs, 0.99), 2, "u = 0.99 is in the last 70% of the line");
    }

    /// A token with probability 0 is never chosen, and a total that falls short of u gives the last index.
    #[test]
    fn sample_edge_cases() {
        assert_eq!(sample(&[0.0, 1.0], 0.0), 1, "index 0 has probability 0; a running total of 0 is not greater than u = 0");
        assert_eq!(sample(&[0.5, 0.0, 0.5], 0.5), 2, "the running total passes 0.5 only at index 2");
        assert_eq!(sample(&[0.3, 0.3, 0.3], 0.95), 2, "these add up to 0.9, below u; fall back to the last index");
    }

    /// At temperature 0 pick is greedy and ignores the random number.
    #[test]
    fn pick_is_greedy_at_zero() {
        let logits = [1.0, 2.0, 3.0];
        for u in [0.0, 0.01, 0.5, 0.999] {
            let got = pick(&logits, 0.0, u);
            assert_eq!(got, 2, "temperature 0 must always give the top token (2), but u = {u} gave {got}");
        }
        assert_eq!(pick(&logits, -1.0, 0.01), 2, "a negative temperature is treated like 0: greedy");
    }

    /// Above temperature 0 the random number decides, so an unlikely token can be chosen.
    #[test]
    fn pick_samples_above_zero() {
        let logits = [1.0, 2.0, 3.0];
        assert_eq!(pick(&logits, 1.0, 0.01), 0, "probabilities are about [0.09, 0.24, 0.67]; u = 0.01 lands on index 0");
        assert_eq!(pick(&logits, 1.0, 0.2), 1, "u = 0.2 lands between 0.09 and 0.33, on index 1");
        assert_eq!(pick(&logits, 1.0, 0.9), 2, "u = 0.9 lands on index 2");
    }

    /// The same random number picks different tokens at different temperatures.
    #[test]
    fn pick_depends_on_temperature() {
        let logits = [2.0, 1.0, 0.0];
        assert_eq!(pick(&logits, 0.1, 0.5), 0, "at temperature 0.1 index 0 owns nearly the whole line, so u = 0.5 picks it");
        assert_eq!(pick(&logits, 100.0, 0.5), 1, "at temperature 100 each token owns about a third, so u = 0.5 picks index 1");
        assert_eq!(pick(&logits, 100.0, 0.9), 2, "at temperature 100, u = 0.9 is in the last third");
    }
}
