// Lesson 3, challenge 2: change a vector in place through &mut.

fn dot(a: &[f32], b: &[f32]) -> f32 {
    let mut sum = 0.0;
    for i in 0..a.len() {
        sum += a[i] * b[i];
    }
    sum
}

fn norm(a: &[f32]) -> f32 {
    dot(a, a).sqrt()
}

/// Multiply every element of `v` by `by`, in place.
fn scale(v: &mut [f32], by: f32) {
    todo!("visit every element mutably and multiply it")
}

/// Scale `v` to length 1. Leave it unchanged if its length is 0.
fn normalize(v: &mut [f32]) {
    todo!("find the norm first, then scale by 1.0 / norm")
}
