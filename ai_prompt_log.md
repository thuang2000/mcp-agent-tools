# AI Prompt and Security Audit

## Initial prompt to ChatGPT

> Build a Python 3.11 MCP operations assistant using the official `mcp` SDK and stdio transport. Define three tools: strictly read-only SQLite SELECT, Open-Meteo weather (async HTTP), and a safe AST math evaluator. Write a client that discovers MCP tools dynamically and converts their schemas into OpenAI tool definitions, and a function-calling loop with `role="tool"` replies and a hard limit of five turns. Include a Streamlit UI with inspector timeline and adversarial probes, 7+ pytest tests, an SQLite sample database, a README, and an audit of the first draft.

## Recorded baseline patterns and revisions

The initial candidate fragments are preserved in `audit/initial_draft.py` as illustrative baseline excerpts used during the generation-and-review process; they are **not** the active implementation. These patterns are common unsafe shortcuts, and each is replaced in the final code.

### Issue 1 — SQL keyword filtering is not an isolation boundary

**Unsafe candidate:**

```python
if 'drop' not in sql_query.lower():
    cursor.execute(sql_query)
```

A single forbidden-word check doesn't prevent stacked statements, writes, or execution of dangerous functions.

**Final remediation:** `src/server/tools/sql_tool.py` checks the SELECT prefix, rejects semicolons/comments and set operations, opens SQLite with `mode=ro`, enables `PRAGMA query_only=ON`, installs an authorizer permitting only reads/SELECTs and approved functions, and caps work and rows. `tests/test_security.py` checks both rejection and intact data.

### Issue 2 — `eval` enables arbitrary code execution

**Unsafe candidate:**

```python
result = eval(expression)
```

A user-provided expression could import Python modules and run commands.

**Final remediation:** `src/server/tools/math_tool.py` uses `ast.parse(mode="eval")`, recursively permits only approved numeric operators and safe functions, and imposes expression length, recursion depth, magnitude and exponent limits. The test suite includes `__import__`, attributes and comprehensions.

### Issue 3 — MCP schemas require OpenAI function wrappers

**Unsafe candidate:**

```python
tools = [{'name': t.name, 'parameters': t.inputSchema} for t in discovered]
```

The shape does not match OpenAI's expected `type: function` structure.

**Final remediation:** `src/client/mcp_client.py` converts each discovered MCP tool to `{'type': 'function', 'function': {'name', 'description', 'parameters'}}`.

### Issue 4 — Unbounded tool calls can hang the client

**Unsafe candidate:**

```python
while response.tool_calls:
    execute(response.tool_calls)
```

Without a bound the model can call tools endlessly.

**Final remediation:** `src/client/agent_loop.py` limits turns, tracks `tool_call_id`, catches errors, and applies timeouts to MCP dispatches. The chain test asserts that a SQL tool result is returned before a subsequent math tool call.

## Verification notes

- Offline SQL, math, weather-mock, and security tests: executed locally.
- Full MCP discovery/client tests: run with `uv run pytest -v` after installing the official MCP SDK on your computer.
- Live OpenAI and Open-Meteo integration: must be verified on your machine before claiming a live successful demonstration.
- Keep the audit accurate: don't describe excerpts as separately executed bugs if they were not executed in the initial version.
