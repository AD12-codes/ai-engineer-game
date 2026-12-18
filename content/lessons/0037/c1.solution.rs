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
        Self { window, recent: VecDeque::with_capacity(window), stable: String::new() }
    }

    /// Record one frame's label and return the stable label after it.
    pub fn push(&mut self, label: &str) -> &str {
        if self.recent.len() == self.window {
            self.recent.pop_front(); // forget the oldest
        }
        self.recent.push_back(label.to_string());

        // Only the label that just arrived can have gained a majority.
        let count = self.recent.iter().filter(|l| l.as_str() == label).count();
        if count * 2 > self.recent.len() && self.stable != label {
            self.stable = label.to_string();
        }
        &self.stable
    }
}

/// (how often the raw label changed, how often the stable label changed).
pub fn flicker(labels: &[&str], window: usize) -> (usize, usize) {
    let mut smoother = Smoother::new(window);
    let mut raw_changes = 0;
    let mut stable_changes = 0;
    let mut last_stable = String::new();
    for (i, label) in labels.iter().enumerate() {
        let stable = smoother.push(label).to_string();
        if i > 0 {
            if labels[i - 1] != *label {
                raw_changes += 1;
            }
            if stable != last_stable {
                stable_changes += 1;
            }
        }
        last_stable = stable;
    }
    (raw_changes, stable_changes)
}
