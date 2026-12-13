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
    for x in v.iter_mut() {
        *x *= by;
    }
}

/// Scale `v` to length 1. Leave it unchanged if its length is 0.
fn normalize(v: &mut [f32]) {
    let length = norm(v);
    if length == 0.0 {
        return;
    }
    scale(v, 1.0 / length);
}
