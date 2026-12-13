// Lesson 26, challenge 1: the core of an MCP server without the crate.
// Replace each todo!() with your code. Keep the signatures as they are.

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
        todo!("the tool's name")
    }

    fn description(&self) -> &str {
        todo!("the tool's description")
    }

    fn call(&self, args: &Args) -> Result<String, String> {
        todo!("greet args[\"name\"], or Err when it is missing")
    }
}

impl Tool for Shout {
    fn name(&self) -> &str {
        todo!("the tool's name")
    }

    fn description(&self) -> &str {
        todo!("the tool's description")
    }

    fn call(&self, args: &Args) -> Result<String, String> {
        todo!("args[\"text\"] in capitals, or Err when it is missing")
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
        todo!("-32601 or -32602")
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
        todo!("insert into self.tools")
    }

    /// (name, description) for every tool, sorted by name.
    fn list_tools(&self) -> Vec<(String, String)> {
        todo!("collect the pairs, then sort")
    }

    /// Find the tool and run it.
    fn call_tool(&self, name: &str, args: &Args) -> Result<ToolResult, RpcError> {
        todo!("unknown name is Err; a tool's Ok and Err both become Ok(ToolResult)")
    }
}
