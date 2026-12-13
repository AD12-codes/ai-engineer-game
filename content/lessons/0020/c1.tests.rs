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

    /// A model that fails with a message full of internal detail.
    struct BrokenReranker;
    impl Reranker for BrokenReranker {
        fn rerank(&self, _query: &str, _documents: Vec<String>) -> Result<Vec<f32>, String> {
            Err("onnx: cannot open /models/secret/path.onnx".to_string())
        }
    }

    /// A model that panics, as a bug inside a library would.
    struct PanickingReranker;
    impl Reranker for PanickingReranker {
        fn rerank(&self, _query: &str, _documents: Vec<String>) -> Result<Vec<f32>, String> {
            panic!("this panic is part of the test: the model blew up");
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
        let (status, message) = ApiError::Model("onnx: cannot open /models/secret/path.onnx".to_string()).into_response();
        assert_eq!(status, 500, "a failing model is our fault: 500, not {status}");
        assert_eq!(message, "model failed", "the response must not carry the internal detail");
    }

    /// Task becomes 500 "internal error".
    #[test]
    fn task_error_is_500_internal_error() {
        let got = ApiError::Task(JoinError("task panicked".to_string())).into_response();
        assert_eq!(got, (500, "internal error".to_string()));
    }

    /// The From impl lets `?` turn a JoinError into ApiError::Task.
    #[test]
    fn question_mark_converts_a_join_error() {
        fn fails() -> Result<u32, ApiError> {
            let joined: Result<u32, JoinError> = Err(JoinError("task panicked".to_string()));
            let value = joined?;
            Ok(value)
        }
        assert_eq!(fails(), Err(ApiError::Task(JoinError("task panicked".to_string()))));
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
        assert_eq!(got, Err(ApiError::Model("onnx: cannot open /models/secret/path.onnx".to_string())));
    }

    /// A panic in the model becomes ApiError::Task through `?`, and that answers 500.
    #[test]
    fn panic_becomes_api_error_task() {
        let state = AppState { reranker: Arc::new(PanickingReranker) };
        let got = rerank(state, request("fee", &["a"]));
        assert_eq!(got, Err(ApiError::Task(JoinError("task panicked".to_string()))));
        let (status, message) = got.unwrap_err().into_response();
        assert_eq!((status, message.as_str()), (500, "internal error"));
    }
}
