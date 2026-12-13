#[cfg(test)]
mod tests {
    use super::*;
    use std::thread::ThreadId;

    fn batch(texts: &[&str]) -> Vec<String> {
        texts.iter().map(|t| t.to_string()).collect()
    }

    /// A model that records every thread it was called on.
    struct ThreadSpy {
        seen: Mutex<Vec<ThreadId>>,
    }
    impl Embedder for ThreadSpy {
        fn embed(&self, texts: Vec<String>) -> Result<Vec<Vec<f32>>, String> {
            self.seen.lock().unwrap().push(thread::current().id());
            Ok(texts.iter().map(|_| vec![0.0]).collect())
        }
    }

    /// Through a plain `&self`, embed reaches the model and returns its vectors.
    #[test]
    fn embed_works_through_a_shared_reference() {
        let shared = SharedModel::new();
        let got = shared.embed(batch(&["ab", "c"])).expect("the model should succeed");
        assert_eq!(got, vec![vec![2.0, 195.0], vec![1.0, 99.0]], "expected the model's own vectors for \"ab\" and \"c\"");
    }

    /// Each call changes the model behind the lock: three calls, calls() is 3.
    #[test]
    fn every_call_reaches_the_same_model() {
        let shared = SharedModel::new();
        for _ in 0..3 {
            shared.embed(batch(&["x"])).expect("should be Ok");
        }
        assert_eq!(shared.calls(), 3, "all three calls should have gone through the one TinyModel");
    }

    /// The model's own error passes through unchanged, and the lock is free again afterwards.
    #[test]
    fn model_error_passes_through() {
        let shared = SharedModel::new();
        let got = shared.embed(batch(&["ok", ""]));
        assert_eq!(got, Err("cannot embed an empty text".to_string()));
        assert!(shared.embed(batch(&["ok"])).is_ok(), "a failed call must not leave the model unusable");
    }

    /// If a thread panicked while holding the lock, embed returns Err("model lock poisoned").
    #[test]
    fn poisoned_lock_is_an_error_not_a_panic() {
        let shared = Arc::new(SharedModel::new());
        let other = shared.clone();
        let _ = thread::spawn(move || {
            let _guard = other.model.lock().unwrap();
            panic!("this panic is part of the test: it poisons the lock");
        })
        .join();
        let got = shared.embed(batch(&["x"]));
        assert_eq!(got, Err("model lock poisoned".to_string()), "use map_err on lock(), not unwrap()");
    }

    /// Four batches come back as four results in the order they were given.
    #[test]
    fn batches_come_back_in_order() {
        let embedder: Arc<dyn Embedder> = Arc::new(SharedModel::new());
        let batches = vec![batch(&["a"]), batch(&["bb", "b"]), batch(&["ccc"]), batch(&["dddd"])];
        let got = embed_batches(embedder, batches);
        assert_eq!(got.len(), 4, "one result per batch");
        let first_numbers: Vec<f32> = got.iter().map(|r| r.as_ref().expect("every batch should succeed")[0][0]).collect();
        assert_eq!(first_numbers, vec![1.0, 2.0, 3.0, 4.0], "result i must belong to batch i");
        assert_eq!(got[1].as_ref().unwrap().len(), 2, "the second batch had two texts");
    }

    /// One failing batch gives an Err in its own slot and leaves the other results alone.
    #[test]
    fn one_bad_batch_does_not_spoil_the_rest() {
        let embedder: Arc<dyn Embedder> = Arc::new(SharedModel::new());
        let got = embed_batches(embedder, vec![batch(&["a"]), batch(&[""]), batch(&["ccc"])]);
        assert!(got[0].is_ok(), "batch 0 is fine");
        assert_eq!(got[1], Err("cannot embed an empty text".to_string()));
        assert!(got[2].is_ok(), "batch 2 is fine");
    }

    /// Eight threads share one model: all eight calls are counted and no clone of the Arc is left over.
    #[test]
    fn eight_threads_share_one_model() {
        let shared = Arc::new(SharedModel::new());
        let as_embedder: Arc<dyn Embedder> = shared.clone();
        let batches: Vec<Vec<String>> = (0..8).map(|i| vec![format!("text {i}")]).collect();
        let got = embed_batches(as_embedder, batches);
        assert_eq!(got.len(), 8);
        assert!(got.iter().all(|r| r.is_ok()), "every batch should succeed");
        assert_eq!(shared.calls(), 8, "the Mutex must let every thread in, one at a time: expected 8 calls");
        let owners = Arc::strong_count(&shared);
        assert_eq!(owners, 1, "every thread's clone should be dropped by the time you return, found {owners} owners");
    }

    /// Every batch runs on a thread of its own, not on the caller's thread.
    #[test]
    fn each_batch_gets_its_own_thread() {
        let spy = Arc::new(ThreadSpy { seen: Mutex::new(Vec::new()) });
        let got = embed_batches(spy.clone(), vec![batch(&["a"]), batch(&["b"]), batch(&["c"])]);
        assert_eq!(got.len(), 3);
        let seen = spy.seen.lock().unwrap();
        assert_eq!(seen.len(), 3, "the model should be called once per batch");
        assert!(
            seen.iter().all(|id| *id != thread::current().id()),
            "a batch ran on the calling thread. Use thread::spawn for each batch."
        );
    }
}
