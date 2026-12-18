#[cfg(test)]
mod tests {
    use super::*;

    /// A new Metrics renders every counter as zero, and the mean is 0.0 with no division by zero.
    #[test]
    fn fresh_metrics_are_all_zero() {
        let m = Metrics::default();
        let mean = m.mean_predict_micros();
        assert!(mean == 0.0, "with no predictions the mean must be 0.0, got {mean} (NaN means you divided by zero)");
        let text = m.render();
        assert!(text.contains("mirror_frames_total 0\n"), "expected a zero frame counter, got:\n{text}");
        assert!(text.contains("mirror_predict_seconds_sum 0.000000\n"), "expected a sum of 0.000000, got:\n{text}");
        assert!(text.contains("mirror_connections 0\n"), "expected no connections, got:\n{text}");
    }

    /// frame adds one, dropped adds n, predicted adds one prediction.
    #[test]
    fn the_three_recorders_count() {
        let m = Metrics::default();
        for _ in 0..7 {
            m.frame();
        }
        m.dropped(3);
        m.dropped(1);
        m.predicted(Duration::from_micros(2));
        m.predicted(Duration::from_micros(4));
        m.predicted(Duration::from_micros(6));
        let text = m.render();
        assert!(text.contains("mirror_frames_total 7\n"), "7 frames, got:\n{text}");
        assert!(text.contains("mirror_dropped_total 4\n"), "3 + 1 dropped, got:\n{text}");
        assert!(text.contains("mirror_predict_seconds_count 3\n"), "3 predictions, got:\n{text}");
        let mean = m.mean_predict_micros();
        assert!((mean - 4.0).abs() < 1e-9, "2, 4 and 6 microseconds average 4.0, got {mean}");
    }

    /// Time is kept in nanoseconds, so a prediction of 300 ns is not rounded down to nothing.
    #[test]
    fn short_predictions_are_not_lost() {
        let m = Metrics::default();
        for _ in 0..1000 {
            m.predicted(Duration::from_nanos(300));
        }
        let mean = m.mean_predict_micros();
        assert!((mean - 0.3).abs() < 1e-9, "1000 predictions of 300 ns average 0.3 microseconds, got {mean}. Did you use as_micros or as_millis?");
        let text = m.render();
        assert!(text.contains("mirror_predict_seconds_sum 0.000300\n"), "300,000 ns is 0.000300 s, got:\n{text}");
    }

    /// render gives exactly the nine lines of the brief, in order.
    #[test]
    fn render_is_the_exact_prometheus_text() {
        let m = Arc::new(Metrics::default());
        for _ in 0..5 {
            m.frame();
        }
        m.dropped(2);
        m.predicted(Duration::from_nanos(1_500));
        m.predicted(Duration::from_nanos(2_500));
        m.predicted(Duration::from_nanos(996_000));
        let _open = ConnectionGuard::new(m.clone());
        let want = "# TYPE mirror_frames_total counter\n\
                    mirror_frames_total 5\n\
                    # TYPE mirror_dropped_total counter\n\
                    mirror_dropped_total 2\n\
                    # TYPE mirror_predict_seconds summary\n\
                    mirror_predict_seconds_sum 0.001000\n\
                    mirror_predict_seconds_count 3\n\
                    # TYPE mirror_connections gauge\n\
                    mirror_connections 1\n";
        let got = m.render();
        assert_eq!(got, want, "the sum needs six decimals, the summary has one TYPE line, and only connections is a gauge");
    }

    /// A guard counts a connection up when made and down when dropped, even on an early return.
    #[test]
    fn the_guard_counts_up_and_down() {
        fn serve(metrics: Arc<Metrics>, fail_early: bool) -> Result<(), String> {
            let _open = ConnectionGuard::new(metrics.clone());
            if !metrics.render().contains("mirror_connections 1\n") {
                return Err("the gauge should read 1 while the guard is held".to_string());
            }
            if fail_early {
                return Err("the browser went away".to_string()); // the guard is dropped here too
            }
            Ok(())
        }
        let m = Arc::new(Metrics::default());
        assert_eq!(serve(m.clone(), false), Ok(()));
        assert!(m.render().contains("mirror_connections 0\n"), "after a normal return the gauge should be back at 0, got:\n{}", m.render());
        assert_eq!(serve(m.clone(), true), Err("the browser went away".to_string()));
        assert!(m.render().contains("mirror_connections 0\n"), "after an early return the gauge should be back at 0, got:\n{}", m.render());
    }

    /// Eight threads recording at once lose no updates: all 8,000 frames and predictions are counted.
    #[test]
    fn many_threads_lose_no_updates() {
        let m = Arc::new(Metrics::default());
        std::thread::scope(|scope| {
            for _ in 0..8 {
                let m = Arc::clone(&m);
                scope.spawn(move || {
                    let _open = ConnectionGuard::new(m.clone());
                    for i in 0..1000 {
                        m.frame();
                        if i % 10 == 0 {
                            m.dropped(2);
                        }
                        m.predicted(Duration::from_nanos(500));
                    }
                });
            }
        });
        let text = m.render();
        assert!(text.contains("mirror_frames_total 8000\n"), "expected 8000 frames, got:\n{text}");
        assert!(text.contains("mirror_dropped_total 1600\n"), "expected 800 x 2 dropped, got:\n{text}");
        assert!(text.contains("mirror_predict_seconds_count 8000\n"), "expected 8000 predictions, got:\n{text}");
        assert!(text.contains("mirror_predict_seconds_sum 0.004000\n"), "8000 x 500 ns is 0.004 s, got:\n{text}");
        assert!(text.contains("mirror_connections 0\n"), "all eight guards were dropped, got:\n{text}");
    }
}
