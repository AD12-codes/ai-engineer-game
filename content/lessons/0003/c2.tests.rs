#[cfg(test)]
mod tests {
    use super::*;

    fn close(got: f32, want: f32) -> bool {
        (got - want).abs() < 1e-5
    }

    /// scale(&mut [1, 2, 3], 2) leaves [2, 4, 6] in the caller's vector.
    #[test]
    fn scale_changes_the_callers_vector() {
        let mut v = vec![1.0, 2.0, 3.0];
        scale(&mut v, 2.0);
        assert_eq!(v, vec![2.0, 4.0, 6.0]);
    }

    /// Scaling by 0.5 halves every element, including negative ones.
    #[test]
    fn scale_by_a_fraction() {
        let mut v = [4.0, -2.0];
        scale(&mut v, 0.5);
        assert_eq!(v, [2.0, -1.0]);
    }

    /// normalize turns [3, 4] into [0.6, 0.8].
    #[test]
    fn normalize_three_four() {
        let mut v = vec![3.0, 4.0];
        normalize(&mut v);
        assert!(close(v[0], 0.6) && close(v[1], 0.8), "got {v:?}, expected [0.6, 0.8]");
    }

    /// After normalize, the norm is 1.
    #[test]
    fn normalized_length_is_one() {
        let mut v = vec![1.0, 2.0, 3.0, 4.0];
        normalize(&mut v);
        let n = norm(&v);
        assert!(close(n, 1.0), "norm after normalize is {n}, expected 1");
    }

    /// An all-zero vector is left alone, with no NaN.
    #[test]
    fn zero_vector_is_unchanged() {
        let mut v = vec![0.0, 0.0];
        normalize(&mut v);
        assert_eq!(v, vec![0.0, 0.0], "dividing by a zero norm gives NaN; return early instead");
    }
}
