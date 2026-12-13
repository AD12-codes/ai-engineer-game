#[cfg(test)]
mod tests {
    use super::*;

    fn close(got: f32, want: f32) -> bool {
        (got - want).abs() < 1e-5
    }

    /// dot(&[1, 2, 3], &[4, 5, 6]) is 32.
    #[test]
    fn dot_adds_the_products() {
        let got = dot(&[1.0, 2.0, 3.0], &[4.0, 5.0, 6.0]);
        assert!(close(got, 32.0), "dot gave {got}, expected 32 (1*4 + 2*5 + 3*6)");
    }

    /// norm(&[3, 4]) is 5.
    #[test]
    fn norm_is_the_length() {
        let got = norm(&[3.0, 4.0]);
        assert!(close(got, 5.0), "norm gave {got}, expected 5 (the 3-4-5 triangle)");
    }

    /// Two vectors in the same direction have cosine 1, whatever their lengths.
    #[test]
    fn cosine_same_direction_is_one() {
        let got = cosine(&[1.0, 2.0, 3.0], &[2.0, 4.0, 6.0]);
        assert!(close(got, 1.0), "cosine gave {got}, expected 1 within rounding. Did you divide by both norms?");
    }

    /// A right angle has cosine 0 and opposite directions have cosine -1.
    #[test]
    fn cosine_right_angle_and_opposite() {
        let right = cosine(&[1.0, 0.0], &[0.0, 1.0]);
        assert!(close(right, 0.0), "east against north gave {right}, expected 0");
        let opposite = cosine(&[1.0, 2.0], &[-1.0, -2.0]);
        assert!(close(opposite, -1.0), "opposite vectors gave {opposite}, expected -1");
    }

    /// cosine(&[1, 2, 3], &[4, 5, 6]) is about 0.9746318.
    #[test]
    fn cosine_known_value() {
        let got = cosine(&[1.0, 2.0, 3.0], &[4.0, 5.0, 6.0]);
        assert!(close(got, 0.9746318), "cosine gave {got}, expected 0.9746318");
    }

    /// A Vec, an array and part of a Vec all work, and the Vec is still usable afterwards.
    #[test]
    fn borrows_instead_of_taking() {
        let v = vec![1.0, 2.0, 3.0];
        let arr = [4.0, 5.0, 6.0];
        assert!(close(dot(&v, &arr), 32.0));
        assert!(close(dot(&v[0..2], &arr[0..2]), 14.0), "the first two items only should give 14");
        assert!(close(norm(&v), 14.0_f32.sqrt()));
        assert_eq!(v.len(), 3, "v was only lent out, so it is still here");
    }
}
