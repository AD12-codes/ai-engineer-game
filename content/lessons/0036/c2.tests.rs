#[cfg(test)]
mod tests {
    use super::*;

    /// Twelve features with the two the fake reads: yaw (index 0) and face_seen (index 11).
    fn frame(yaw: f32, face_seen: f32) -> Vec<f32> {
        vec![yaw, 0.4, 0.0, 0.1, 0.1, 0.02, 0.15, 0.0, 0.85, 0.85, 0.3, face_seen]
    }

    /// A face looking straight ahead is "focused" with confidence 0.9.
    #[test]
    fn fake_says_focused_for_a_straight_face() {
        let p = FakeClassifier.predict(&frame(0.02, 1.0));
        assert_eq!(p.label, "focused", "yaw 0.02 with a face should be focused");
        assert!((p.confidence - 0.9).abs() < 1e-6, "confidence was {}, expected 0.9", p.confidence);
    }

    /// A head turned either way (yaw beyond 0.25 in size) is "away".
    #[test]
    fn fake_says_away_for_a_turned_head_either_side() {
        assert_eq!(FakeClassifier.predict(&frame(0.4, 1.0)).label, "away", "yaw 0.4");
        assert_eq!(FakeClassifier.predict(&frame(-0.4, 1.0)).label, "away", "yaw -0.4: use the absolute value");
        assert_eq!(FakeClassifier.predict(&frame(0.25, 1.0)).label, "focused", "exactly 0.25 is not beyond 0.25");
    }

    /// No face means "absent", whatever the other numbers say: that rule comes first.
    #[test]
    fn fake_checks_face_seen_first() {
        assert_eq!(FakeClassifier.predict(&frame(0.0, 0.0)).label, "absent");
        assert_eq!(FakeClassifier.predict(&frame(0.9, 0.0)).label, "absent", "a big yaw with no face is still absent");
    }

    /// probs has five values in LABELS order: 0.9 for the chosen label, 0.025 for the others.
    #[test]
    fn fake_probs_follow_the_label_order() {
        let p = FakeClassifier.predict(&frame(0.4, 1.0));
        let want = [0.025, 0.9, 0.025, 0.025, 0.025];
        assert_eq!(p.probs.len(), 5, "probs needs one value per label, got {:?}", p.probs);
        assert!(p.probs.iter().zip(want).all(|(g, w)| (g - w).abs() < 1e-6), "probs for \"away\" were {:?}, expected {want:?}", p.probs);
    }

    /// Stuck ignores the frame: always its label, confidence 1.0 and one-hot probs.
    #[test]
    fn stuck_always_gives_its_label() {
        let s = Stuck { label: "slouch".to_string() };
        for f in [frame(0.0, 1.0), frame(0.9, 1.0), frame(0.0, 0.0)] {
            let p = s.predict(&f);
            assert_eq!(p.label, "slouch");
            assert_eq!(p.probs, vec![0.0, 0.0, 0.0, 1.0, 0.0], "\"slouch\" is index 3 of LABELS");
            assert!((p.confidence - 1.0).abs() < 1e-6, "confidence was {}", p.confidence);
        }
    }

    /// choose hides the type: both boxes are used the same way and behave differently.
    #[test]
    fn choose_returns_either_type_behind_one_box() {
        let turned = frame(0.4, 1.0);
        let rule: Box<dyn Classifier> = choose(None);
        let stuck: Box<dyn Classifier> = choose(Some("down"));
        assert_eq!(rule.predict(&turned).label, "away", "choose(None) should be the rule-based fake");
        assert_eq!(stuck.predict(&turned).label, "down", "choose(Some(\"down\")) should be stuck on down");
    }

    /// agreement is the share of frames with the same label; no frames gives 0.0.
    #[test]
    fn agreement_counts_matching_labels() {
        let frames = vec![frame(0.0, 1.0), frame(0.4, 1.0), frame(0.0, 0.0)];
        let fake = FakeClassifier;
        let stuck = Stuck { label: "focused".to_string() };
        let got = agreement(&fake, &stuck, &frames);
        assert!((got - 1.0 / 3.0).abs() < 1e-6, "they agree on 1 frame of 3, got {got}");
        let itself = agreement(&fake, &fake, &frames);
        assert!((itself - 1.0).abs() < 1e-6, "a classifier agrees with itself on every frame, got {itself}");
        let none = agreement(&fake, &stuck, &[]);
        assert!(none == 0.0, "no frames must give 0.0, got {none} (NaN means you divided by zero)");
    }

    /// A boxed classifier can be handed to another thread, because the trait says Send + Sync.
    #[test]
    fn a_boxed_classifier_crosses_threads() {
        let boxed = choose(None);
        let label = std::thread::spawn(move || boxed.predict(&frame(0.0, 0.0)).label).join().unwrap();
        assert_eq!(label, "absent");
    }
}
