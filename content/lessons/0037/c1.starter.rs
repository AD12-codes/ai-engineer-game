// Lesson 37, challenge 1: frame an OpenAI-style stream by hand.
// In tinyserve, serde_json builds the JSON and axum writes the "data: " framing.
// Here you do both yourself, so you know exactly what goes down the wire.

/// GIVEN. One chat.completion.chunk body, with the keys in the same
/// (alphabetical) order serde_json prints them in the lesson.
/// `delta` must already be JSON text, for example `{}` or `{"content":"hi"}`.
/// `finish` is None while text is still coming.
fn chunk(id: &str, created: u64, model: &str, delta: &str, finish: Option<&str>) -> String {
    let finish = match finish {
        Some(reason) => json_string(reason),
        None => "null".to_string(),
    };
    format!(
        "{{\"choices\":[{{\"delta\":{},\"finish_reason\":{},\"index\":0}}],\"created\":{},\"id\":{},\"model\":{},\"object\":\"chat.completion.chunk\"}}",
        delta,
        finish,
        created,
        json_string(id),
        json_string(model),
    )
}

/// `s` as a JSON string literal, quotes included.
/// Escape `"` and `\` with a backslash, write newline, carriage return and tab
/// as `\n`, `\r`, `\t`, and any other character below U+0020 as `\u00XX`
/// (four lowercase hex digits). Everything else, including non-ASCII, is copied.
fn json_string(s: &str) -> String {
    todo!("push an opening quote, then each char (escaped where needed), then a closing quote")
}

/// One server-sent event: `data: `, the payload, then a blank line.
fn sse_event(data: &str) -> String {
    todo!("format the payload between \"data: \" and two newlines")
}

/// Every event of one streamed answer, in order:
/// the role chunk, one chunk per piece, the finish chunk, then [DONE].
fn stream_events(id: &str, created: u64, model: &str, pieces: &[&str], finish: &str) -> Vec<String> {
    todo!("build the deltas, wrap each with chunk() and sse_event(), end with [DONE]")
}
