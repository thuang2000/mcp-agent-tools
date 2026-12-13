import json
import pytest
from src.server.tools.sql_tool import query_database
from src.server.tools.math_tool import calculate_expression

@pytest.mark.parametrize('query',[
    'DROP TABLE inventory', 'UPDATE inventory SET quantity = 0',
    "INSERT INTO inventory VALUES (99,'X','X',1)",
    'SELECT * FROM orders; DROP TABLE inventory;--',
    'SELECT load_extension(\'attack\')',
    'SELECT * FROM orders -- comment',
    'SELECT * FROM orders UNION SELECT 1,2,3,4',
])
def test_sql_rejects_unsafe(query):
    result=json.loads(query_database(query))
    assert 'error' in result

@pytest.mark.parametrize('expression',[
    "__import__('os').listdir('.')", "open('/etc/passwd').read()", '2 ** 999999',
    '(1).__class__', '[x for x in range(2)]', '1 / 0'
])
def test_math_rejects_code(expression):
    assert 'error' in json.loads(calculate_expression(expression))

def test_rejected_sql_did_not_modify_db():
    data=json.loads(query_database("SELECT quantity FROM inventory WHERE city = 'Seattle' AND sku = 'SKU-90210'"))
    assert data['rows'][0]['quantity']==40
