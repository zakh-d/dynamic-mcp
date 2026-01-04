import json
import os
from typing import Protocol, Any, Dict, Optional
from dataclasses import dataclass

@dataclass
class ToolDefinition:
    name: str
    description: str
    input_schema: Dict[str, Any]

class ToolLoader(Protocol):
    async def load_tools(self) -> Dict[str, ToolDefinition]:
        ...

class FileToolLoader:
    def __init__(self, file_path: str):
        self.file_path = file_path

    async def load_tools(self) -> Dict[str, ToolDefinition]:
        if not os.path.exists(self.file_path):
            return {}
        
        try:
            with open(self.file_path, 'r') as f:
                data = json.load(f)
            
            tools = {}
            for name, info in data.items():
                tools[name] = ToolDefinition(
                    name=name,
                    description=info.get("description", ""),
                    input_schema=info.get("input_schema", {})
                )
            return tools
        except Exception as e:
            # In a real app, we might want to log this
            print(f"Error loading tools from {self.file_path}: {e}")
            return {}
