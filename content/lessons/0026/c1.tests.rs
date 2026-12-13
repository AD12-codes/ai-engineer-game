#[cfg(test)]
mod tests {
    use super::*;

    fn args(pairs: &[(&str, &str)]) -> Args {
        pairs.iter().map(|(k, v)| (k.to_string(), v.to_string())).collect()
    }

    /// A tool written by the tests. It has state and does not override description.
    struct Prefix {
        prefix: String,
    }

    impl Tool for Prefix {
        fn name(&self) -> &str {
            "prefix"
        }

        fn call(&self, args: &Args) -> Result<String, String> {
            match args.get("text") {
                Some(text) => Ok(format!("{}{}", self.prefix, text)),
                None => Err("missing field `text`".to_string()),
            }
        }
    }

    fn server() -> Server {
        let mut server = Server::new();
        server.register(Box::new(Shout));
        server.register(Box::new(Hello));
        server
    }

    /// Hello has the lesson's name and description and greets by name.
    #[test]
    fn hello_greets_by_name() {
        assert_eq!(Hello.name(), "hello", "Hello's name should be \"hello\"");
        assert_eq!(Hello.description(), "Say hello to someone by name");
        let got = Hello.call(&args(&[("name", "Anshul")]));
        assert_eq!(got, Ok("Hello, Anshul!".to_string()), "hello with name=Anshul gave {got:?}");
    }

    /// Shout returns the text in capital letters.
    #[test]
    fn shout_uses_capitals() {
        assert_eq!(Shout.name(), "shout", "Shout's name should be \"shout\"");
        assert_eq!(Shout.description(), "Return the text in capital letters");
        let got = Shout.call(&args(&[("text", "it works")]));
        assert_eq!(got, Ok("IT WORKS".to_string()), "shout with text='it works' gave {got:?}");
    }

    /// A missing argument is an Err with a message naming the field, not a panic.
    #[test]
    fn missing_argument_is_an_err() {
        let got = Hello.call(&args(&[]));
        assert_eq!(got, Err("missing field `name`".to_string()), "hello with no arguments gave {got:?}");
        let got = Shout.call(&args(&[("name", "wrong key")]));
        assert_eq!(got, Err("missing field `text`".to_string()), "shout without text gave {got:?}");
    }

    /// MethodNotFound is -32601 and ToolNotFound is -32602.
    #[test]
    fn error_codes_follow_json_rpc() {
        let method = RpcError::MethodNotFound("tools/lisst".to_string()).code();
        assert_eq!(method, -32601, "MethodNotFound should be -32601, got {method}");
        let tool = RpcError::ToolNotFound("goodbye".to_string()).code();
        assert_eq!(tool, -32602, "ToolNotFound should be -32602, got {tool}");
    }

    /// list_tools gives (name, description) pairs sorted by name.
    #[test]
    fn listing_is_sorted_by_name() {
        let got = server().list_tools();
        let want = vec![
            ("hello".to_string(), "Say hello to someone by name".to_string()),
            ("shout".to_string(), "Return the text in capital letters".to_string()),
        ];
        assert_eq!(got, want, "expected hello before shout whatever the order of registration");
    }

    /// A successful call is Ok with is_error false.
    #[test]
    fn good_call_is_a_plain_result() {
        let got = server().call_tool("hello", &args(&[("name", "Anshul")]));
        let want = Ok(ToolResult { text: "Hello, Anshul!".to_string(), is_error: false });
        assert_eq!(got, want, "a good call should be Ok(ToolResult) with is_error false");
    }

    /// A tool's own Err becomes Ok(ToolResult) with is_error true, not an RpcError.
    #[test]
    fn tool_failure_is_a_result_with_is_error() {
        let got = server().call_tool("hello", &args(&[]));
        let want = Ok(ToolResult { text: "missing field `name`".to_string(), is_error: true });
        assert_eq!(got, want, "bad arguments are a tool result the model can read, with is_error true");
    }

    /// An unknown tool name is Err(RpcError::ToolNotFound) carrying the name.
    #[test]
    fn unknown_tool_is_a_protocol_error() {
        let got = server().call_tool("goodbye", &args(&[]));
        assert_eq!(got, Err(RpcError::ToolNotFound("goodbye".to_string())), "an unknown tool is a protocol error");
    }

    /// Any type that implements Tool can be registered, and the default description is "".
    #[test]
    fn a_new_tool_type_plugs_in() {
        let mut server = server();
        server.register(Box::new(Prefix { prefix: ">> ".to_string() }));
        let got = server.call_tool("prefix", &args(&[("text", "hi")]));
        assert_eq!(got, Ok(ToolResult { text: ">> hi".to_string(), is_error: false }));
        let listing = server.list_tools();
        assert_eq!(listing.len(), 3, "three tools are registered, the listing has {}", listing.len());
        assert_eq!(listing[1], ("prefix".to_string(), String::new()), "prefix sorts second and has the default description");
    }

    /// Registering a second tool under the same name replaces the first.
    #[test]
    fn same_name_replaces() {
        struct LoudHello;
        impl Tool for LoudHello {
            fn name(&self) -> &str {
                "hello"
            }
            fn call(&self, _args: &Args) -> Result<String, String> {
                Ok("HELLO!".to_string())
            }
        }
        let mut server = server();
        server.register(Box::new(LoudHello));
        assert_eq!(server.list_tools().len(), 2, "the name hello should still appear once");
        let got = server.call_tool("hello", &args(&[]));
        assert_eq!(got, Ok(ToolResult { text: "HELLO!".to_string(), is_error: false }), "the later registration wins");
    }
}
