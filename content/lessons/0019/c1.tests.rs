#[cfg(test)]
mod tests {
    use super::*;
    use std::sync::atomic::{AtomicUsize, Ordering};

    fn fake_state() -> AppState {
        AppState { embedder: Arc::new(FakeEmbedder) }
    }

    fn request(texts: &[&str]) -> EmbedRequest {
        EmbedRequest { texts: texts.iter().map(|t| t.to_string()).collect() }
    }

    /// A backend that always fails with its own message, as Bedrock does without permission.
    struct BrokenEmbedder;
    impl Embedder for BrokenEmbedder {
        fn embed(&self, _texts: Vec<String>) -> Result<Vec<Vec<f32>>, String> {
            Err("AccessDeniedException: not authorized to call InvokeModel".to_string())
        }
    }

    /// A backend that counts how often it is called.
    struct CountingEmbedder {
        calls: AtomicUsize,
    }
    impl Embedder for CountingEmbedder {
        fn embed(&self, texts: Vec<String>) -> Result<Vec<Vec<f32>>, String> {
            self.calls.fetch_add(1, Ordering::SeqCst);
            Ok(texts.iter().map(|_| vec![1.0]).collect())
        }
    }

    /// An empty texts list is the caller's mistake: 400 with "texts must not be empty".
    #[test]
    fn empty_texts_is_a_bad_request() {
        let got = embed(fake_state(), request(&[]));
        match got {
            Err((status, message)) => {
                assert_eq!(status, 400, "an empty list is the caller's fault, so the status is 400, not {status}");
                assert_eq!(message, "texts must not be empty");
            }
            Ok(response) => panic!("expected Err((400, ..)) for an empty list, got Ok with {} vectors", response.vectors.len()),
        }
    }

    /// A refused request never reaches the embedder: that call would cost money.
    #[test]
    fn empty_texts_never_reach_the_embedder() {
        let counter = Arc::new(CountingEmbedder { calls: AtomicUsize::new(0) });
        let state = AppState { embedder: counter.clone() };
        let _ = embed(state.clone(), request(&[]));
        assert_eq!(counter.calls.load(Ordering::SeqCst), 0, "check for the empty list before calling the embedder");
        embed(state, request(&["a", "b"])).expect("two texts should be Ok");
        assert_eq!(counter.calls.load(Ordering::SeqCst), 1, "one request is one call to embed, with all its texts");
    }

    /// Two texts come back as two vectors of 256 numbers, each of length 1.
    #[test]
    fn two_texts_give_two_unit_vectors() {
        let response = embed(fake_state(), request(&["What is the fee?", "500 per transaction"]))
            .expect("the fake never fails, so this should be Ok");
        assert_eq!(response.vectors.len(), 2, "one vector per text");
        for v in &response.vectors {
            assert_eq!(v.len(), DIM, "each vector has {DIM} numbers");
            let norm = v.iter().map(|x| x * x).sum::<f32>().sqrt();
            assert!((norm - 1.0).abs() < 1e-4, "norm is {norm}, expected 1");
        }
    }

    /// The vectors are the embedder's own output, in the order of the texts.
    #[test]
    fn vectors_keep_the_order_of_the_texts() {
        let response = embed(fake_state(), request(&["alpha", "beta", "alpha"])).expect("should be Ok");
        assert_eq!(response.vectors[0], fake_vector("alpha"), "vector 0 should be the vector for \"alpha\"");
        assert_eq!(response.vectors[1], fake_vector("beta"), "vector 1 should be the vector for \"beta\"");
        assert_eq!(response.vectors[0], response.vectors[2], "the same text gives the same vector");
    }

    /// When the embedder returns Err, the handler answers 500 with the embedder's message.
    #[test]
    fn backend_error_becomes_500() {
        let state = AppState { embedder: Arc::new(BrokenEmbedder) };
        let got = embed(state, request(&["hi"]));
        match got {
            Err((status, message)) => {
                assert_eq!(status, 500, "a failing backend is the server's side: 500, not {status}");
                assert_eq!(
                    message, "AccessDeniedException: not authorized to call InvokeModel",
                    "pass the embedder's own message on unchanged"
                );
            }
            Ok(_) => panic!("the embedder returned Err, so the handler must return Err((500, ..))"),
        }
    }

    /// The state can serve many requests, and no clone of the Arc is left behind afterwards.
    #[test]
    fn state_is_shared_not_used_up() {
        let state = fake_state();
        for _ in 0..3 {
            let response = embed(state.clone(), request(&["again"])).expect("should be Ok");
            assert_eq!(response.vectors.len(), 1);
        }
        let owners = Arc::strong_count(&state.embedder);
        assert_eq!(owners, 1, "after the requests finish only the test's own Arc should remain, found {owners}");
    }
}
