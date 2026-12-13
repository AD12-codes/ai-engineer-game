#[cfg(test)]
mod tests {
    use super::*;
    use std::sync::Mutex;
    use std::thread::ThreadId;

    fn fake_state() -> AppState {
        AppState { embedder: Arc::new(FakeEmbedder) }
    }

    fn request(texts: &[&str]) -> EmbedRequest {
        EmbedRequest { texts: texts.iter().map(|t| t.to_string()).collect() }
    }

    /// A model that always fails with its own message.
    struct BrokenEmbedder;
    impl Embedder for BrokenEmbedder {
        fn embed(&self, _texts: Vec<String>) -> Result<Vec<Vec<f32>>, String> {
            Err("onnx session failed".to_string())
        }
    }

    /// A model that panics, as a bug inside a library would.
    struct PanickingEmbedder;
    impl Embedder for PanickingEmbedder {
        fn embed(&self, _texts: Vec<String>) -> Result<Vec<Vec<f32>>, String> {
            panic!("this panic is part of the test: the model blew up");
        }
    }

    /// A model that remembers which thread called it.
    struct ThreadSpy {
        seen: Mutex<Option<ThreadId>>,
    }
    impl Embedder for ThreadSpy {
        fn embed(&self, texts: Vec<String>) -> Result<Vec<Vec<f32>>, String> {
            *self.seen.lock().unwrap() = Some(thread::current().id());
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

    /// Two texts come back as two vectors of 384 numbers, each of length 1.
    #[test]
    fn two_texts_give_two_unit_vectors() {
        let response = embed(fake_state(), request(&["What is the fee?", "500 per transaction"]))
            .expect("the fake model never fails, so this should be Ok");
        assert_eq!(response.vectors.len(), 2, "one vector per text");
        for v in &response.vectors {
            assert_eq!(v.len(), DIM, "each vector has {DIM} numbers");
            let norm = v.iter().map(|x| x * x).sum::<f32>().sqrt();
            assert!((norm - 1.0).abs() < 1e-4, "norm is {norm}, expected 1");
        }
    }

    /// The vectors are the model's own output, in the order of the texts.
    #[test]
    fn vectors_keep_the_order_of_the_texts() {
        let response = embed(fake_state(), request(&["alpha", "beta", "alpha"])).expect("should be Ok");
        assert_eq!(response.vectors[0], fake_vector("alpha"), "vector 0 should be the model's vector for \"alpha\"");
        assert_eq!(response.vectors[1], fake_vector("beta"), "vector 1 should be the model's vector for \"beta\"");
        assert_eq!(response.vectors[0], response.vectors[2], "the same text gives the same vector");
    }

    /// When the model returns Err, the handler answers 500 with the model's message.
    #[test]
    fn model_error_becomes_500() {
        let state = AppState { embedder: Arc::new(BrokenEmbedder) };
        let got = embed(state, request(&["hi"]));
        match got {
            Err((status, message)) => {
                assert_eq!(status, 500, "a failing model is the server's fault: 500, not {status}");
                assert_eq!(message, "onnx session failed", "pass the model's own message on");
            }
            Ok(_) => panic!("the model returned Err, so the handler must return Err((500, ..))"),
        }
    }

    /// The model runs on a different thread from the one that called the handler.
    #[test]
    fn model_runs_on_another_thread() {
        let spy = Arc::new(ThreadSpy { seen: Mutex::new(None) });
        let state = AppState { embedder: spy.clone() };
        let response = embed(state, request(&["a", "b"])).expect("should be Ok");
        assert_eq!(response.vectors.len(), 2);
        let ran_on = spy.seen.lock().unwrap().expect("the model was never called");
        assert_ne!(
            ran_on,
            thread::current().id(),
            "the model ran on the handler's own thread. Move it into thread::spawn(move || ...) and join."
        );
    }

    /// A panic inside the model does not take the handler down: it answers 500 "embedding task panicked".
    #[test]
    fn panic_in_the_model_becomes_500() {
        let state = AppState { embedder: Arc::new(PanickingEmbedder) };
        let got = embed(state, request(&["hi"]));
        match got {
            Err((status, message)) => {
                assert_eq!(status, 500);
                assert_eq!(message, "embedding task panicked");
            }
            Ok(_) => panic!("the model panicked, so the handler must return Err((500, ..))"),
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
