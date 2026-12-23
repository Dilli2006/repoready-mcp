# GitHub Submission Checker with MCP

This local Model Context Protocol (MCP) server checks a student project before submission. It reports missing deliverables, broken README links and potentially sensitive filenames without uploading the project.

A common example is a screenshot that displays on your laptop but never reaches GitHub. The checker reads the **Git index** (the snapshot prepared for the next commit). It can spot the missing screenshot even if the file exists in your working folder.

[Implementation plan](Plan.md) · [MCP fundamentals and research](docs/MCP.md) · [Client screenshots](#client-evidence)

## Quick start

Use Git, Python 3.12 and [uv](https://docs.astral.sh/uv/getting-started/installation/). Clone the project and run the commands below. The sync command installs the official Python MCP SDK, Pydantic and the Markdown parser alongside pytest and Ruff. The lockfile pins the tested versions.

```sh
git clone https://github.com/Dilli2006/mcp-submission-checker.git
cd mcp-submission-checker
uv sync --locked
uv run python src/client.py --list
uv run python src/client.py
uv run pytest -q
```

The first client command lists the two tools. The second runs both checks. On a clean checkout, both results should show `"passed": true`.

## Check another project

The client launches and stops the server. You do not need to start a second terminal, configure tokens or sign in to GitHub. The default file list is for this MCP assignment. Replace `../my-project` with the root of a trusted local Git repository and list its required files.

```sh
uv run python src/client.py --repo "../my-project" --require README.md golden.json report.md
uv run python src/client.py --repo "../my-project" --require README.md --skip-images
```

Exit code **0** means the requested checks passed. **1** means the checker found something to review. **2** signals a tool error such as invalid input or a missing staged README. Fix any issues, stage the corrected files with Git, and rerun the command. An unstaged change will not affect the result.

## Architecture

```mermaid
flowchart LR
  U[Student] --> C
  subgraph H[Host application in client.py]
    C[Python SDK ClientSession]
  end
  C <-->|JSON-RPC over stdio| S[FastMCP server in server.py]
  S --> F[check_submission]
  S --> L[check_readme_links]
  F --> G[Git index]
  L --> G
  L --> R[Staged README blob]
```

The host selects one repository. The client negotiates the protocol, discovers the schemas through `tools/list` and invokes each tool with `tools/call`. The server uses Git to read staged paths. Only the root README content is requested. No tool stages files, changes commits or pushes code.

To connect another MCP host, select stdio, use the absolute path to the environment’s Python executable and pass the absolute path to `src/server.py`, followed by `--repo` and the absolute path to a trusted repository. Run `uv run python -c "import sys; print(sys.executable)"` to find the interpreter.

## Tool reference

| Tool | Input | Result |
|---|---|---|
| `check_submission` | `required` is a list of 1–40 relative filenames with exact case and forward slashes. | Returns `passed`, the regular file count, missing paths and risky filenames. |
| `check_readme_links` | `include_images` is a Boolean that defaults to true. | Returns `passed`, the number of relative references checked and unique broken targets. |

Example arguments for a report submission and a links-only check

```json
{"required":["README.md","report.md"]}
```

```json
{"include_images":false}
```

## Client evidence

These screenshots show output from the Python SDK client, rendered in a browser for readability. The demonstration used a temporary Git repository. The file named `sample.env` was empty.

### Discovery

![SDK handshake and both tools](docs/evidence/discovery.png)

### Before staging the report and screenshot

The report and screenshot were missing from the index. The checker also flagged the empty configuration file.

![Both MCP tools identify problems](docs/evidence/before.png)

### After correcting the index

The demo removed the empty configuration file from the index and staged the report and screenshot. The same two checks then passed.

![Both checks pass after staging](docs/evidence/after.png)

[View the run with image checks disabled](docs/evidence/links-only.png)

## Scope and troubleshooting

> [!IMPORTANT]
> The checker reviews filenames only for privacy risks. It cannot detect credentials pasted inside source files or committed in earlier versions.

- If Git reports dubious ownership, use a fresh checkout you own. This occurred on a project created by a different Windows account. The checker respects Git's ownership checks.
- The filename check flags common names including `.env`, private keys and credential files. It skips example environment templates and does not scan history or file contents for credentials.
- The Markdown check covers root README relative links and images, including URL-encoded paths. It skips external URLs, standalone anchors, root-relative URLs and raw HTML. It excludes symlinks and submodules. A README above 512 KB or an unresolved merge conflict produces a tool error.
- Early Windows integration tests stalled when Git inherited the server’s input stream. Git subprocesses now use a separate null input and the SDK client has a request timeout.
- The first tool return annotation produced text without the structured result expected by the client. Both tools now explicitly request structured output with string-keyed dictionaries. The integration test checks the actual SDK response.

## Project files

| Location | Responsibility |
|---|---|
| [src/checks.py](src/checks.py) | Read Git metadata, validate paths and parse Markdown. |
| [src/server.py](src/server.py) | Define MCP inputs, descriptions and handlers. |
| [src/client.py](src/client.py) | Launch the server, discover capabilities and run checks. |
| [tests/test_checker.py](tests/test_checker.py) | Exercise temporary repositories and real MCP calls. |

## Implementation note

Codex assisted with implementation, testing and documentation. The included examples use local Git fixtures and the official Python SDK.
