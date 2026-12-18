// Lesson 37, challenge 1: a stable label that does not flicker.
use std::collections::VecDeque;

/// Remembers the last `window` labels and reports a stable one.
pub struct Smoother {
    window: usize,
    recent: VecDeque<String>,
    stable: String,
}

impl Smoother {
    /// An empty smoother; the stable label starts as "".
    pub fn new(window: usize) -> Self {
        todo!("build the struct")
    }

    /// Record one frame's label and return the stable label after it.
    pub fn push(&mut self, label: &str) -> &str {
        todo!("forget the oldest if full, add the new one, count, maybe change self.stable")
    }
}

/// (how often the raw label changed, how often the stable label changed).
pub fn flicker(labels: &[&str], window: usize) -> (usize, usize) {
    todo!("push every label through a Smoother and compare with the frame before")
}
