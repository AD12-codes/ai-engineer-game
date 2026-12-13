#[cfg(test)]
mod tests {
    use super::*;
    use std::cell::RefCell;

    /// A fake model over six tokens. After token t it scores token t + 1 highest,
    /// so from the prompt [0] it writes tokens 1, 2, 3, 4 and then 5, which is end-of-generation.
    /// It records how many tokens it was shown on each call.
    struct Chain {
        seen: RefCell<Vec<usize>>,
    }

    const PIECES: [&str; 6] = ["<prompt>", "{\"intent\":", " \"billing\",", " \"priority\":", " \"high\"}", "<eog>"];

    impl Chain {
        fn new() -> Self {
            Chain { seen: RefCell::new(Vec::new()) }
        }
    }

    impl Model for Chain {
        fn logits(&self, tokens: &[u32]) -> Vec<f32> {
            self.seen.borrow_mut().push(tokens.len());
            let last = *tokens.last().expect("the model was called with no tokens") as usize;
            let mut scores = vec![-1.0; PIECES.len()];
            scores[(last + 1) % PIECES.len()] = 4.5;
            scores
        }
        fn is_eog(&self, token: u32) -> bool {
            token == 5
        }
        fn piece(&self, token: u32) -> &str {
            PIECES[token as usize]
        }
    }

    /// Run generate, collecting every piece into one String.
    fn run(model: &dyn Model, prompt: &[u32], max_tokens: u32) -> (String, Generation) {
        let mut text = String::new();
        let mut on_piece = |piece: &str| {
            text.push_str(piece);
            true
        };
        let params = GenParams { max_tokens, temperature: 0.0 };
        let result = generate(model, prompt, &params, &mut on_piece);
        (text, result)
    }

    /// argmax(&[0.1, 2.5, -1.0]) is 1.
    #[test]
    fn argmax_finds_the_largest() {
        let got = argmax(&[0.1, 2.5, -1.0]);
        assert_eq!(got, 1, "the largest score, 2.5, is at index 1; argmax gave {got}");
        let got = argmax(&[-3.0, -2.0, -9.0, -2.5]);
        assert_eq!(got, 1, "with all scores negative the largest is -2.0 at index 1; argmax gave {got}");
        let got = argmax(&[7.0]);
        assert_eq!(got, 0, "a single score is at index 0; argmax gave {got}");
    }

    /// On a tie the lowest index wins.
    #[test]
    fn argmax_tie_takes_the_first() {
        let got = argmax(&[1.0, 3.0, 3.0, 2.0]);
        assert_eq!(got, 1, "indexes 1 and 2 are both 3.0; expected the lower one, 1, got {got}");
    }

    /// The model's answer is emitted piece by piece and generation stops at end-of-generation.
    #[test]
    fn stops_at_end_of_generation() {
        let model = Chain::new();
        let (text, result) = run(&model, &[0], 128);
        assert_eq!(text, "{\"intent\": \"billing\", \"priority\": \"high\"}", "the pieces, joined, should be the JSON and nothing else");
        assert_eq!(result.finish_reason, FinishReason::Stop, "the model ended its answer, so the reason is Stop");
        assert_eq!(result.completion_tokens, 4, "four tokens were emitted; the end-of-generation token is not counted");
    }

    /// prompt_tokens is the length of the prompt.
    #[test]
    fn counts_the_prompt() {
        let model = Chain::new();
        let (_, result) = run(&model, &[3, 3, 0], 128);
        assert_eq!(result.prompt_tokens, 3, "the prompt had 3 tokens, got {}", result.prompt_tokens);
        assert_eq!(result.completion_tokens, 4, "after a prompt ending in token 0 the model writes 4 tokens");
    }

    /// When max_tokens runs out first, the reason is Length and exactly max_tokens pieces were emitted.
    #[test]
    fn stops_at_max_tokens() {
        let model = Chain::new();
        let (text, result) = run(&model, &[0], 2);
        assert_eq!(text, "{\"intent\": \"billing\",", "with max_tokens 2 only the first two pieces should be emitted");
        assert_eq!(result.completion_tokens, 2, "expected 2 completion tokens, got {}", result.completion_tokens);
        assert_eq!(result.finish_reason, FinishReason::Length, "max_tokens ran out before the model finished: Length");
    }

    /// An answer that fits exactly in max_tokens still reports Length, because the model never got to say it was done.
    #[test]
    fn exact_fit_is_length() {
        let model = Chain::new();
        let (text, result) = run(&model, &[0], 4);
        assert_eq!(text, "{\"intent\": \"billing\", \"priority\": \"high\"}");
        assert_eq!(result.completion_tokens, 4);
        assert_eq!(
            result.finish_reason,
            FinishReason::Length,
            "the loop ended on the max_tokens check before the end-of-generation token was sampled"
        );
    }

    /// Every chosen token is fed back: each call sees the whole history, one token longer than the last.
    #[test]
    fn feeds_each_token_back() {
        let model = Chain::new();
        let (_, _) = run(&model, &[0], 128);
        let seen = model.seen.borrow().clone();
        assert_eq!(
            seen,
            vec![1, 2, 3, 4, 5],
            "the model should be shown 1 token, then 2, ... (prompt plus everything generated so far); it saw lengths {seen:?}"
        );
    }

    /// Returning false from on_piece stops generation at once, with reason Stop.
    #[test]
    fn callback_can_stop_generation() {
        let model = Chain::new();
        let mut pieces: Vec<String> = Vec::new();
        let mut on_piece = |piece: &str| {
            pieces.push(piece.to_string());
            false
        };
        let params = GenParams { max_tokens: 128, temperature: 0.0 };
        let result = generate(&model, &[0], &params, &mut on_piece);
        assert_eq!(pieces, vec!["{\"intent\":".to_string()], "after a false, no further piece may be emitted");
        assert_eq!(result.completion_tokens, 1, "the piece that was handed over counts as one token");
        assert_eq!(result.finish_reason, FinishReason::Stop, "stopping on request is Stop, not Length");
        assert_eq!(model.seen.borrow().len(), 1, "the model must not be asked for another token after the consumer said stop");
    }

    /// A model that ends at once emits nothing: zero tokens, reason Stop.
    #[test]
    fn immediate_end_of_generation() {
        let model = Chain::new();
        let (text, result) = run(&model, &[0, 4], 128);
        assert_eq!(text, "", "after token 4 the model's top token is end-of-generation, so no text is emitted");
        assert_eq!(result.completion_tokens, 0);
        assert_eq!(result.finish_reason, FinishReason::Stop);
        assert_eq!(result.prompt_tokens, 2);
    }

    /// With max_tokens 0 the model is never called.
    #[test]
    fn zero_max_tokens_does_no_work() {
        let model = Chain::new();
        let (text, result) = run(&model, &[0], 0);
        assert_eq!(text, "");
        assert_eq!(result.completion_tokens, 0);
        assert_eq!(result.finish_reason, FinishReason::Length, "no room for any token: Length");
        assert_eq!(model.seen.borrow().len(), 0, "with max_tokens 0 the model should not be called at all");
    }
}
