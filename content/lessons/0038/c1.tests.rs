#[cfg(test)]
mod tests {
    use super::*;
    use std::sync::Arc;

    /// A new Metrics renders every counter as zero and a rate of 0.0, with no division by zero.
    #[test]
    fn fresh_metrics_are_all_zero() {
        let m = Metrics::default();
        let rate = m.tokens_per_second();
        assert!(rate == 0.0, "with no time recorded the rate must be 0.0, got {rate} (NaN or inf means you divided by zero)");
        let text = m.render();
        assert!(text.contains("tinyserve_requests_total 0\n"), "expected a zero request counter, got:\n{text}");
        assert!(text.contains("tinyserve_tokens_per_second 0.0\n"), "expected a rate of 0.0, got:\n{text}");
    }

    /// The lesson's test: two good requests and one error give 3 requests, 1 error, 50 tokens and 50.0 tokens per second.
    #[test]
    fn tokens_per_second_is_tokens_over_generation_time() {
        let m = Metrics::default();
        m.record_ok(10, 30, Duration::from_millis(500));
        m.record_ok(10, 20, Duration::from_millis(500));
        m.record_error();
        let text = m.render();
        assert!(text.contains("tinyserve_requests_total 3\n"), "an error is a request too, got:\n{text}");
        assert!(text.contains("tinyserve_errors_total 1\n"), "got:\n{text}");
        assert!(text.contains("tinyserve_completion_tokens_total 50\n"), "got:\n{text}");
        assert!(text.contains("tinyserve_tokens_per_second 50.0\n"), "50 tokens in 1.0 s is 50.0, got:\n{text}");
    }

    /// The rate is completion tokens over generation time: prompt tokens and failed requests do not change it.
    #[test]
    fn rate_ignores_prompt_tokens_and_errors() {
        let m = Metrics::default();
        m.record_ok(5000, 13, Duration::from_millis(130));
        m.record_error();
        m.record_error();
        let rate = m.tokens_per_second();
        assert!((rate - 100.0).abs() < 1e-6, "13 tokens in 0.130 s is 100 per second, got {rate}");
    }

    /// Durations are kept in microseconds, so a 1.5 ms generation is not rounded down to zero.
    #[test]
    fn short_generations_are_not_lost() {
        let m = Metrics::default();
        m.record_ok(1, 3, Duration::from_micros(1500));
        let rate = m.tokens_per_second();
        assert!((rate - 2000.0).abs() < 1e-6, "3 tokens in 1500 microseconds is 2000 per second, got {rate}. Did you use as_millis or as_secs?");
    }

    /// render gives exactly twelve lines: a TYPE line before each of the six metrics, in the lesson's order.
    #[test]
    fn render_is_the_exact_prometheus_text() {
        let m = Metrics::default();
        m.record_ok(61, 13, Duration::from_micros(131_519));
        m.record_ok(61, 13, Duration::from_micros(131_519));
        let want = "# TYPE tinyserve_requests_total counter\n\
                    tinyserve_requests_total 2\n\
                    # TYPE tinyserve_errors_total counter\n\
                    tinyserve_errors_total 0\n\
                    # TYPE tinyserve_prompt_tokens_total counter\n\
                    tinyserve_prompt_tokens_total 122\n\
                    # TYPE tinyserve_completion_tokens_total counter\n\
                    tinyserve_completion_tokens_total 26\n\
                    # TYPE tinyserve_generation_seconds_total counter\n\
                    tinyserve_generation_seconds_total 0.263\n\
                    # TYPE tinyserve_tokens_per_second gauge\n\
                    tinyserve_tokens_per_second 98.8\n";
        let got = m.render();
        assert_eq!(got, want, "seconds need three decimals, the rate one decimal, and only the rate is a gauge");
    }

    /// Eight threads recording at once lose no updates: every one of the 8,000 requests is counted.
    #[test]
    fn many_threads_lose_no_updates() {
        let m = Arc::new(Metrics::default());
        std::thread::scope(|scope| {
            for _ in 0..8 {
                let m = Arc::clone(&m);
                scope.spawn(move || {
                    for i in 0..1000 {
                        if i % 10 == 0 {
                            m.record_error();
                        } else {
                            m.record_ok(2, 3, Duration::from_micros(10));
                        }
                    }
                });
            }
        });
        let text = m.render();
        assert!(text.contains("tinyserve_requests_total 8000\n"), "expected 8000 requests, got:\n{text}");
        assert!(text.contains("tinyserve_errors_total 800\n"), "expected 800 errors, got:\n{text}");
        assert!(text.contains("tinyserve_prompt_tokens_total 14400\n"), "expected 7200 x 2 prompt tokens, got:\n{text}");
        assert!(text.contains("tinyserve_completion_tokens_total 21600\n"), "expected 7200 x 3 completion tokens, got:\n{text}");
    }
}
