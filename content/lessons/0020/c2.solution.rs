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
    let mut scores = vec![0.0; n];
    for r in results {
        scores[r.index] = r.score;
    }
    scores
}

/// The caller's side: the positions of the `n` best scores, best first.
/// Equal scores keep their input order.
fn top_n(scores: &[f32], n: usize) -> Vec<usize> {
    let mut order: Vec<usize> = (0..scores.len()).collect();
    // sort_by is stable: indices with equal scores stay in input order.
    order.sort_by(|&a, &b| scores[b].total_cmp(&scores[a]));
    order.truncate(n);
    order
}
