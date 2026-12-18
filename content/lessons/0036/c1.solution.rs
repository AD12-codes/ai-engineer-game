/// GIVEN (lesson 3). Multiply matching positions and add the results.
fn dot(a: &[f32], b: &[f32]) -> f32 {
    a.iter().zip(b).map(|(x, y)| x * y).sum()
}

/// GIVEN. A model with one hidden layer. `w1` and `w2` have one row per output.
pub struct Model {
    pub mean: Vec<f32>,
    pub std: Vec<f32>,
    pub w1: Vec<Vec<f32>>,
    pub b1: Vec<f32>,
    pub w2: Vec<Vec<f32>>,
    pub b2: Vec<f32>,
}

/// One layer: for every row of `w`, dot(row, x) plus that row's bias.
fn dense(w: &[Vec<f32>], b: &[f32], x: &[f32]) -> Vec<f32> {
    w.iter().zip(b).map(|(row, bias)| dot(row, x) + bias).collect()
}

/// Negative numbers become 0.0, in place.
fn relu(x: &mut [f32]) {
    for v in x.iter_mut() {
        *v = v.max(0.0);
    }
}

/// Scores of any size -> probabilities that add up to 1.
fn softmax(x: &[f32]) -> Vec<f32> {
    let top = x.iter().copied().fold(f32::NEG_INFINITY, f32::max);
    let exps: Vec<f32> = x.iter().map(|v| (v - top).exp()).collect();
    let total: f32 = exps.iter().sum();
    exps.iter().map(|e| e / total).collect()
}

/// The index of the largest value. The first one wins a tie.
fn argmax(x: &[f32]) -> usize {
    let mut best = 0;
    for i in 1..x.len() {
        if x[i] > x[best] {
            best = i;
        }
    }
    best
}

/// The probabilities for one frame: standardise, dense, relu, dense, softmax.
fn predict(model: &Model, features: &[f32]) -> Vec<f32> {
    let x: Vec<f32> = features
        .iter()
        .zip(&model.mean)
        .zip(&model.std)
        .map(|((v, mean), std)| (v - mean) / std)
        .collect();
    let mut hidden = dense(&model.w1, &model.b1, &x);
    relu(&mut hidden);
    let scores = dense(&model.w2, &model.b2, &hidden);
    softmax(&scores)
}
