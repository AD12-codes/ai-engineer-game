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
fn json_string(s: &str) -> String {
    let mut out = String::with_capacity(s.len() + 2);
    out.push('"');
    for c in s.chars() {
        match c {
            '"' => out.push_str("\\\""),
            '\\' => out.push_str("\\\\"),
            '\n' => out.push_str("\\n"),
            '\r' => out.push_str("\\r"),
            '\t' => out.push_str("\\t"),
            c if (c as u32) < 0x20 => out.push_str(&format!("\\u{:04x}", c as u32)),
            c => out.push(c),
        }
    }
    out.push('"');
    out
}

/// One server-sent event: `data: `, the payload, then a blank line.
fn sse_event(data: &str) -> String {
    format!("data: {data}\n\n")
}

/// Every event of one streamed answer, in order:
/// the role chunk, one chunk per piece, the finish chunk, then [DONE].
fn stream_events(id: &str, created: u64, model: &str, pieces: &[&str], finish: &str) -> Vec<String> {
    let mut events = Vec::with_capacity(pieces.len() + 3);
    let role = "{\"content\":\"\",\"role\":\"assistant\"}";
    events.push(sse_event(&chunk(id, created, model, role, None)));
    for piece in pieces {
        let delta = format!("{{\"content\":{}}}", json_string(piece));
        events.push(sse_event(&chunk(id, created, model, &delta, None)));
    }
    events.push(sse_event(&chunk(id, created, model, "{}", Some(finish))));
    events.push(sse_event("[DONE]"));
    events
}
