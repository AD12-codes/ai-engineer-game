#[cfg(test)]
mod tests {
    use super::*;

    fn dot(a: &[f32], b: &[f32]) -> f32 {
        a.iter().zip(b).map(|(x, y)| x * y).sum()
    }

    fn cosine(a: &[f32], b: &[f32]) -> f32 {
        dot(a, b) / (dot(a, a).sqrt() * dot(b, b).sqrt())
    }

    /// The cosine of two parallel vectors is not exactly 1 in f32, but it is close to 1.
    #[test]
    fn close_accepts_rounding_error() {
        let score = cosine(&[1.0, 2.0, 3.0], &[2.0, 4.0, 6.0]);
        assert!(close(score, 1.0), "close({score}, 1.0) should be true: they differ by far less than 1e-6");
        assert!(close(2.5, 2.5), "a number is close to itself");
    }

    /// Numbers that differ in the third decimal place are not close.
    #[test]
    fn close_rejects_real_differences() {
        assert!(!close(0.999, 1.0), "0.999 and 1.0 differ by 0.001, which is more than 1e-6");
        assert!(!close(0.0, 1.0), "0 and 1 are not close");
    }

    /// close gives the same answer whichever argument is the bigger one.
    #[test]
    fn close_works_in_both_directions() {
        assert!(!close(1.0, 2.0), "close(1.0, 2.0) should be false; did you forget .abs()?");
        assert!(!close(2.0, 1.0), "close(2.0, 1.0) should be false");
        assert!(close(-0.5, -0.5000001), "negative numbers a hair apart are close");
    }

    /// all_close compares slices pair by pair.
    #[test]
    fn all_close_checks_every_pair() {
        let third = 1.0_f32 / 3.0;
        assert!(all_close(&[third * 3.0, 0.1 + 0.2], &[1.0, 0.3]), "both pairs are equal within rounding");
        assert!(!all_close(&[1.0, 2.0, 3.0], &[1.0, 2.0, 3.5]), "the last pair differs by 0.5");
        assert!(!all_close(&[1.5, 2.0], &[1.0, 2.0]), "the first pair differs by 0.5");
    }

    /// Slices of different lengths are never all close; two empty slices are.
    #[test]
    fn all_close_needs_equal_lengths() {
        assert!(!all_close(&[0.6, 0.8], &[0.6, 0.8, 0.0]), "lengths 2 and 3 should give false");
        assert!(!all_close(&[0.6, 0.8, 0.0], &[0.6, 0.8]), "lengths 3 and 2 should give false");
        assert!(all_close(&[], &[]), "two empty slices have no pair that differs");
    }

    /// largest finds the biggest float and the biggest integer with the same code.
    #[test]
    fn largest_of_numbers() {
        assert_eq!(largest(&[0.25_f32, 0.75, 0.5]), Some(&0.75));
        assert_eq!(largest(&[3_u32, 9, 4]), Some(&9));
        assert_eq!(largest(&[-3_i64, -9, -4]), Some(&-3), "with negative numbers the largest is the one nearest zero");
    }

    /// largest works for strings too, and for a slice of one.
    #[test]
    fn largest_of_strings() {
        assert_eq!(largest(&["dal", "rice", "ghee"]), Some(&"rice"));
        assert_eq!(largest(&[String::from("only")]), Some(&String::from("only")));
    }

    /// largest of an empty slice is None, not a panic.
    #[test]
    fn largest_of_nothing() {
        let empty: [f32; 0] = [];
        assert_eq!(largest(&empty), None);
    }
}
