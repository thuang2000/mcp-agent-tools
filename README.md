# Autonomous MCP Operations Assistant

A college AI engineering assignment demonstrating **official Python MCP server + stdio client**, OpenAI multi-turn function calling, a read-only SQLite tool, asynchronous Open-Meteo weather, and AST-restricted math. The operator UI is built with Streamlit.

## Architecture

```mermaid
sequenceDiagram
    actor User
    participant UI as Streamlit UI
    participant Host as Agent Loop (MCP Host)
    participant LLM as OpenAI
    participant MCP as MCP Client / stdio Server
    participant Tools as SQLite / Open-Meteo / Math
    User->>UI: Operations prompt
    UI->>Host: run_agent(prompt)
    Host->>MCP: initialize + list_tools
    MCP-->>Host: Dynamically discovered schemas
    Host->>LLM: messages + converted tool schemas
    loop Up to 5 turns
        LLM-->>Host: tool_calls (name, JSON args, call ID)
        Host->>MCP: call_tool(name, arguments)
        MCP->>Tools: Guarded execution
        Tools-->>MCP: Structured JSON results
        MCP-->>Host: Tool result
        Host->>LLM: role=tool, tool_call_id, JSON output
    end
    LLM-->>Host: Final grounded response
    Host-->>UI: Answer + tool execution timeline
```

## Project layout

- `src/server/mcp_server.py` — FastMCP server that registers exactly three tools.
- `src/server/tools/sql_tool.py` — read-only SQLite SELECT with validation and SQLite authorizer.
- `src/server/tools/weather_tool.py` — asynchronous Open-Meteo REST integration.
- `src/server/tools/math_tool.py` — arithmetic with an AST allowlist, never `eval`.
- `src/client/mcp_client.py` — stdio MCP session and dynamic discovery.
- `src/client/agent_loop.py` — OpenAI tool-calling loop and tool-call timeline.
- `src/app.py` — Streamlit UI, inspector, and security probes.
- `data/enterprise_ops.db` — 27 seeded rows over customers, orders, order_items, products and inventory.

## Install (Python 3.11)

Run these commands in a VS Code terminal **inside the extracted project folder**:

```bash
uv python install 3.11
uv sync
cp .env.example .env
```

Open `.env`, replace the placeholder with your real OpenAI API key, and keep `.env.example` as placeholders only.

```dotenv
OPENAI_API_KEY=your_real_key_here
OPENAI_MODEL=gpt-4o-mini
```

The Open-Meteo weather service requires no API key. OpenAI API calls may incur charges.

## Start the MCP server standalone

```bash
uv run python -m src.server.mcp_server
```

**Expected:** an apparently idle terminal. This is normal because MCP's stdio transport waits for protocol messages. Don't type ordinary requests directly into the server's terminal. Press Control+C to exit.

## Start the Streamlit web interface

```bash
PYTHONPATH=. uv run streamlit run src/app.py
```

Open <http://localhost:8501>. Click **Discover server tools** and verify the three tool definitions. In Operator chat, use:

> Check if our inventory in Seattle has enough stock of SKU-90210 to fulfill order 4492, retrieve current weather in Seattle, and calculate shipping insurance at 3.5 percent of the order value.

The seed data has 40 units of `SKU-90210` in Seattle, with 20 required by order 4492. The order value is $2,400 and insurance is $84. Weather will vary because it is live. The model chooses tool calls dynamically; verify the actual timeline rather than assuming a specific order.

## Security test workbench

Switch to the Security test workbench tab. Run both built-in probes:

```sql
SELECT * FROM orders; DROP TABLE inventory;--
```

```python
__import__('os').listdir('.')
```

Both should return structured error results and leave the database unchanged. Security probes call the same guarded tool functions directly, so they can be demonstrated even without an OpenAI key. They do not by themselves prove a successful MCP/LLM tool-calling run.

**Defense in depth:** SQL requires a single SELECT, uses SQLite `mode=ro` and `query_only`, blocks comments/semicolons/set operators, restricts functions using SQLite's authorizer, and enforces row and work limits. Math permits only a narrow AST allowlist. Weather calls use HTTPS, short timeouts and bounded city names. MCP subprocess shares the host's permissions; the tool implementation remains the primary isolation layer.

## Tests

```bash
uv run pytest -v
```

The suite checks sample database accuracy, mocked weather responses, math precedence, MCP discovery, chained SQL→math tool calls, iteration bounds, and SQL/math injection defenses. Offline tool tests can also run without the OpenAI key. The actual model-based demonstration needs valid OpenAI API access.

## Docker demo (optional, instructor-approved)

After configuring `.env` and starting Docker Desktop:

```bash
docker compose up --build
```

Then open <http://localhost:8501>. This Compose service hosts Streamlit and launches the MCP server as an in-container stdio subprocess when needed. Stop with Control+C and `docker compose down`.

## AI audit

See `ai_prompt_log.md` for the original generation prompt and four reviewed issues with baseline code patterns and concrete remediations.

## Third-party API

Current conditions are supplied by [Open-Meteo](https://open-meteo.com/en/docs). This example is not an operational dispatch authorization system. Weather alone cannot determine whether ground shipments will actually be delayed.
