#[cfg(test)]
mod tests {
    use super::*;
    use std::cell::Cell;

    fn kyc() -> Hit {
        Hit {
            chunk_id: "kyc-2016#3".to_string(),
            title: "Master Direction - Know Your Customer (KYC) Direction, 2016".to_string(),
            source: "https://example.org/rbi/kyc-2016".to_string(),
            text: "Periodic updation of KYC at least once in every two years.".to_string(),
            score: 0.914,
        }
    }

    /// A fake ragdocs: answers with a fixed status and hits, or cannot be reached, and counts its calls.
    struct Fake {
        status: u16,
        hits: Vec<Hit>,
        down: bool,
        calls: Cell<u32>,
        last_k: Cell<u32>,
    }

    impl Fake {
        fn up(hits: Vec<Hit>) -> Fake {
            Fake { status: 200, hits, down: false, calls: Cell::new(0), last_k: Cell::new(0) }
        }
        fn status(status: u16) -> Fake {
            Fake { status, hits: vec![kyc()], down: false, calls: Cell::new(0), last_k: Cell::new(0) }
        }
        fn down() -> Fake {
            Fake { status: 0, hits: vec![], down: true, calls: Cell::new(0), last_k: Cell::new(0) }
        }
    }

    impl Backend for Fake {
        fn post_search(&self, _query: &str, k: u32) -> Result<Response, TransportError> {
            self.calls.set(self.calls.get() + 1);
            self.last_k.set(k);
            if self.down {
                return Err(TransportError("connection refused".to_string()));
            }
            Ok(Response { status: self.status, hits: self.hits.clone() })
        }
    }

    /// Each variant prints the message its #[error] attribute had in the lesson.
    #[test]
    fn display_gives_one_message_per_variant() {
        let bad_k = ToolError::BadK(99).to_string();
        assert_eq!(bad_k, "k must be between 1 and 20, got 99", "BadK(99) printed {bad_k:?}");
        let status = ToolError::Status(503).to_string();
        assert_eq!(status, "ragdocs answered with HTTP 503", "Status(503) printed {status:?}");
        let http = ToolError::Http(TransportError("timed out".to_string())).to_string();
        assert_eq!(http, "could not reach ragdocs: timed out", "Http printed {http:?}");
    }

    /// From<TransportError> wraps the transport error in the Http variant.
    #[test]
    fn from_wraps_in_http() {
        let got: ToolError = TransportError("timed out".to_string()).into();
        assert_eq!(got, ToolError::Http(TransportError("timed out".to_string())), "From should give the Http variant");
    }

    /// A good answer gives back the backend's hits, and k is passed through.
    #[test]
    fn search_returns_the_hits() {
        let fake = Fake::up(vec![kyc()]);
        let got = search(&fake, "KYC periodic updation", 1);
        assert_eq!(got, Ok(vec![kyc()]), "a 200 answer should give Ok(hits)");
        assert_eq!(fake.last_k.get(), 1, "the backend should be asked for k=1, it was asked for {}", fake.last_k.get());
    }

    /// k outside 1..=20 is BadK, and the backend is never called.
    #[test]
    fn bad_k_fails_before_any_call() {
        let fake = Fake::up(vec![kyc()]);
        assert_eq!(search(&fake, "KYC", 0), Err(ToolError::BadK(0)), "k=0 should be BadK(0)");
        assert_eq!(search(&fake, "KYC", 21), Err(ToolError::BadK(21)), "k=21 should be BadK(21)");
        assert_eq!(fake.calls.get(), 0, "validation comes first: the backend was called {} time(s)", fake.calls.get());
        assert!(search(&fake, "KYC", 1).is_ok(), "k=1 is allowed");
        assert!(search(&fake, "KYC", 20).is_ok(), "k=20 is allowed");
    }

    /// When the backend cannot be reached, the error comes out as ToolError::Http.
    #[test]
    fn transport_failure_becomes_http() {
        let got = search(&Fake::down(), "KYC", 5);
        assert!(matches!(got, Err(ToolError::Http(_))), "expected Err(ToolError::Http(_)), got {got:?}");
    }

    /// A status outside 200..=299 is ToolError::Status with that status.
    #[test]
    fn non_success_status_is_reported() {
        assert_eq!(search(&Fake::status(503), "KYC", 5), Err(ToolError::Status(503)), "HTTP 503 should be Status(503)");
        assert_eq!(search(&Fake::status(404), "KYC", 5), Err(ToolError::Status(404)), "HTTP 404 should be Status(404)");
        assert!(search(&Fake::status(204), "KYC", 5).is_ok(), "any 2xx status is a success");
    }

    /// search_docs renders hits as text for the model, and "No results." for none.
    #[test]
    fn tool_returns_rendered_text() {
        let got = search_docs(&Fake::up(vec![kyc()]), "KYC", 1);
        let want = "[1] Master Direction - Know Your Customer (KYC) Direction, 2016 (kyc-2016#3) score=0.91\nsource: https://example.org/rbi/kyc-2016\nPeriodic updation of KYC at least once in every two years.";
        assert_eq!(got, Ok(want.to_string()), "search_docs should return render(&hits)");
        let none = search_docs(&Fake::up(vec![]), "nothing", 5);
        assert_eq!(none, Ok("No results.".to_string()), "no hits should give Ok(\"No results.\")");
    }

    /// At the tool boundary every ToolError becomes its message as a String.
    #[test]
    fn tool_errors_become_text() {
        let bad_k = search_docs(&Fake::up(vec![]), "KYC", 99);
        assert_eq!(bad_k, Err("k must be between 1 and 20, got 99".to_string()), "k=99 at the tool boundary");
        let down = search_docs(&Fake::down(), "KYC", 5);
        assert_eq!(down, Err("could not reach ragdocs: connection refused".to_string()), "an unreachable backend at the tool boundary");
        let status = search_docs(&Fake::status(500), "KYC", 5);
        assert_eq!(status, Err("ragdocs answered with HTTP 500".to_string()), "HTTP 500 at the tool boundary");
    }
}
