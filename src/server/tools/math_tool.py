"""A restricted expression evaluator. No eval/exec or attribute access."""
import ast
import json
import math
import operator

BINARY = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul,
          ast.Div: operator.truediv, ast.FloorDiv: operator.floordiv,
          ast.Mod: operator.mod, ast.Pow: operator.pow}
UNARY = {ast.UAdd: operator.pos, ast.USub: operator.neg}
FUNCTIONS = {'sqrt': math.sqrt, 'abs': abs, 'round': round, 'floor': math.floor, 'ceil': math.ceil}


def _evaluate(node, depth=0):
    if depth > 20:
        raise ValueError('Expression is too complex.')
    if isinstance(node, ast.Expression):
        return _evaluate(node.body, depth+1)
    if isinstance(node, ast.Constant) and type(node.value) in (int, float):
        result = node.value
    elif isinstance(node, ast.BinOp) and type(node.op) in BINARY:
        left = _evaluate(node.left, depth+1)
        right = _evaluate(node.right, depth+1)
        if isinstance(node.op, ast.Pow) and (abs(right) > 10 or abs(left) > 1e6):
            raise ValueError('Exponent too large.')
        result = BINARY[type(node.op)](left, right)
    elif isinstance(node, ast.UnaryOp) and type(node.op) in UNARY:
        result = UNARY[type(node.op)](_evaluate(node.operand, depth+1))
    elif isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id in FUNCTIONS and not node.keywords:
        args = [_evaluate(arg, depth+1) for arg in node.args]
        if len(args) > 2:
            raise ValueError('Too many function arguments.')
        result = FUNCTIONS[node.func.id](*args)
    else:
        raise ValueError('Unsupported or unsafe expression.')
    if type(result) not in (int, float) or not math.isfinite(float(result)) or abs(result) > 1e12:
        raise ValueError('Result is outside safe numeric limits.')
    return result


def calculate_expression(expression: str) -> str:
    """Calculate a bounded arithmetic expression using an allowlisted AST."""
    try:
        if not isinstance(expression, str) or len(expression) > 160:
            raise ValueError('Expression must be at most 160 characters.')
        return json.dumps({'expression': expression, 'result': _evaluate(ast.parse(expression, mode='eval'))})
    except (ValueError, SyntaxError, ZeroDivisionError, OverflowError, TypeError) as exc:
        return json.dumps({'error': 'Unsafe or invalid mathematical expression.'})
