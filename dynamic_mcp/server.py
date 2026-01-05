import asyncio
import os
import sys
import logging
import jsonschema
from contextlib import asynccontextmanager

from mcp.server import InitializationOptions
from mcp.server.lowlevel import Server
from mcp.server.stdio import stdio_server
from mcp.server.streamable_http_manager import StreamableHTTPSessionManager
import mcp.types as types
from starlette.applications import Starlette
from starlette.routing import Mount
import uvicorn

from dynamic_mcp.loader import FileToolLoader, ToolLoader
from dynamic_mcp.tools import execute_tool

# Configure logging
logging.basicConfig(level=logging.INFO, stream=sys.stderr)
logger = logging.getLogger("dynamic-mcp-server")


class DynamicMCPServer:
    def __init__(self, tool_loader: ToolLoader):
        self.tool_loader = tool_loader
        self.server = Server("dynamic-tools-mcp")

        # Register handlers directly to the request_handlers dict
        self.server.request_handlers[types.ListToolsRequest] = self.list_tools
        self.server.request_handlers[types.CallToolRequest] = self.call_tool

        logger.info(f"Registered handlers: {list(self.server.request_handlers.keys())}")

        # Verify capabilities
        from mcp.server.lowlevel import NotificationOptions

        caps = self.server.get_capabilities(
            notification_options=NotificationOptions(), experimental_capabilities={}
        )
        logger.info(f"Server capabilities: {caps}")

    async def list_tools(self, req: types.ListToolsRequest) -> types.ServerResult:
        """
        Dynamically load tools from the configured source on every request.
        """
        logger.info("Received tools/list request")
        try:
            tool_definitions = await self.tool_loader.load_tools()

            tools_list = []
            for name, defn in tool_definitions.items():
                tools_list.append(
                    types.Tool(
                        name=name,
                        description=defn.description,
                        inputSchema=defn.input_schema,
                    )
                )

            return types.ServerResult(types.ListToolsResult(tools=tools_list))
        except Exception as e:
            logger.error(f"Error listing tools: {e}")
            # Return empty list or raise error depending on desired behavior.
            # MCP spec suggests returning error if something goes wrong.
            raise

    async def call_tool(self, req: types.CallToolRequest) -> types.ServerResult:
        """
        Execute a tool call.
        """
        name = req.params.name
        arguments = req.params.arguments or {}
        logger.info(f"Received tools/call request for tool: {name}")

        # We reload tools to validate existence and schema
        tool_definitions = await self.tool_loader.load_tools()
        if name not in tool_definitions:
            return types.ServerResult(
                types.CallToolResult(
                    content=[
                        types.TextContent(type="text", text=f"Tool {name} not found")
                    ],
                    isError=True,
                )
            )

        tool_def = tool_definitions[name]

        # Validate inputs against the loaded schema
        try:
            jsonschema.validate(instance=arguments, schema=tool_def.input_schema)
        except jsonschema.ValidationError as e:
            return types.ServerResult(
                types.CallToolResult(
                    content=[
                        types.TextContent(
                            type="text", text=f"Input validation error: {e.message}"
                        )
                    ],
                    isError=True,
                )
            )

        try:
            result = await execute_tool(name, arguments)
            return types.ServerResult(
                types.CallToolResult(
                    content=[types.TextContent(type="text", text=str(result))],
                    isError=False,
                )
            )
        except ValueError as e:
            return types.ServerResult(
                types.CallToolResult(
                    content=[types.TextContent(type="text", text=str(e))],
                    isError=True,
                )
            )
        except Exception as e:
            return types.ServerResult(
                types.CallToolResult(
                    content=[types.TextContent(type="text", text=str(e))],
                    isError=True,
                )
            )

    async def run_stdio(self):
        """
        Run the server using stdio transport.
        """
        async with stdio_server() as (read_stream, write_stream):
            await self.server.run(
                read_stream,
                write_stream,
                InitializationOptions(
                    server_name="dynamic-tools-mcp",
                    server_version="0.1.0",
                    capabilities=types.ServerCapabilities(
                        tools=types.ToolsCapability(listChanged=True)
                        # We can signal listChanged if we had a watcher,
                        # but here we just support dynamic listing.
                    ),
                ),
            )


def create_app():
    # Configuration
    tool_source = os.environ.get("MCP_TOOL_SOURCE", "file")

    if tool_source == "file":
        tool_file = os.environ.get("MCP_TOOL_FILE", "tools.json")
        loader = FileToolLoader(tool_file)
    else:
        logger.error(f"Unsupported tool source: {tool_source}")
        sys.exit(1)

    server = DynamicMCPServer(loader)

    # Create session manager
    session_manager = StreamableHTTPSessionManager(server.server)

    @asynccontextmanager
    async def lifespan(app):
        async with session_manager.run():
            yield

    return Starlette(
        routes=[Mount("/mcp", app=session_manager.handle_request)], lifespan=lifespan
    )


async def main():
    # Configuration
    tool_source = os.environ.get("MCP_TOOL_SOURCE", "file")
    transport = os.environ.get("MCP_TRANSPORT", "stdio")

    if tool_source == "file":
        tool_file = os.environ.get("MCP_TOOL_FILE", "tools.json")
        loader = FileToolLoader(tool_file)
    else:
        logger.error(f"Unsupported tool source: {tool_source}")
        sys.exit(1)

    server = DynamicMCPServer(loader)

    if transport == "stdio":
        await server.run_stdio()
    elif transport == "http":
        # For HTTP, we need to run uvicorn
        # This path is for running directly via python main.py
        # But typically you'd run uvicorn main:app
        logger.info("Starting HTTP server on http://0.0.0.0:8000")
        config = uvicorn.Config(
            create_app(), host="0.0.0.0", port=8000, log_level="info"
        )
        server = uvicorn.Server(config)
        await server.serve()
    else:
        logger.error(f"Unsupported transport: {transport}")
        sys.exit(1)


if __name__ == "__main__":
    asyncio.run(main())
