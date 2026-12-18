#[cfg(test)]
mod tests {
    use super::*;

    /// The first label pushed is 1 of 1, a majority, so it is stable at once.
    #[test]
    fn the_first_label_is_stable_at_once() {
        let mut s = Smoother::new(15);
        let got = s.push("focused").to_string();
        assert_eq!(got, "focused", "after one \"focused\" the stable label was {got:?}");
    }

    /// With a full window of 15, seven new labels are not a majority and the eighth is.
    #[test]
    fn a_short_blip_does_not_change_it() {
        let mut s = Smoother::new(15);
        for _ in 0..15 {
            s.push("focused");
        }
        for i in 1..=7 {
            let got = s.push("away").to_string();
            assert_eq!(got, "focused", "{i} \"away\" of 15 is not a majority, but stable became {got:?}");
        }
        let got = s.push("away").to_string();
        assert_eq!(got, "away", "8 \"away\" of 15 is a majority, but stable was {got:?}");
    }

    /// The window forgets: with window 3, six old labels cannot outvote two new ones.
    #[test]
    fn the_window_forgets_old_labels() {
        let mut s = Smoother::new(3);
        for _ in 0..6 {
            s.push("a");
        }
        assert_eq!(s.push("b"), "a", "the window is [a, a, b]: no majority for b yet");
        let got = s.push("b").to_string();
        assert_eq!(got, "b", "the window is [a, b, b], so b holds 2 of 3. Got {got:?}: are you dropping the oldest label when the window is full?");
    }

    /// A tie changes nothing: with window 4, two against two keeps the old stable label.
    #[test]
    fn a_tie_keeps_the_old_label() {
        let mut s = Smoother::new(4);
        for label in ["a", "a", "a", "a", "b"] {
            s.push(label);
        }
        let got = s.push("b").to_string();
        assert_eq!(got, "a", "[a, a, b, b] is a tie, so stable stays \"a\" (the majority must be strict). Got {got:?}");
        assert_eq!(s.push("b"), "b", "[a, b, b, b]: b holds 3 of 4");
    }

    /// When the window is a mix with no majority, the stable label holds through all of it.
    #[test]
    fn no_majority_means_no_change() {
        let mut s = Smoother::new(5);
        for label in ["down", "down", "down", "away", "slouch", "away", "slouch", "focused"] {
            let got = s.push(label).to_string();
            assert_eq!(got, "down", "after {label:?} no label holds 3 of 5, so stable stays \"down\". Got {got:?}");
        }
    }

    /// flicker counts changes between neighbouring frames: with an even window, a label that alternates ties and never becomes stable.
    #[test]
    fn flicker_of_an_alternating_label() {
        let labels: Vec<&str> = (0..20).map(|i| if i % 2 == 0 { "focused" } else { "away" }).collect();
        let got = flicker(&labels, 16);
        assert_eq!(got, (19, 0), "20 alternating labels, window 16: 19 raw changes and no stable change (8 against 8 is a tie), got {got:?}");
        assert_eq!(flicker(&["a", "b", "a", "b"], 15), (3, 0), "the brief's example");
    }

    /// An odd window has no ties: once 15 alternating labels fill it, the majority swaps on every frame.
    #[test]
    fn an_odd_window_can_still_flicker() {
        let labels: Vec<&str> = (0..20).map(|i| if i % 2 == 0 { "focused" } else { "away" }).collect();
        let got = flicker(&labels, 15);
        assert_eq!(got, (19, 5), "window 15: frames 16 to 20 each tip the count to 8 against 7, so 5 stable changes, got {got:?}");
    }

    /// One real turn of the head is one raw change and one stable change; no frames is (0, 0).
    #[test]
    fn flicker_of_one_real_change() {
        let mut labels = vec!["focused"; 20];
        labels.extend(vec!["away"; 20]);
        let got = flicker(&labels, 15);
        assert_eq!(got, (1, 1), "20 focused then 20 away: one raw change, one stable change, got {got:?}");
        assert_eq!(flicker(&[], 15), (0, 0), "no frames, no changes");
        assert_eq!(flicker(&["a"], 15), (0, 0), "the first frame is not a change");
    }
}
