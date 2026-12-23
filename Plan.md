# Assignment 3 plan · GitHub submission checker

**Problem.** A student sees a working README locally, but the mentor receives a repository with missing screenshots, incorrect filename case or accidentally tracked configuration. Check the Git index before committing.

| Phase | Method | Acceptance check |
|---|---|---|
| Research | Compare the MCP Git reference server and the GitHub MCP server with local Git checks. | Explain what can be checked before a push. |
| Setup | Use Python 3.12, the official MCP SDK and a locked environment. | Run from a fresh checkout with Git and uv. |
| Implement | Separate Git inspection from the two FastMCP tools. | Check required files, relative links, images and sensitive filenames. |
| Integrate | Start the server as a subprocess through the Python MCP client. | Discover tools and run each with multiple inputs over stdio. |
| Verify | Test clean and incomplete repositories, unstaged edits and invalid inputs. | See a specific failure, stage a fix and repeat the same check. |
| Demonstrate | Capture client output and document the flow. | Explain the difference between a failed check and a failed tool call. |

**Scope.** The host selects one local repository at startup. No network, GitHub token, .env file, or model provider is required. Results cover the staged snapshot, not earlier commits or external websites.
