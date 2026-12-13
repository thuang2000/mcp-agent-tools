"""Non-executable excerpts preserved for audit comparison only.

Original unsafe patterns:

1. SQL:
    if 'drop' not in sql_query.lower():
        cursor.execute(sql_query)

2. Math:
    result = eval(expression)

3. Tool schemas:
    tools = [{'name': t.name, 'parameters': t.inputSchema} for t in discovered]

4. Agent:
    while response.tool_calls:
        execute(response.tool_calls)
"""
