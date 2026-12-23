#[cfg(test)]
mod tests {
    use super::*;
    use std::sync::atomic::{AtomicUsize, Ordering};
    use std::sync::Mutex;
    use std::time::Duration;

    fn texts(items: &[&str]) -> Vec<String> {
        items.iter().map(|t| t.to_string()).collect()
    }

    /// Returns [length of the text]. Fails on "BAD", panics on "PANIC".
    /// Records every text it was asked for, and how many calls ran at the same moment.
    struct Spy {
        delay_ms: u64,
        seen: Mutex<Vec<String>>,
        running: AtomicUsize,
        peak: AtomicUsize,
    }

    impl Spy {
        fn new(delay_ms: u64) -> Arc<Spy> {
            Arc::new(Spy { delay_ms, seen: Mutex::new(Vec::new()), running: AtomicUsize::new(0), peak: AtomicUsize::new(0) })
        }
        fn seen(&self) -> Vec<String> {
            let mut seen = self.seen.lock().unwrap().clone();
            seen.sort();
            seen
        }
    }

    impl EmbedOne for Spy {
        fn embed_one(&self, text: String) -> Result<Vec<f32>, String> {
            self.seen.lock().unwrap().push(text.clone());
            let now = self.running.fetch_add(1, Ordering::SeqCst) + 1;
            self.peak.fetch_max(now, Ordering::SeqCst);
            thread::sleep(Duration::from_millis(self.delay_ms));
            self.running.fetch_sub(1, Ordering::SeqCst);
            if text == "PANIC" {
                panic!("this panic is part of the test: the call blew up");
            }
            if text == "BAD" {
                return Err("cannot embed BAD".to_string());
            }
            Ok(vec![text.len() as f32])
        }
    }

    /// A model where the first text of a group is the slowest, so it finishes last.
    struct SlowFirst;
    impl EmbedOne for SlowFirst {
        fn embed_one(&self, text: String) -> Result<Vec<f32>, String> {
            let n: u64 = text.parse().expect("the test sends numbers");
            thread::sleep(Duration::from_millis(60 - 10 * (n % 4)));
            Ok(vec![n as f32])
        }
    }

    /// Three texts with two in flight give three vectors in the order of the texts.
    #[test]
    fn one_vector_per_text_in_order() {
        let spy = Spy::new(1);
        let got = embed_many(spy.clone(), texts(&["aa", "b", "cccc"]), 2).expect("no text fails, so this should be Ok");
        assert_eq!(got, vec![vec![2.0], vec![1.0], vec![4.0]], "vector i must belong to text i");
        assert_eq!(spy.seen(), texts(&["aa", "b", "cccc"]), "every text is embedded exactly once");
    }

    /// The order of the answers is the order of the texts, even when a later text finishes first.
    #[test]
    fn a_slow_first_text_does_not_change_the_order() {
        let got = embed_many(Arc::new(SlowFirst), texts(&["0", "1", "2", "3", "4", "5", "6", "7"]), 4).expect("should be Ok");
        let numbers: Vec<f32> = got.iter().map(|v| v[0]).collect();
        assert_eq!(
            numbers,
            vec![0.0, 1.0, 2.0, 3.0, 4.0, 5.0, 6.0, 7.0],
            "join the threads in the order you started them, not in the order they finish"
        );
    }

    /// With in_flight = 3 and ten texts, never more than three calls run at once, and more than one does.
    #[test]
    fn never_more_than_in_flight_at_once() {
        let spy = Spy::new(30);
        let all = texts(&["a", "b", "c", "d", "e", "f", "g", "h", "i", "j"]);
        embed_many(spy.clone(), all, 3).expect("should be Ok");
        let peak = spy.peak.load(Ordering::SeqCst);
        assert!(peak <= 3, "{peak} calls were running at the same moment, but in_flight is 3");
        assert!(peak >= 2, "only {peak} call ran at a time: start every thread of a group before joining any of them");
    }

    /// in_flight = 1 is one call after another.
    #[test]
    fn in_flight_of_one_is_sequential() {
        let spy = Spy::new(5);
        let got = embed_many(spy.clone(), texts(&["a", "bb", "ccc"]), 1).expect("should be Ok");
        assert_eq!(got.len(), 3);
        assert_eq!(spy.peak.load(Ordering::SeqCst), 1, "with in_flight = 1 no two calls may overlap");
    }

    /// The first failing call is returned, and the groups after it are never started.
    #[test]
    fn an_error_stops_the_later_groups() {
        let spy = Spy::new(1);
        let got = embed_many(spy.clone(), texts(&["a", "b", "BAD", "d", "e", "f"]), 2);
        assert_eq!(got, Err("cannot embed BAD".to_string()), "return the call's own message");
        assert_eq!(
            spy.seen(),
            texts(&["BAD", "a", "b", "d"]),
            "the third group (\"e\", \"f\") must never be sent: each call costs money"
        );
    }

    /// A panic inside one call becomes an Err, and the caller survives.
    #[test]
    fn a_panic_becomes_an_error() {
        let spy = Spy::new(1);
        let got = embed_many(spy, texts(&["a", "PANIC", "c"]), 3);
        assert_eq!(got, Err("embedding task panicked".to_string()));
    }

    /// No texts: no calls, and an empty Ok.
    #[test]
    fn empty_input_calls_nothing() {
        let spy = Spy::new(1);
        let got = embed_many(spy.clone(), Vec::new(), 8).expect("an empty list is not an error here");
        assert!(got.is_empty(), "expected no vectors, got {}", got.len());
        assert!(spy.seen().is_empty(), "the model must not be called for an empty list");
    }

    /// Every clone handed to a thread is dropped again when the work is done.
    #[test]
    fn no_handle_is_left_behind() {
        let spy = Spy::new(1);
        embed_many(spy.clone(), texts(&["a", "b", "c", "d", "e"]), 8).expect("should be Ok");
        let owners = Arc::strong_count(&spy);
        assert_eq!(owners, 1, "after embed_many returns only the test's own Arc should remain, found {owners}");
    }
}
