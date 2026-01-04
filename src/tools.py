import time
from typing import Any

async def add_numbers(a: float, b: float) -> float:
    return a + b

async def get_server_time() -> float:
    return time.time()

TOOL_FUNCTIONS = {
    "add_numbers": add_numbers,
    "get_server_time": get_server_time,
}

async def execute_tool(name: str, arguments: dict[str, Any]) -> Any:
    if name not in TOOL_FUNCTIONS:
        raise ValueError(f"Unknown tool: {name}")
    
    func = TOOL_FUNCTIONS[name]
    try:
        # Simple argument unpacking. In a real app, we might want more robust validation/binding.
        # The MCP SDK might handle some validation against the schema, but we need to pass args to the function.
        return await func(**arguments)
    except TypeError as e:
        raise ValueError(f"Invalid arguments for tool {name}: {e}")
    except Exception as e:
        raise RuntimeError(f"Error executing tool {name}: {e}")
