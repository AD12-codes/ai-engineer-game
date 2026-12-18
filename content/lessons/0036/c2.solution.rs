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
        let best = if features[11] < 0.5 {
            4 // face_seen is 0: nobody there
        } else if features[0].abs() > 0.25 {
            1 // yaw: the head is turned
        } else {
            0
        };
        let mut probs = vec![0.025; LABELS.len()];
        probs[best] = 0.9;
        Prediction { label: LABELS[best].to_string(), confidence: 0.9, probs }
    }
}

impl Classifier for Stuck {
    fn predict(&self, _features: &[f32]) -> Prediction {
        let best = LABELS.iter().position(|l| *l == self.label).unwrap_or(0);
        let mut probs = vec![0.0; LABELS.len()];
        probs[best] = 1.0;
        Prediction { label: self.label.clone(), confidence: 1.0, probs }
    }
}

/// None gives the rule-based fake, Some(label) a classifier stuck on that label.
pub fn choose(stuck_on: Option<&str>) -> Box<dyn Classifier> {
    match stuck_on {
        None => Box::new(FakeClassifier),
        Some(label) => Box::new(Stuck { label: label.to_string() }),
    }
}

/// The share of frames on which `a` and `b` give the same label. 0.0 for no frames.
pub fn agreement(a: &dyn Classifier, b: &dyn Classifier, frames: &[Vec<f32>]) -> f32 {
    if frames.is_empty() {
        return 0.0;
    }
    let same = frames.iter().filter(|f| a.predict(f).label == b.predict(f).label).count();
    same as f32 / frames.len() as f32
}
