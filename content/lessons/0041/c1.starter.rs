// Lesson 41, challenge 1: week 1 from memory.
// Borrowed slices (lesson 3), Result and an error enum (lesson 4), top-k with a lifetime (lesson 5).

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

/// The dot product divided by both norms. May assume equal lengths.
/// Returns NaN when either vector is all zeros (0.0 / 0.0); do not special-case it here.
fn cosine(a: &[f32], b: &[f32]) -> f32 {
    todo!("dot(a, b) / (norm(a) * norm(b)), written with iterators or a loop")
}

/// The k records most similar to `query`, best first, each with its score.
fn search<'a>(query: &[f32], records: &'a [Record], k: usize) -> Result<Vec<(f32, &'a Record)>, SearchError> {
    todo!("check the query, check every record's length, score, drop NaN, sort, truncate")
}
