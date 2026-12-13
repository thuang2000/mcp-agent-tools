import json
from types import SimpleNamespace
import pytest
from src.client.mcp_client import discover_tools, to_openai_tools
from src.client.agent_loop import run_agent

@pytest.mark.asyncio
async def test_dynamic_tool_discovery():
    names={tool.name for tool in await discover_tools()}
    assert names=={'query_database','get_current_weather','calculate_expression'}
    specs=to_openai_tools(await discover_tools())
    assert all(spec['function']['parameters']['type']=='object' for spec in specs)

class FakeLLM:
    def __init__(self):
        self.n=0
        self.chat=SimpleNamespace(completions=SimpleNamespace(create=self.create))
    async def create(self,**kwargs):
        self.n+=1
        if self.n==1:
            calls=[SimpleNamespace(id='call1',function=SimpleNamespace(name='query_database',arguments=json.dumps({'sql_query':'SELECT order_value FROM orders WHERE order_id = 4492'})))]
        elif self.n==2:
            assert any(m.get('role')=='tool' and m.get('tool_call_id')=='call1' for m in kwargs['messages'])
            calls=[SimpleNamespace(id='call2',function=SimpleNamespace(name='calculate_expression',arguments=json.dumps({'expression':'2400 * 0.035'})))]
        else:
            assert any(m.get('role')=='tool' and m.get('tool_call_id')=='call2' for m in kwargs['messages'])
            return SimpleNamespace(choices=[SimpleNamespace(message=SimpleNamespace(content='Insurance costs $84.',tool_calls=None))])
        return SimpleNamespace(choices=[SimpleNamespace(message=SimpleNamespace(content=None,tool_calls=calls))])

@pytest.mark.asyncio
async def test_chained_agent_loop():
    client=FakeLLM()
    result=await run_agent('Look up order value and calculate 3.5 percent insurance.',client=client,max_turns=3)
    assert result['answer']=='Insurance costs $84.'
    assert [t['tool'] for t in result['timeline']]==['query_database','calculate_expression']
    assert result['iterations']==3

@pytest.mark.asyncio
async def test_tool_loop_limit():
    class Loop(FakeLLM):
        async def create(self,**kwargs):
            return SimpleNamespace(choices=[SimpleNamespace(message=SimpleNamespace(content=None,tool_calls=[SimpleNamespace(id='cycle',function=SimpleNamespace(name='calculate_expression',arguments='{"expression":"1 + 1"}'))]))])
    result=await run_agent('Calculate endlessly',client=Loop(),max_turns=2)
    assert result['iterations']==2 and 'Maximum' in result['answer']
