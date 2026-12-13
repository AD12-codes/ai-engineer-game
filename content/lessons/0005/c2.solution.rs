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

fn top_k<'a>(query: &[f32], records: &'a [Record], k: usize) -> Vec<(f32, &'a Record)> {
    let mut scored: Vec<(f32, &Record)> = records
        .iter()
        .map(|record| (cosine(query, &record.vector), record))
        .collect();
    scored.sort_by(|a, b| b.0.total_cmp(&a.0));
    scored.truncate(k);
    scored
}

/// The k records most like record `like`, best first, without that record itself.
fn neighbours<'a>(
    records: &'a [Record],
    like: u32,
    k: usize,
) -> Result<Vec<(f32, &'a Record)>, String> {
    let query = records
        .iter()
        .find(|record| record.id == like)
        .ok_or(format!("no record with id {}", like))?;
    let hits = top_k(&query.vector, records, k + 1)
        .into_iter()
        .filter(|(_, record)| record.id != query.id)
        .take(k)
        .collect();
    Ok(hits)
}
