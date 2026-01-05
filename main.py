import asyncio
from dynamic_mcp.server import main, create_app

# Expose app for uvicorn
app = create_app()

if __name__ == "__main__":
    asyncio.run(main())
