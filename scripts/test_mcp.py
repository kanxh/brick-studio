"""Smoke-test both MCP servers (brickcad & bricklink-studio) over real stdio MCP protocol."""
from __future__ import annotations

import asyncio
import json
import os
from pathlib import Path

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

ROOT = Path(__file__).resolve().parents[1]


async def test_server(name: str, cfg: dict, sample_tool: str, sample_args: dict) -> None:
    env = {**os.environ, **cfg.get("env", {})}
    params = StdioServerParameters(command=cfg["command"], args=cfg["args"], env=env)
    async with stdio_client(params) as (read, write):
        async with ClientSession(read, write) as session:
            init = await session.initialize()
            tools = await session.list_tools()
            res = await session.call_tool(sample_tool, sample_args)
            preview = str(res.content[0].text if res.content and hasattr(res.content[0], "text") else res.content)[:220]
            info = getattr(init, "server_info", None) or getattr(init, "serverInfo", None)
            print(
                f"[OK] {name}: server={info.name} v{info.version} | "
                f"tools={len(tools.tools)} | {sample_tool} -> {preview.replace(chr(10), ' ')}"
            )


async def main() -> None:
    cfg = json.loads((ROOT / ".mcp.json").read_text(encoding="utf-8"))["mcpServers"]
    await test_server("bricklink-studio", cfg["bricklink-studio"], "search_parts", {"query": "Tile 1 x 8", "limit": 3})
    await test_server("bricklink-studio", cfg["bricklink-studio"], "get_part_info", {"part": "3001"})
    await test_server("brickcad", cfg["brickcad"], "part_info", {"part": "3001"})


if __name__ == "__main__":
    asyncio.run(main())
