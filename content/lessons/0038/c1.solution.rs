use std::sync::atomic::{AtomicU64, Ordering};
use std::time::Duration;

/// Atomics are numbers many threads may change at once without a Mutex.
/// `#[derive(Default)]` gives `Metrics::default()` with every counter at zero.
#[derive(Default)]
pub struct Metrics {
    requests: AtomicU64,
    errors: AtomicU64,
    prompt_tokens: AtomicU64,
    completion_tokens: AtomicU64,
    generation_micros: AtomicU64,
}

impl Metrics {
    /// A generation that worked: one more request, its tokens, and how long it took.
    pub fn record_ok(&self, prompt_tokens: u32, completion_tokens: u32, took: Duration) {
        self.requests.fetch_add(1, Ordering::Relaxed);
        self.prompt_tokens.fetch_add(prompt_tokens as u64, Ordering::Relaxed);
        self.completion_tokens.fetch_add(completion_tokens as u64, Ordering::Relaxed);
        self.generation_micros.fetch_add(took.as_micros() as u64, Ordering::Relaxed);
    }

    /// A generation that failed: it still counts as a request.
    pub fn record_error(&self) {
        self.requests.fetch_add(1, Ordering::Relaxed);
        self.errors.fetch_add(1, Ordering::Relaxed);
    }

    /// Completion tokens divided by generation seconds; 0.0 when no time has been recorded.
    pub fn tokens_per_second(&self) -> f64 {
        let tokens = self.completion_tokens.load(Ordering::Relaxed);
        let seconds = self.generation_micros.load(Ordering::Relaxed) as f64 / 1e6;
        if seconds > 0.0 { tokens as f64 / seconds } else { 0.0 }
    }

    /// The Prometheus text format: a `# TYPE name kind` line, then `name value`.
    pub fn render(&self) -> String {
        let seconds = self.generation_micros.load(Ordering::Relaxed) as f64 / 1e6;
        format!(
            "# TYPE tinyserve_requests_total counter\n\
             tinyserve_requests_total {}\n\
             # TYPE tinyserve_errors_total counter\n\
             tinyserve_errors_total {}\n\
             # TYPE tinyserve_prompt_tokens_total counter\n\
             tinyserve_prompt_tokens_total {}\n\
             # TYPE tinyserve_completion_tokens_total counter\n\
             tinyserve_completion_tokens_total {}\n\
             # TYPE tinyserve_generation_seconds_total counter\n\
             tinyserve_generation_seconds_total {:.3}\n\
             # TYPE tinyserve_tokens_per_second gauge\n\
             tinyserve_tokens_per_second {:.1}\n",
            self.requests.load(Ordering::Relaxed),
            self.errors.load(Ordering::Relaxed),
            self.prompt_tokens.load(Ordering::Relaxed),
            self.completion_tokens.load(Ordering::Relaxed),
            seconds,
            self.tokens_per_second(),
        )
    }
}
