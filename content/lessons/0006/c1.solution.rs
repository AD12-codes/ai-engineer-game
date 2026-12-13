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
        dot(a, b)
    }
}

impl Metric for Euclidean {
    fn score(&self, a: &[f32], b: &[f32]) -> f32 {
        let squares: f32 = a.iter().zip(b).map(|(x, y)| (x - y) * (x - y)).sum();
        -squares.sqrt()
    }
}

/// The k best records for the query, scored by any Metric, best first.
fn top_k_by<'a, M: Metric>(
    metric: &M,
    query: &[f32],
    records: &'a [Record],
    k: usize,
) -> Vec<(f32, &'a Record)> {
    let mut scored: Vec<(f32, &Record)> = records
        .iter()
        .map(|record| (metric.score(query, &record.vector), record))
        .collect();
    scored.sort_by(|a, b| b.0.total_cmp(&a.0));
    scored.truncate(k);
    scored
}

/// The k best records by cosine similarity. Same signature as in lesson 5.
fn top_k<'a>(query: &[f32], records: &'a [Record], k: usize) -> Vec<(f32, &'a Record)> {
    top_k_by(&Cosine, query, records, k)
}
