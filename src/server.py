"""Expose a host-selected repository to the official MCP SDK over stdio."""

import argparse
from pathlib import Path
from typing import Annotated, Any

from mcp.server.fastmcp import FastMCP
from pydantic import Field, StrictBool

from checks import inspect_files, inspect_links


def build_server(repo: Path) -> FastMCP:
    server = FastMCP("Submission Checker", log_level="WARNING")

    @server.tool(structured_output=True)
    def check_submission(
        required: Annotated[
            list[str],
            Field(description="1 to 40 required relative file paths, with exact case."),
        ],
    ) -> dict[str, Any]:
        """List missing deliverables and potentially sensitive tracked filenames."""
        return inspect_files(repo, required)

    @server.tool(structured_output=True)
    def check_readme_links(
        include_images: Annotated[
            StrictBool, Field(description="Also check Markdown image paths.")
        ] = True,
    ) -> dict[str, Any]:
        """Check relative Markdown links in the staged README against tracked files."""
        return inspect_links(repo, include_images)

    return server


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", type=Path, default=Path.cwd())
    build_server(parser.parse_args().repo.resolve()).run(transport="stdio")
