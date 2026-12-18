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
        self.frames.fetch_add(1, Ordering::Relaxed);
    }

    /// `n` frames were overwritten before anyone classified them.
    pub fn dropped(&self, n: u64) {
        self.dropped.fetch_add(n, Ordering::Relaxed);
    }

    /// One call to the model, and how long it took.
    pub fn predicted(&self, took: Duration) {
        self.predictions.fetch_add(1, Ordering::Relaxed);
        self.predict_nanos.fetch_add(took.as_nanos() as u64, Ordering::Relaxed);
    }

    /// Average prediction time in microseconds; 0.0 when there have been none.
    pub fn mean_predict_micros(&self) -> f64 {
        let count = self.predictions.load(Ordering::Relaxed);
        if count == 0 {
            return 0.0;
        }
        self.predict_nanos.load(Ordering::Relaxed) as f64 / 1e3 / count as f64
    }

    /// The Prometheus text format: a `# TYPE name kind` line, then `name value`.
    pub fn render(&self) -> String {
        let seconds = self.predict_nanos.load(Ordering::Relaxed) as f64 / 1e9;
        format!(
            "# TYPE mirror_frames_total counter\n\
             mirror_frames_total {}\n\
             # TYPE mirror_dropped_total counter\n\
             mirror_dropped_total {}\n\
             # TYPE mirror_predict_seconds summary\n\
             mirror_predict_seconds_sum {:.6}\n\
             mirror_predict_seconds_count {}\n\
             # TYPE mirror_connections gauge\n\
             mirror_connections {}\n",
            self.frames.load(Ordering::Relaxed),
            self.dropped.load(Ordering::Relaxed),
            seconds,
            self.predictions.load(Ordering::Relaxed),
            self.connections.load(Ordering::Relaxed),
        )
    }
}

/// Holding one of these means "a WebSocket is open".
pub struct ConnectionGuard {
    metrics: Arc<Metrics>,
}

impl ConnectionGuard {
    /// Count one more open connection and keep hold of the metrics.
    pub fn new(metrics: Arc<Metrics>) -> Self {
        metrics.connections.fetch_add(1, Ordering::Relaxed);
        Self { metrics }
    }
}

/// Runs when the guard goes out of scope, however the function ends.
impl Drop for ConnectionGuard {
    fn drop(&mut self) {
        self.metrics.connections.fetch_sub(1, Ordering::Relaxed);
    }
}
