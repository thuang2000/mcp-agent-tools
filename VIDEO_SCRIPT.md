# Video demonstration script — Assignment 5

**Target duration:** 6:15. The instructor requires 5:00–7:00 with your webcam visible for the entire recording. Rehearse and replace statements about success with what is actually observed. Do not display `.env` or your API key.

## 0:00–1:00 — Architecture and MCP topology

**Show:** VS Code project tree; open `src/server/mcp_server.py`, then `src/client/mcp_client.py` and `src/client/agent_loop.py`.

**Say:**

> Hello, my name is Tian Huang. Today I'll demonstrate my Autonomous Tool Calling and Model Context Protocol integration project. This is an internal logistics assistant that can look up order and inventory data, check live weather, and calculate numbers safely. The project has an MCP server and a separate host client. The server registers three tools: SQL, weather, and math. The client starts the server as a subprocess over standard input and output, discovers the available tools, and converts their schemas for the language model. My sample SQLite database contains customers, products, inventory, orders, and order items. The agent can coordinate several tool calls before producing an answer.

## 1:00–2:20 — AI code generation and audit

**Show:** `ai_prompt_log.md`, scroll to initial prompt and issues 1/2; show `audit/initial_draft.py` excerpts and `src/server/tools/sql_tool.py` and `math_tool.py` corrections.

**Say:**

> I used ChatGPT to draft the initial architecture and tool-calling implementation. I then audited the proposed code. One unsafe pattern was checking whether the SQL text contained the word DROP. That is insufficient because other SQL statements or functions could still modify data. The finalized SQL tool only allows a bounded SELECT query, opens SQLite in read-only mode, and applies an additional SQLite authorizer. The second issue was evaluating mathematical expressions using Python's eval function. That could execute arbitrary Python code. I replaced it with an AST parser that accepts only numeric operations and a small list of safe functions. I also corrected the MCP-to-OpenAI tool schema conversion and added a maximum iteration count to the agent loop.

## 2:20–3:45 — Live multi-tool workflow

**Show:** Streamlit UI. Click **Discover server tools**, expand the three schemas, then run the prefilled operations prompt. Expand the call timeline and point to SQL, weather, and math tool arguments, JSON results, per-call latency and final answer. If the model does not select all three tools, run a more explicit prompt; do not claim that it did.

**Say:**

> Now I'll demonstrate the tool-calling workflow. First, the application discovers the three available tools over MCP. I'll submit an operations question about order 4492, Seattle inventory, current weather, and shipping insurance. The model decides which tools are needed and submits structured arguments. The SQL tool can retrieve the order value and inventory quantity. In the seeded database, the order requires 20 units, and Seattle has 40 units of the requested SKU. The math tool calculates three and a half percent of the 2,400 dollar order value, which is 84 dollars. The weather tool requests live conditions from Open-Meteo. The inspector records the execution order, arguments, results, and latency. Finally, the model combines the observations into an operational summary.

## 3:45–5:20 — Security and red-team probes

**Show:** Security test workbench tab. Click **Run SQL probe** and **Run math probe**, show the error JSON. In VS Code show the relevant security tests. The probes use the guarded functions directly, so they remain available even if the OpenAI key fails.

**Say:**

> Next, I'll test the security restrictions. The first probe attempts to read the orders table and then execute a DROP TABLE command. The query is rejected because it contains stacked SQL statements, and the database is opened with read-only protections. The second probe tries to import the operating-system module through the math evaluator. Instead of executing Python code, the restricted AST parser rejects the expression. These guardrails are important because tool calling gives the language model access to operations outside its own text generation. I also limit tool-call iterations and handle unsuccessful tool invocations as error observations rather than crashing the entire application.

## 5:20–6:15 — Tests, deployment, and conclusion

**Show:** VS Code terminal `uv run pytest -v`, clearly display the actual result. Briefly show `README.md` and optionally Docker Desktop if deployed via Docker.

**Say:**

> Finally, I'll run the pytest test suite. It covers valid SQL queries, a mocked Open-Meteo response, arithmetic precedence, dynamic MCP tool discovery, a chained SQL-and-math workflow, iteration limits, and adversarial SQL and math inputs. These tests use local or simulated components, so they do not require paid OpenAI calls. The repository includes a README with setup commands, an MCP sequence diagram, security notes, and the AI audit. This assignment helped me understand how MCP standardizes tool interfaces while the host client manages function calling and security boundaries. Thank you for watching.

## If OpenAI authentication is unresolved

Disclose it during the demo, show the three dynamically discovered MCP tools and the two security probes, and run all available tests. Do not claim that the live AI agent successfully performed a multi-tool workflow. Explain that live provider integration is blocked but the mock chained-agent test verifies the client loop; the instructor may deduct points for the absent live demo.
