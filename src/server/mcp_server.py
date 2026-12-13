"""MCP server exposed over standard input/output; stdout reserved for protocol messages."""
from mcp.server.fastmcp import FastMCP
from src.server.tools.sql_tool import query_database as run_sql
from src.server.tools.math_tool import calculate_expression as run_math
from src.server.tools.weather_tool import get_current_weather as run_weather

mcp = FastMCP('Enterprise Operations Tools')

@mcp.tool()
def query_database(sql_query: str) -> str:
    """Read-only SQL SELECT over customers, orders, order_items, products and inventory. Max 50 rows."""
    return run_sql(sql_query)

@mcp.tool()
async def get_current_weather(city: str) -> str:
    """Get live weather for a city: Celsius temperature, precipitation in mm, wind speed in km/h."""
    return await run_weather(city)

@mcp.tool()
def calculate_expression(expression: str) -> str:
    """Compute basic arithmetic including percentages, parentheses and safe math functions."""
    return run_math(expression)

if __name__ == '__main__':
    mcp.run(transport='stdio')
