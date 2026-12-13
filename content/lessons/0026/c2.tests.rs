#[cfg(test)]
mod tests {
    use super::*;

    fn ok(text: &str) -> Result<ToolResult, RpcError> {
        Ok(ToolResult { text: text.to_string(), is_error: false })
    }

    fn failed(text: &str) -> Result<ToolResult, RpcError> {
        Ok(ToolResult { text: text.to_string(), is_error: true })
    }

    /// A successful call is a result line with the text and isError false.
    #[test]
    fn success_is_a_result() {
        let got = reply(3, &ok("Hello, Anshul!"));
        let want = r#"{"jsonrpc":"2.0","id":3,"result":{"content":[{"type":"text","text":"Hello, Anshul!"}],"isError":false}}"#;
        assert_eq!(got, want, "the success line is wrong");
    }

    /// A tool's own failure is still a result line, with isError true.
    #[test]
    fn tool_failure_is_a_result_with_is_error_true() {
        let got = reply(4, &failed("missing field `name`"));
        let want = r#"{"jsonrpc":"2.0","id":4,"result":{"content":[{"type":"text","text":"missing field `name`"}],"isError":true}}"#;
        assert_eq!(got, want, "a tool failure keeps the result shape and flips isError");
    }

    /// An unknown tool is an error line with code -32602 and no result key.
    #[test]
    fn unknown_tool_is_an_error() {
        let got = reply(5, &Err(RpcError::ToolNotFound("goodbye".to_string())));
        let want = r#"{"jsonrpc":"2.0","id":5,"error":{"code":-32602,"message":"tool not found"}}"#;
        assert_eq!(got, want, "the protocol error line is wrong");
        assert!(!got.contains("result"), "an error response must not contain a result key");
    }

    /// An unknown method is an error line with code -32601.
    #[test]
    fn unknown_method_is_an_error() {
        let got = reply(9, &Err(RpcError::MethodNotFound("tools/lisst".to_string())));
        let want = r#"{"jsonrpc":"2.0","id":9,"error":{"code":-32601,"message":"Method not found"}}"#;
        assert_eq!(got, want, "the method-not-found line is wrong");
    }

    /// The id of the request is copied into the reply.
    #[test]
    fn id_is_echoed() {
        let got = reply(4096, &ok("x"));
        assert!(got.starts_with(r#"{"jsonrpc":"2.0","id":4096,"#), "the reply should start with the request's id, got {got}");
    }

    /// Quotes and newlines in the text are escaped, so the reply stays one valid line.
    #[test]
    fn text_is_escaped() {
        let got = reply(1, &ok("[1] \"KYC\" (kyc-2016#3)\nsource: C:\\docs"));
        let want = r#"{"jsonrpc":"2.0","id":1,"result":{"content":[{"type":"text","text":"[1] \"KYC\" (kyc-2016#3)\nsource: C:\\docs"}],"isError":false}}"#;
        assert_eq!(got, want, "pass the text through escape before quoting it");
        assert!(!got.contains('\n'), "a raw newline would break the one-message-per-line rule");
    }

    /// A request with an id gets Some(line), the same line reply builds.
    #[test]
    fn request_gets_a_reply() {
        let outcome = ok("IT WORKS");
        let got = respond(Some(2), &outcome);
        assert_eq!(got, Some(reply(2, &outcome)), "respond(Some(2), ..) should be Some(reply(2, ..))");
    }

    /// A notification has no id and gets no reply at all.
    #[test]
    fn notification_gets_nothing() {
        let got = respond(None, &ok("ignored"));
        assert_eq!(got, None, "a notification must not be answered, got {got:?}");
        let got = respond(None, &Err(RpcError::MethodNotFound("notifications/unknown".to_string())));
        assert_eq!(got, None, "not even an error is sent for a notification, got {got:?}");
    }
}
