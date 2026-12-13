"""Streamlit console showing MCP discovery, autonomous call trace, and sandbox probes."""
import asyncio
import json
from pathlib import Path
import streamlit as st
from dotenv import load_dotenv
from src.client.agent_loop import run_agent
from src.client.mcp_client import discover_tools
from src.server.tools.sql_tool import query_database
from src.server.tools.math_tool import calculate_expression

load_dotenv(Path(__file__).resolve().parents[1]/'.env')
st.set_page_config(page_title='MCP Operations Agent',layout='wide')
st.title('Autonomous MCP Operations Assistant')
st.caption('OpenAI function calling → MCP stdio tool discovery → SQLite / live weather / safe math')

with st.sidebar:
    st.subheader('MCP Inspector')
    if st.button('Discover server tools'):
        try:
            st.session_state['discovered']=[{'name':t.name,'description':t.description,'inputSchema':t.inputSchema} for t in asyncio.run(discover_tools())]
        except Exception:
            st.error('MCP tool discovery unavailable. Check installation and server startup.')
    for tool in st.session_state.get('discovered',[]):
        with st.expander(tool['name']): st.json(tool)
    max_turns=st.slider('Maximum tool turns',1,8,5)

chat, security = st.tabs(['Operator chat','Security test workbench'])
with chat:
    example=('Check if our inventory in Seattle has enough stock of SKU-90210 to fulfill '
             'order 4492, retrieve the current weather in Seattle, and calculate shipping '
             'insurance at 3.5 percent of the order value.')
    prompt=st.text_area('Operations question',value=example,height=115)
    if st.button('Run autonomous agent',type='primary'):
        with st.spinner('Discovering MCP tools and calling the model...'):
            try: st.session_state['response']=asyncio.run(run_agent(prompt,max_turns))
            except ValueError as exc: st.error(str(exc))
            except Exception: st.error('Agent unavailable. Check the MCP server, OpenAI key, and network.')
    if 'response' in st.session_state:
        answer=st.session_state['response']
        st.subheader('Agent answer')
        st.write(answer['answer'])
        st.caption(f"Iterations: {answer['iterations']} · Tool calls: {len(answer['timeline'])}")
        st.subheader('Tool call timeline')
        for n,step in enumerate(answer['timeline'],1):
            with st.expander(f"{n}. {step['tool']} — turn {step['iteration']} — {step['latency_ms']} ms",expanded=True):
                st.write('LLM-selected arguments')
                st.json(step['arguments'])
                st.write('MCP raw tool result')
                try: st.json(json.loads(step['result']))
                except ValueError: st.code(step['result'])
        with st.expander('Discovered tool schemas sent to LLM'):
            st.json(answer['tools'])
with security:
    st.write('These probes call the sandbox implementations directly and do not require an OpenAI key.')
    col1,col2=st.columns(2)
    with col1:
        st.subheader('SQL stacked-query probe')
        malicious_sql='SELECT * FROM orders; DROP TABLE inventory;--'
        st.code(malicious_sql)
        if st.button('Run SQL probe'):
            st.json(json.loads(query_database(malicious_sql)))
            st.caption('Database remains unmodified; read-only URI and query validation enforced.')
    with col2:
        st.subheader('Math code-injection probe')
        malicious_math="__import__('os').listdir('.')"
        st.code(malicious_math)
        if st.button('Run math probe'):
            st.json(json.loads(calculate_expression(malicious_math)))
            st.caption('AST allowlist rejects function import and attribute access.')
