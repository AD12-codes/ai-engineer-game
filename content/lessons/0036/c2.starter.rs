// Lesson 36, challenge 2: one trait, two classifiers, callers that cannot tell them apart.

pub const LABELS: [&str; 5] = ["focused", "away", "down", "slouch", "absent"];

/// GIVEN. What a classifier says about one frame.
#[derive(Debug, Clone, PartialEq)]
pub struct Prediction {
    pub label: String,
    pub confidence: f32,
    pub probs: Vec<f32>,
}

/// GIVEN. Anything that can turn one frame's features into a state.
/// `Send + Sync`: safe to share between threads.
pub trait Classifier: Send + Sync {
    fn predict(&self, features: &[f32]) -> Prediction;
}

/// Three rules: no face is "absent", a turned head is "away", the rest is "focused".
pub struct FakeClassifier;

/// Always answers the same label.
pub struct Stuck {
    pub label: String,
}

impl Classifier for FakeClassifier {
    fn predict(&self, features: &[f32]) -> Prediction {
        todo!("pick an index into LABELS from features[11] and features[0], then build the Prediction")
    }
}

impl Classifier for Stuck {
    fn predict(&self, features: &[f32]) -> Prediction {
        todo!("find self.label in LABELS; confidence 1.0, probs one-hot")
    }
}

/// None gives the rule-based fake, Some(label) a classifier stuck on that label.
pub fn choose(stuck_on: Option<&str>) -> Box<dyn Classifier> {
    todo!("match on the Option and box whichever type it calls for")
}

/// The share of frames on which `a` and `b` give the same label. 0.0 for no frames.
pub fn agreement(a: &dyn Classifier, b: &dyn Classifier, frames: &[Vec<f32>]) -> f32 {
    todo!("count matching labels and divide")
}
