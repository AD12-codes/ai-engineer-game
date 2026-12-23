#[cfg(test)]
mod tests {
    use super::*;
    use std::sync::Mutex;

    fn fake_state() -> AppState {
        AppState { reranker: Arc::new(FakeReranker) }
    }

    fn request(query: &str, documents: &[&str]) -> RerankRequest {
        RerankRequest {
            query: query.to_string(),
            documents: documents.iter().map(|d| d.to_string()).collect(),
        }
    }

    /// A backend that fails with a message full of internal detail.
    struct BrokenReranker;
    impl Reranker for BrokenReranker {
        fn rerank(&self, _query: &str, _documents: Vec<String>) -> Result<Vec<f32>, String> {
            Err("AccessDeniedException: arn:aws:iam::111122223333:role/ragdocs-server is not authorized".to_string())
        }
    }

    /// A backend that answers, but far too late.
    struct SlowReranker;
    impl Reranker for SlowReranker {
        fn rerank(&self, _query: &str, documents: Vec<String>) -> Result<Vec<f32>, String> {
            thread::sleep(Duration::from_millis(1500));
            Ok(vec![0.5; documents.len()])
        }
    }

    /// A model that counts how often it is called.
    struct CountingReranker {
        calls: Mutex<usize>,
    }
    impl Reranker for CountingReranker {
        fn rerank(&self, _query: &str, documents: Vec<String>) -> Result<Vec<f32>, String> {
            *self.calls.lock().unwrap() += 1;
            Ok(vec![0.5; documents.len()])
        }
    }

    /// BadRequest becomes 400 and the caller is told what they did wrong.
    #[test]
    fn bad_request_is_400_with_its_message() {
        let got = ApiError::BadRequest("query must not be empty".to_string()).into_response();
        assert_eq!(got, (400, "query must not be empty".to_string()));
    }

    /// Model becomes 500 "model failed": the model's own error text is not sent to the caller.
    #[test]
    fn model_error_is_500_and_hides_the_detail() {
        let (status, message) = ApiError::Model("AccessDeniedException: arn:aws:iam::111122223333:role/ragdocs-server is not authorized".to_string()).into_response();
        assert_eq!(status, 500, "a failing model is our side: 500, not {status}");
        assert_eq!(message, "model failed", "the response must not carry the internal detail");
    }

    /// Timeout becomes 504 "model timed out": a different status from a model that answered with an error.
    #[test]
    fn timeout_is_504_model_timed_out() {
        let got = ApiError::Timeout(Elapsed).into_response();
        assert_eq!(got, (504, "model timed out".to_string()));
    }

    /// The From impl lets `?` turn an Elapsed into ApiError::Timeout.
    #[test]
    fn question_mark_converts_a_timeout() {
        fn fails() -> Result<u32, ApiError> {
            let waited: Result<u32, Elapsed> = Err(Elapsed);
            let value = waited?;
            Ok(value)
        }
        assert_eq!(fails(), Err(ApiError::Timeout(Elapsed)));
    }

    /// The lesson's curl: three scores in the order the documents were sent, about [0, 1, 0.333].
    #[test]
    fn scores_come_back_in_input_order() {
        let req = request(
            "late payment fee",
            &["Holiday list for 2026", "A late payment fee of 500 applies", "Fee schedule"],
        );
        let response = rerank(fake_state(), req).expect("the fake model never fails");
        let want = [0.0, 1.0, 0.33333334];
        assert_eq!(response.scores.len(), 3, "one score per document");
        for (i, (got, want)) in response.scores.iter().zip(want).enumerate() {
            assert!((got - want).abs() < 1e-6, "score {i} is {got}, expected {want}");
        }
    }

    /// A query of only spaces is refused with BadRequest("query must not be empty").
    #[test]
    fn blank_query_is_a_bad_request() {
        let got = rerank(fake_state(), request("   ", &["a"]));
        assert_eq!(got, Err(ApiError::BadRequest("query must not be empty".to_string())));
        let got = rerank(fake_state(), request("", &["a"]));
        assert_eq!(got, Err(ApiError::BadRequest("query must not be empty".to_string())));
    }

    /// No documents means no scores, and the model is not called at all.
    #[test]
    fn no_documents_gives_no_scores_without_calling_the_model() {
        let counter = Arc::new(CountingReranker { calls: Mutex::new(0) });
        let state = AppState { reranker: counter.clone() };
        let got = rerank(state.clone(), request("late fee", &[]));
        assert_eq!(got, Ok(RerankResponse { scores: vec![] }));
        assert_eq!(*counter.calls.lock().unwrap(), 0, "with nothing to score the model should not run");
        let got = rerank(state, request("late fee", &["a", "b"]));
        assert_eq!(got, Ok(RerankResponse { scores: vec![0.5, 0.5] }));
        assert_eq!(*counter.calls.lock().unwrap(), 1, "with documents the model runs once");
    }

    /// A model error becomes ApiError::Model carrying the model's text, for the server log.
    #[test]
    fn model_failure_becomes_api_error_model() {
        let state = AppState { reranker: Arc::new(BrokenReranker) };
        let got = rerank(state, request("fee", &["a"]));
        assert_eq!(got, Err(ApiError::Model("AccessDeniedException: arn:aws:iam::111122223333:role/ragdocs-server is not authorized".to_string())));
    }

    /// A backend that takes longer than UPSTREAM_LIMIT becomes ApiError::Timeout through `?`, and that answers 504.
    #[test]
    fn a_slow_backend_becomes_a_timeout() {
        let state = AppState { reranker: Arc::new(SlowReranker) };
        let started = std::time::Instant::now();
        let got = rerank(state, request("fee", &["a"]));
        assert_eq!(got, Err(ApiError::Timeout(Elapsed)), "use with_limit(UPSTREAM_LIMIT, ...) and `?` on its result");
        assert!(
            started.elapsed() < Duration::from_millis(1000),
            "the handler waited {:?}: it must give up after UPSTREAM_LIMIT, not wait for the model",
            started.elapsed()
        );
        let (status, message) = got.unwrap_err().into_response();
        assert_eq!((status, message.as_str()), (504, "model timed out"));
    }
}
