// Lesson 26, challenge 2: put the reply on the wire as one line of JSON.
// Reference solution.

/// What a tool call produced. is_error is true when the tool itself failed.
#[derive(Debug, PartialEq)]
struct ToolResult {
    text: String,
    is_error: bool,
}

/// A protocol error: the request itself could not be served.
#[derive(Debug, PartialEq)]
enum RpcError {
    MethodNotFound(String),
    ToolNotFound(String),
}

impl RpcError {
    fn code(&self) -> i32 {
        match self {
            RpcError::MethodNotFound(_) => -32601,
            RpcError::ToolNotFound(_) => -32602,
        }
    }

    fn message(&self) -> String {
        match self {
            RpcError::MethodNotFound(_) => "Method not found".to_string(),
            RpcError::ToolNotFound(_) => "tool not found".to_string(),
        }
    }
}

/// Make a string safe to put between double quotes in JSON.
fn escape(s: &str) -> String {
    let mut out = String::new();
    for c in s.chars() {
        match c {
            '"' => out.push_str("\\\""),
            '\\' => out.push_str("\\\\"),
            '\n' => out.push_str("\\n"),
            '\r' => out.push_str("\\r"),
            '\t' => out.push_str("\\t"),
            other => out.push(other),
        }
    }
    out
}

/// The JSON-RPC response line for a request with this id.
fn reply(id: u64, outcome: &Result<ToolResult, RpcError>) -> String {
    match outcome {
        Ok(result) => format!(
            r#"{{"jsonrpc":"2.0","id":{},"result":{{"content":[{{"type":"text","text":"{}"}}],"isError":{}}}}}"#,
            id,
            escape(&result.text),
            result.is_error
        ),
        Err(error) => format!(
            r#"{{"jsonrpc":"2.0","id":{},"error":{{"code":{},"message":"{}"}}}}"#,
            id,
            error.code(),
            escape(&error.message())
        ),
    }
}

/// A request (Some id) gets a reply. A notification (None) gets nothing.
fn respond(id: Option<u64>, outcome: &Result<ToolResult, RpcError>) -> Option<String> {
    id.map(|id| reply(id, outcome))
}
