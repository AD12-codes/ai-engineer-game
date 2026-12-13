// Lesson 38, challenge 1: counters that many threads can bump, and the text /metrics returns.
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
        todo!("four fetch_add calls; note that this takes &self, not &mut self")
    }

    /// A generation that failed: it still counts as a request.
    pub fn record_error(&self) {
        todo!("bump requests and errors")
    }

    /// Completion tokens divided by generation seconds; 0.0 when no time has been recorded.
    pub fn tokens_per_second(&self) -> f64 {
        todo!("load both counters, turn microseconds into seconds, guard the division")
    }

    /// The Prometheus text format: a `# TYPE name kind` line, then `name value`.
    pub fn render(&self) -> String {
        todo!("six metrics, twelve lines, each ending in a newline")
    }
}
