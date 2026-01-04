import asyncio
import os
import json
from src.loader import FileToolLoader
from src.tools import execute_tool

async def test_loader():
    print("Testing loader...")
    with open("test_tools.json", "w") as f:
        json.dump({
            "test_tool": {
                "description": "A test tool",
                "input_schema": {}
            }
        }, f)
    
    loader = FileToolLoader("test_tools.json")
    tools = await loader.load_tools()
    assert "test_tool" in tools
    assert tools["test_tool"].description == "A test tool"
    print("Loader test passed.")
    os.remove("test_tools.json")

async def test_execution():
    print("Testing execution...")
    result = await execute_tool("add_numbers", {"a": 10, "b": 20})
    assert result == 30
    print(f"add_numbers result: {result}")
    
    try:
        await execute_tool("unknown", {})
    except ValueError as e:
        print(f"Caught expected error: {e}")

    print("Execution test passed.")

async def main():
    await test_loader()
    await test_execution()

if __name__ == "__main__":
    asyncio.run(main())
