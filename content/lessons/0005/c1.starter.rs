// Lesson 5, challenge 1: score, sort, keep the best k.

#[derive(Debug)]
struct Record {
    id: u32,
    text: String,
    vector: Vec<f32>,
}

/// Multiply matching positions and add the results, as one iterator chain.
fn dot(a: &[f32], b: &[f32]) -> f32 {
    todo!("a.iter(), then zip, map and sum")
}

fn norm(a: &[f32]) -> f32 {
    dot(a, a).sqrt()
}

fn cosine(a: &[f32], b: &[f32]) -> f32 {
    dot(a, b) / (norm(a) * norm(b))
}

/// The k records most similar to the query, best first, as (score, &record).
fn top_k<'a>(query: &[f32], records: &'a [Record], k: usize) -> Vec<(f32, &'a Record)> {
    todo!("score every record, sort by score with the highest first, cut to k")
}
