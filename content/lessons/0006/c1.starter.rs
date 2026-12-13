// Lesson 6, challenge 1: one search function, any way of scoring.

#[derive(Debug)]
struct Record {
    id: u32,
    text: String,
    vector: Vec<f32>,
}

fn dot(a: &[f32], b: &[f32]) -> f32 {
    a.iter().zip(b).map(|(x, y)| x * y).sum()
}

fn norm(a: &[f32]) -> f32 {
    dot(a, a).sqrt()
}

fn cosine(a: &[f32], b: &[f32]) -> f32 {
    dot(a, b) / (norm(a) * norm(b))
}

/// One question, many answers: how alike are these two vectors? Higher is more alike.
trait Metric {
    fn score(&self, a: &[f32], b: &[f32]) -> f32;
}

struct Cosine;
struct Dot;
struct Euclidean;

impl Metric for Cosine {
    fn score(&self, a: &[f32], b: &[f32]) -> f32 {
        cosine(a, b)
    }
}

impl Metric for Dot {
    fn score(&self, a: &[f32], b: &[f32]) -> f32 {
        todo!("the dot product of a and b")
    }
}

impl Metric for Euclidean {
    fn score(&self, a: &[f32], b: &[f32]) -> f32 {
        todo!("minus the distance: the square root of the sum of (x - y) squared, negated")
    }
}

/// The k best records for the query, scored by any Metric, best first.
fn top_k_by<'a, M: Metric>(
    metric: &M,
    query: &[f32],
    records: &'a [Record],
    k: usize,
) -> Vec<(f32, &'a Record)> {
    todo!("lesson 5's top_k, calling metric.score instead of cosine")
}

/// The k best records by cosine similarity. Same signature as in lesson 5.
fn top_k<'a>(query: &[f32], records: &'a [Record], k: usize) -> Vec<(f32, &'a Record)> {
    todo!("one line: call top_k_by with &Cosine")
}
