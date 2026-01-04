# Dynamic Tools MCP Server

This is a Python-based Model Context Protocol (MCP) server that dynamically loads tool descriptions at runtime. It allows you to add, remove, or modify tools in a JSON file without restarting the server.

## Features

- **Dynamic Tool Loading**: Tool definitions are read from `tools.json` on every `tools/list` request.
- **Low-Level SDK Usage**: Built using the official `mcp` Python SDK's low-level server primitives, avoiding heavy web frameworks.
- **Async Support**: Fully asynchronous request handling.
- **Extensible**: Designed with a `ToolLoader` protocol to easily add other sources like S3.

## Prerequisites

- Python 3.13+
- `uv` package manager

## Installation

1. Clone the repository.
2. Install dependencies:
   ```bash
   uv sync
   ```

## Usage

### Running the Server

The server uses stdio transport. You can run it directly, but it is typically used by an MCP client (like Claude Desktop or an IDE extension).

To run it manually for testing (it will wait for JSON-RPC messages on stdin):

```bash
export MCP_TOOL_SOURCE=file
export MCP_TOOL_FILE=tools.json
uv run main.py
```

### Configuration

- `MCP_TOOL_SOURCE`: Source of tool definitions. Currently supports `file`.
- `MCP_TOOL_FILE`: Path to the JSON file containing tool definitions (default: `tools.json`).

### Tool Definition Format

The `tools.json` file should contain a JSON object where keys are tool names and values are tool definitions.

```json
{
  "add_numbers": {
    "description": "Add two numbers together",
    "input_schema": {
      "type": "object",
      "properties": {
        "a": { "type": "number" },
        "b": { "type": "number" }
      },
      "required": ["a", "b"]
    }
  }
}
```

### Extending Tool Sources

To add a new source (e.g., S3), implement the `ToolLoader` protocol in `src/loader.py` and update `src/server.py` to instantiate your new loader based on `MCP_TOOL_SOURCE`.

```python
class ToolLoader(Protocol):
    async def load_tools(self) -> Dict[str, ToolDefinition]:
        ...
```

## Why Low-Level SDK?

This server uses `mcp.server.lowlevel.Server` instead of high-level wrappers like `FastMCP`. High-level wrappers often register tools statically at startup using decorators. To achieve true runtime dynamism where tool definitions can change instantly without a restart, we need direct control over the `tools/list` and `tools/call` handlers, which the low-level API provides.
