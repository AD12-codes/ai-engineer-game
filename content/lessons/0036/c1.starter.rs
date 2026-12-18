// Lesson 36, challenge 1: the forward pass over slices.
// Replace each todo!() with your code. Keep the signatures as they are.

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
    todo!("one output per row of w")
}

/// Negative numbers become 0.0, in place.
fn relu(x: &mut [f32]) {
    todo!("change the numbers where they are")
}

/// Scores of any size -> probabilities that add up to 1.
fn softmax(x: &[f32]) -> Vec<f32> {
    todo!("subtract the largest score, exp, divide by the sum")
}

/// The index of the largest value. The first one wins a tie.
fn argmax(x: &[f32]) -> usize {
    todo!("remember the best index so far")
}

/// The probabilities for one frame: standardise, dense, relu, dense, softmax.
fn predict(model: &Model, features: &[f32]) -> Vec<f32> {
    todo!("five steps, each one a line")
}
