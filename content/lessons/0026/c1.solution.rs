// Lesson 26, challenge 1: the core of an MCP server without the crate. Reference solution.

use std::collections::HashMap;

/// The arguments of one call: argument name -> value.
type Args = HashMap<String, String>;

/// Anything the server can offer as a tool.
trait Tool {
    /// The name a client uses in tools/call.
    fn name(&self) -> &str;

    /// What the model reads to decide when to use the tool.
    /// This method has a default body, so an impl may leave it out.
    fn description(&self) -> &str {
        ""
    }

    /// Run the tool. Err is a message for the model, not a crash.
    fn call(&self, args: &Args) -> Result<String, String>;
}

/// A struct with no fields: it exists so there is a type to hang the tool on.
struct Hello;
struct Shout;

impl Tool for Hello {
    fn name(&self) -> &str {
        "hello"
    }

    fn description(&self) -> &str {
        "Say hello to someone by name"
    }

    fn call(&self, args: &Args) -> Result<String, String> {
        match args.get("name") {
            Some(name) => Ok(format!("Hello, {name}!")),
            None => Err("missing field `name`".to_string()),
        }
    }
}

impl Tool for Shout {
    fn name(&self) -> &str {
        "shout"
    }

    fn description(&self) -> &str {
        "Return the text in capital letters"
    }

    fn call(&self, args: &Args) -> Result<String, String> {
        match args.get("text") {
            Some(text) => Ok(text.to_uppercase()),
            None => Err("missing field `text`".to_string()),
        }
    }
}

/// A protocol error: the request itself could not be served.
#[derive(Debug, PartialEq)]
enum RpcError {
    /// The method (for example "tools/lisst") does not exist.
    MethodNotFound(String),
    /// tools/call named a tool the server does not have.
    ToolNotFound(String),
}

impl RpcError {
    /// The JSON-RPC 2.0 error code.
    fn code(&self) -> i32 {
        match self {
            RpcError::MethodNotFound(_) => -32601,
            RpcError::ToolNotFound(_) => -32602,
        }
    }
}

/// What a tool call produced. is_error is true when the tool itself failed.
#[derive(Debug, PartialEq)]
struct ToolResult {
    text: String,
    is_error: bool,
}

struct Server {
    tools: HashMap<String, Box<dyn Tool>>,
}

impl Server {
    fn new() -> Self {
        Server { tools: HashMap::new() }
    }

    /// Store the tool under its own name.
    fn register(&mut self, tool: Box<dyn Tool>) {
        let name = tool.name().to_string();
        self.tools.insert(name, tool);
    }

    /// (name, description) for every tool, sorted by name.
    fn list_tools(&self) -> Vec<(String, String)> {
        let mut listing: Vec<(String, String)> = self
            .tools
            .values()
            .map(|tool| (tool.name().to_string(), tool.description().to_string()))
            .collect();
        listing.sort();
        listing
    }

    /// Find the tool and run it.
    fn call_tool(&self, name: &str, args: &Args) -> Result<ToolResult, RpcError> {
        let tool = self
            .tools
            .get(name)
            .ok_or_else(|| RpcError::ToolNotFound(name.to_string()))?;
        let result = match tool.call(args) {
            Ok(text) => ToolResult { text, is_error: false },
            Err(text) => ToolResult { text, is_error: true },
        };
        Ok(result)
    }
}
