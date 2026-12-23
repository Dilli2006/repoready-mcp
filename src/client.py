"""A small MCP host. The SDK handles JSON-RPC and subprocess cleanup."""

import argparse
import asyncio
import json
import sys
from contextlib import asynccontextmanager
from datetime import timedelta
from pathlib import Path

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


@asynccontextmanager
async def connect(repo: Path):
    params = StdioServerParameters(
        command=sys.executable,
        args=[str(Path(__file__).with_name("server.py")), "--repo", str(repo.resolve())],
    )
    async with (
        stdio_client(params) as streams,
        ClientSession(*streams, read_timeout_seconds=timedelta(seconds=20)) as session,
    ):
        info = await session.initialize()
        yield session, info


def show(label: str, value: dict):
    print(f"\n{label}")
    print(json.dumps(value, indent=2, ensure_ascii=True))


async def run(args):
    async with connect(args.repo) as (session, info):
        tools = (await session.list_tools()).tools
        if args.list:
            show(
                "initialize", {"server": info.serverInfo.name, "protocol": info.protocolVersion}
            )
            for tool in tools:
                show(
                    "tools/list",
                    {
                        "name": tool.name,
                        "description": tool.description,
                        "parameters": list(tool.inputSchema["properties"]),
                    },
                )
            return 0
        available = {tool.name for tool in tools}
        calls = [
            ("check_submission", {"required": args.require}),
            ("check_readme_links", {"include_images": not args.skip_images}),
        ]
        status = 0
        for name, inputs in calls:
            if name not in available:
                print(f"Tool unavailable: {name}")
                return 2
            show("tools/call", {"name": name, "arguments": inputs})
            result = await session.call_tool(name, inputs)
            if result.isError:
                show("Tool error", {"message": result.content[0].text})
                status = 2
            else:
                output = result.structuredContent
                show("Result", output)
                if not output["passed"]:
                    status = max(status, 1)
        return status


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Check a trusted local Git repository before sharing."
    )
    parser.add_argument("--repo", type=Path, default=Path.cwd())
    parser.add_argument("--list", action="store_true", help="Show discovery only.")
    parser.add_argument(
        "--require", nargs="+", default=["README.md", "src/server.py", "src/client.py"]
    )
    parser.add_argument("--skip-images", action="store_true")
    sys.exit(asyncio.run(run(parser.parse_args())))
