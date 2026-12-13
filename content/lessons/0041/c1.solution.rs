#[derive(Debug, PartialEq)]
struct Record {
    id: u32,
    text: String,
    vector: Vec<f32>,
}

#[derive(Debug, PartialEq)]
enum SearchError {
    /// The query has no dimensions at all.
    EmptyQuery,
    /// A record's vector is not the same length as the query.
    DimensionMismatch { id: u32, expected: usize, found: usize },
}

fn dot(a: &[f32], b: &[f32]) -> f32 {
    a.iter().zip(b).map(|(x, y)| x * y).sum()
}

/// The dot product divided by both norms. May assume equal lengths.
/// Returns NaN when either vector is all zeros (0.0 / 0.0).
fn cosine(a: &[f32], b: &[f32]) -> f32 {
    dot(a, b) / (dot(a, a).sqrt() * dot(b, b).sqrt())
}

/// The k records most similar to `query`, best first, each with its score.
fn search<'a>(query: &[f32], records: &'a [Record], k: usize) -> Result<Vec<(f32, &'a Record)>, SearchError> {
    if query.is_empty() {
        return Err(SearchError::EmptyQuery);
    }
    let mut scored = Vec::new();
    for record in records {
        if record.vector.len() != query.len() {
            return Err(SearchError::DimensionMismatch {
                id: record.id,
                expected: query.len(),
                found: record.vector.len(),
            });
        }
        let score = cosine(query, &record.vector);
        if !score.is_nan() {
            scored.push((score, record));
        }
    }
    scored.sort_by(|a, b| b.0.total_cmp(&a.0));
    scored.truncate(k);
    Ok(scored)
}
