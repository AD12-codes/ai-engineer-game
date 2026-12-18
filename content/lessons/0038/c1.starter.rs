// Lesson 38, challenge 1: counters that many threads can bump, the text /metrics returns,
// and a guard that counts open connections.
use std::sync::Arc;
use std::sync::atomic::{AtomicU64, Ordering};
use std::time::Duration;

/// Atomics are numbers many threads may change at once without a Mutex.
/// `#[derive(Default)]` gives `Metrics::default()` with every counter at zero.
#[derive(Default)]
pub struct Metrics {
    frames: AtomicU64,
    dropped: AtomicU64,
    predictions: AtomicU64,
    predict_nanos: AtomicU64,
    connections: AtomicU64,
}

impl Metrics {
    /// One frame arrived on a WebSocket.
    pub fn frame(&self) {
        todo!("fetch_add; note that this takes &self, not &mut self")
    }

    /// `n` frames were overwritten before anyone classified them.
    pub fn dropped(&self, n: u64) {
        todo!("add n")
    }

    /// One call to the model, and how long it took.
    pub fn predicted(&self, took: Duration) {
        todo!("one more prediction, and its time in nanoseconds")
    }

    /// Average prediction time in microseconds; 0.0 when there have been none.
    pub fn mean_predict_micros(&self) -> f64 {
        todo!("load both counters, guard the division, nanoseconds to microseconds")
    }

    /// The Prometheus text format: a `# TYPE name kind` line, then `name value`.
    pub fn render(&self) -> String {
        todo!("nine lines, each ending in a newline")
    }
}

/// Holding one of these means "a WebSocket is open".
pub struct ConnectionGuard {
    metrics: Arc<Metrics>,
}

impl ConnectionGuard {
    /// Count one more open connection and keep hold of the metrics.
    pub fn new(metrics: Arc<Metrics>) -> Self {
        todo!("connections + 1, then build the guard")
    }
}

/// Runs when the guard goes out of scope, however the function ends.
impl Drop for ConnectionGuard {
    fn drop(&mut self) {
        // TODO: connections - 1
    }
}
