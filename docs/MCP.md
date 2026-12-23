# What happens when a student checks a repository?

## The problem

A checklist tells someone to include a report. Git tells them what they staged. The student still has to compare those lists and inspect the links in the staged README. This project combines those decisions into two tools that a compatible client can discover.

The [reference Git server](https://github.com/modelcontextprotocol/servers/blob/main/src/git/README.md) provides general Git operations such as status and diffs. The [GitHub MCP server](https://github.com/github/github-mcp-server) works with hosted repositories, issues and pull requests. This project focuses on a narrower moment, just before a student commits local work. It can run offline.

## MCP in plain language

The Model Context Protocol defines how an application discovers and uses capabilities provided by another program. Here the application can ask what checks exist, see their input schemas and run them through a common interface. An AI host could select these tools in response to a question like “Can I submit this project?” The included host chooses them deterministically, so a demonstration needs no LLM or API key.

- **Host.** The application decides which repository to check and shows the result. Here it is the command-line application in `src/client.py`.
- **Client.** A Python SDK `ClientSession` inside the host exchanges protocol messages with one server.
- **Server.** The FastMCP process registers the checks and delegates Git inspection to `src/checks.py`.
- **Tools.** Named operations with described inputs. Both project checks are tools.
- **Resources.** Content that a client can read by URI, such as a published rubric.
- **Prompts.** Reusable message templates a user can select, such as a guided submission review. This implementation only exposes tools. The rubric and prompt are examples of possible extensions.

## Request and response

1. The host starts the server as a local subprocess. The SDK uses standard input and standard output for JSON-RPC. Diagnostics belong on standard error.
2. In this SDK session, `initialize` negotiates the protocol version and capabilities. The client sends the initialized notification.
3. The client calls `tools/list`. It receives tool names, descriptions and JSON input schemas. Discovery does not run any check.
4. The host selects a name. The client sends `tools/call` with arguments. FastMCP validates types. The checker rejects invalid relative paths and reads the staging area through Git.
5. The server returns a result associated with the request ID. The client reads structured content and prints it. A successful call that finds a missing file has `passed: false`. Invalid input produces a tool error instead. The context managers close the session and server.

For example, this request asks whether a report is staged.

```json
{"jsonrpc":"2.0","id":7,"method":"tools/call","params":{"name":"check_submission","arguments":{"required":["report.md"]}}}
```

## Direct API integration versus MCP

A direct integration can call a library or a specific HTTP endpoint using its documented contract. The application typically knows each operation in advance. MCP standardizes discovery, tool invocation and response handling across servers. The underlying implementation still needs Git-specific logic. For a single script, calling the checker functions directly is simpler. MCP is useful here because another host can reuse those checks without rewriting Git inspection.

## References

- [Official architecture and primitives](https://modelcontextprotocol.io/docs/learn/architecture)
- [Session lifecycle for the 2025-11-25 protocol](https://modelcontextprotocol.io/specification/2025-11-25/basic/lifecycle)
- [Tool discovery and invocation](https://modelcontextprotocol.io/specification/2025-11-25/server/tools)
- [Official Python SDK, v1](https://github.com/modelcontextprotocol/python-sdk/tree/v1.x)

## Walkthrough

Open the client and find `session.list_tools()`. Then follow `session.call_tool()` to the matching decorator in `src/server.py`. Show how `snapshot()` collects paths and blob IDs. Explain why a screenshot on disk can still be missing from the next commit. End by correcting the staged files and running the same checks again.
