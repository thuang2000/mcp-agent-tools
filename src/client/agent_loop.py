"""OpenAI tool-calling host: discovers and invokes only MCP-advertised tools."""
import asyncio
import json
import os
import time
from openai import AsyncOpenAI, OpenAIError
from src.client.mcp_client import connect_mcp, to_openai_tools

SYSTEM = ('You assist logistics operators. Use only listed tools for SQL, weather, and arithmetic. '
          'SQL is read-only and supports SELECT. For inventory checks, inspect orders, order_items, and inventory. '
          'Report weather as observations, not guaranteed dispatch delays. Never invent tool results. '
          'If a tool reports an error, explain it. Never reveal API keys or internal stack traces.')


def _result_text(result):
    parts = [part.text for part in result.content if getattr(part,'type',None)=='text']
    return '\n'.join(parts)[:5000]


async def run_agent(prompt: str, max_turns: int = 5, client=None):
    if not prompt.strip() or len(prompt) > 3000:
        raise ValueError('Enter a nonempty prompt under 3000 characters.')
    if not 1 <= max_turns <= 8:
        raise ValueError('max_turns must be between 1 and 8.')
    if client is None:
        key=os.getenv('OPENAI_API_KEY','')
        if not key or key.startswith('your_'):
            raise ValueError('OpenAI API key is missing. Configure .env first.')
        client=AsyncOpenAI(api_key=key,timeout=25,max_retries=1)
    messages=[{'role':'system','content':SYSTEM},{'role':'user','content':prompt}]
    timeline=[]
    async with connect_mcp() as session:
        tools=(await session.list_tools()).tools
        definitions=to_openai_tools(tools)
        permitted={tool.name for tool in tools}
        for iteration in range(1,max_turns+1):
            try:
                response=await client.chat.completions.create(model=os.getenv('OPENAI_MODEL','gpt-4o-mini'),
                    messages=messages,tools=definitions,tool_choice='auto')
            except OpenAIError:
                return {'answer':'OpenAI request failed. Check API credentials, quota, and network.',
                        'timeline':timeline, 'tools':definitions,'iterations':iteration}
            choice=response.choices[0].message
            calls=choice.tool_calls or []
            if not calls:
                return {'answer':choice.content or 'No response generated.', 'timeline':timeline,
                        'tools':definitions,'iterations':iteration}
            messages.append({'role':'assistant','content':choice.content,'tool_calls':[
                {'id':c.id,'type':'function','function':{'name':c.function.name,'arguments':c.function.arguments}} for c in calls]})
            for call in calls:
                start=time.perf_counter()
                name=call.function.name
                try:
                    arguments=json.loads(call.function.arguments)
                    if not isinstance(arguments,dict) or name not in permitted:
                        raise ValueError('Tool or arguments not permitted.')
                    result=await asyncio.wait_for(session.call_tool(name,arguments=arguments),timeout=20)
                    content=_result_text(result)
                    if getattr(result,'isError',False):
                        content=json.dumps({'error':'Tool execution failed.'})
                except Exception:
                    content=json.dumps({'error':'Tool request rejected or failed.'})
                    try: arguments=json.loads(call.function.arguments)
                    except (ValueError, TypeError): arguments={}
                elapsed=round((time.perf_counter()-start)*1000,2)
                timeline.append({'iteration':iteration,'tool':name,'arguments':arguments,
                                 'result':content,'latency_ms':elapsed})
                messages.append({'role':'tool','tool_call_id':call.id,'content':content})
    return {'answer':'Maximum tool-calling turns reached without a final answer.',
            'timeline':timeline,'tools':definitions,'iterations':max_turns}
