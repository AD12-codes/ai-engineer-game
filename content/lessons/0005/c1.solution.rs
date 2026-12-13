#[derive(Debug)]
struct Record {
    id: u32,
    text: String,
    vector: Vec<f32>,
}

/// Multiply matching positions and add the results, as one iterator chain.
fn dot(a: &[f32], b: &[f32]) -> f32 {
    a.iter().zip(b).map(|(x, y)| x * y).sum()
}

fn norm(a: &[f32]) -> f32 {
    dot(a, a).sqrt()
}

fn cosine(a: &[f32], b: &[f32]) -> f32 {
    dot(a, b) / (norm(a) * norm(b))
}

/// The k records most similar to the query, best first, as (score, &record).
fn top_k<'a>(query: &[f32], records: &'a [Record], k: usize) -> Vec<(f32, &'a Record)> {
    let mut scored: Vec<(f32, &Record)> = records
        .iter()
        .map(|record| (cosine(query, &record.vector), record))
        .collect();
    scored.sort_by(|a, b| b.0.total_cmp(&a.0));
    scored.truncate(k);
    scored
}

