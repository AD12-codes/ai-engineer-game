// Lesson 20, challenge 2: put scores back in input order, then rank them.
// Replace the two todo!() bodies. Keep the signatures.

/// One result from a reranking library that sorts for you:
/// `index` is the document's position in the request, `score` is its score.
#[derive(Debug, Clone, PartialEq)]
struct RerankResult {
    index: usize,
    score: f32,
}

/// The service's contract: one score per document, in the order the documents were sent.
/// `results` arrives best first; `n` is the number of documents.
fn scores_in_input_order(results: Vec<RerankResult>, n: usize) -> Vec<f32> {
    todo!("start from n zeros and write each score at its index")
}

/// The caller's side: the positions of the `n` best scores, best first.
/// Equal scores keep their input order.
fn top_n(scores: &[f32], n: usize) -> Vec<usize> {
    todo!("sort the indices 0..scores.len() by score, highest first, then keep n")
}
