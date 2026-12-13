#[cfg(test)]
mod tests {
    use super::*;

    const ID: &str = "chatcmpl-2";
    const CREATED: u64 = 1795719114;
    const MODEL: &str = "fake-ticket-triage";

    /// Plain text only gains the two surrounding quotes.
    #[test]
    fn json_string_wraps_plain_text_in_quotes() {
        let got = json_string("null, ");
        assert_eq!(got, "\"null, \"", "expected the text between two double quotes, got {got}");
        assert_eq!(json_string(""), "\"\"", "the empty string is two quotes");
    }

    /// A double quote becomes \" and a backslash becomes \\.
    #[test]
    fn json_string_escapes_quotes_and_backslashes() {
        let got = json_string("{\"intent\": ");
        assert_eq!(got, r#""{\"intent\": ""#, "the lesson's first piece should come out as it does in the lesson, got {got}");
        let got = json_string(r"C:\temp");
        assert_eq!(got, r#""C:\\temp""#, "a backslash must be doubled, got {got}");
    }

    /// Newline, carriage return and tab become the two-character escapes \n, \r and \t.
    #[test]
    fn json_string_escapes_line_breaks() {
        let got = json_string("line one\nline two\r\tend");
        assert_eq!(got, r#""line one\nline two\r\tend""#, "got {got}");
        assert!(!got.contains('\n'), "a real newline must never survive: it would end the SSE event early");
    }

    /// Other control characters use \u00XX, and non-ASCII text such as the rupee sign is copied as it is.
    #[test]
    fn json_string_handles_control_and_non_ascii() {
        let got = json_string("a\u{1}b\u{1f}");
        assert_eq!(got, r#""a\u0001b\u001f""#, "control characters below U+0020 need \\u00XX with lowercase hex, got {got}");
        let got = json_string("₹999 café");
        assert_eq!(got, "\"₹999 café\"", "non-ASCII characters are legal inside a JSON string and stay unchanged, got {got}");
    }

    /// sse_event puts "data: " in front and a blank line behind.
    #[test]
    fn sse_event_frames_the_payload() {
        assert_eq!(sse_event("[DONE]"), "data: [DONE]\n\n");
        assert_eq!(sse_event("{}"), "data: {}\n\n");
    }

    /// With no pieces there are still three events: role chunk, finish chunk, [DONE].
    #[test]
    fn empty_answer_still_has_three_events() {
        let got = stream_events(ID, CREATED, MODEL, &[], "stop");
        assert_eq!(got.len(), 3, "expected role chunk, finish chunk and [DONE], got {got:#?}");
        assert_eq!(
            got[0],
            "data: {\"choices\":[{\"delta\":{\"content\":\"\",\"role\":\"assistant\"},\"finish_reason\":null,\"index\":0}],\"created\":1795719114,\"id\":\"chatcmpl-2\",\"model\":\"fake-ticket-triage\",\"object\":\"chat.completion.chunk\"}\n\n",
            "the first event announces the role with an empty content"
        );
        assert_eq!(
            got[1],
            "data: {\"choices\":[{\"delta\":{},\"finish_reason\":\"stop\",\"index\":0}],\"created\":1795719114,\"id\":\"chatcmpl-2\",\"model\":\"fake-ticket-triage\",\"object\":\"chat.completion.chunk\"}\n\n",
            "the finish chunk has an empty delta and the finish reason"
        );
        assert_eq!(got[2], "data: [DONE]\n\n", "the stream ends with the literal [DONE]");
    }

    /// The lesson's three-token stream comes out byte for byte as the lesson shows it.
    #[test]
    fn reproduces_the_lessons_stream() {
        let got = stream_events(ID, CREATED, MODEL, &["{\"intent\": ", "\"billing\", ", "\"priority\": "], "length");
        let tail = ",\"created\":1795719114,\"id\":\"chatcmpl-2\",\"model\":\"fake-ticket-triage\",\"object\":\"chat.completion.chunk\"}\n\n";
        let want = vec![
            format!("data: {{\"choices\":[{{\"delta\":{{\"content\":\"\",\"role\":\"assistant\"}},\"finish_reason\":null,\"index\":0}}]{tail}"),
            format!("data: {{\"choices\":[{{\"delta\":{{\"content\":\"{{\\\"intent\\\": \"}},\"finish_reason\":null,\"index\":0}}]{tail}"),
            format!("data: {{\"choices\":[{{\"delta\":{{\"content\":\"\\\"billing\\\", \"}},\"finish_reason\":null,\"index\":0}}]{tail}"),
            format!("data: {{\"choices\":[{{\"delta\":{{\"content\":\"\\\"priority\\\": \"}},\"finish_reason\":null,\"index\":0}}]{tail}"),
            format!("data: {{\"choices\":[{{\"delta\":{{}},\"finish_reason\":\"length\",\"index\":0}}]{tail}"),
            "data: [DONE]\n\n".to_string(),
        ];
        assert_eq!(got.len(), want.len(), "expected {} events, got {}", want.len(), got.len());
        for (i, (g, w)) in got.iter().zip(&want).enumerate() {
            assert_eq!(g, w, "event {i} differs");
        }
    }

    /// A piece that contains a newline still gives exactly one event: only the framing may hold real newlines.
    #[test]
    fn a_newline_inside_a_piece_cannot_break_the_framing() {
        let got = stream_events(ID, CREATED, MODEL, &["first line\nsecond \"line\""], "stop");
        assert_eq!(got.len(), 4, "one piece gives four events, got {}", got.len());
        for (i, event) in got.iter().enumerate() {
            assert!(event.starts_with("data: "), "event {i} does not start with \"data: \": {event:?}");
            assert!(event.ends_with("\n\n"), "event {i} does not end with a blank line: {event:?}");
            let body = &event[..event.len() - 2];
            assert!(!body.contains('\n'), "event {i} has a raw newline inside its payload: {event:?}");
        }
        assert!(
            got[1].contains(r#"{"content":"first line\nsecond \"line\""}"#),
            "the piece should be escaped inside the delta, got {:?}", got[1]
        );
    }
}
