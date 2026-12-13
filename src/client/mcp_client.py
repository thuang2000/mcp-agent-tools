"""MCP host adapter using stdio and dynamic tool discovery."""
import sys
from contextlib import asynccontextmanager
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


def to_openai_tools(discovered):
    return [{'type':'function','function':{'name':tool.name,'description':tool.description or '',
            'parameters':tool.inputSchema}} for tool in discovered]


@asynccontextmanager
async def connect_mcp():
    params = StdioServerParameters(command=sys.executable, args=['-m','src.server.mcp_server'])
    async with stdio_client(params) as (read,write):
        async with ClientSession(read,write) as session:
            await session.initialize()
            yield session


async def discover_tools():
    async with connect_mcp() as session:
        return (await session.list_tools()).tools
