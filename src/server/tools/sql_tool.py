"""Read-only SQLite access with SQL validation and SQLite's own authorizer."""
import json
import re
import sqlite3
from pathlib import Path
from urllib.parse import quote

DATABASE = Path(__file__).resolve().parents[3] / 'data' / 'enterprise_ops.db'
ALLOWED_FUNCTIONS = {'count', 'sum', 'avg', 'min', 'max', 'round', 'abs', 'coalesce', 'lower', 'upper', 'length'}


def validate_query(sql_query: str) -> None:
    if not isinstance(sql_query, str) or len(sql_query) > 1500:
        raise ValueError('SQL must be a short SELECT query.')
    statement = sql_query.strip()
    if not re.match(r'^SELECT\s', statement, re.IGNORECASE):
        raise ValueError('Only SELECT statements are permitted.')
    if (';' in statement or '--' in statement or '/*' in statement or '*/' in statement
        or re.search(r'\b(UNION|INTERSECT|EXCEPT|WITH|PRAGMA|ATTACH)\b', statement, re.I)):
        raise ValueError('Multiple statements and SQL comments are prohibited.')


def _authorizer(action, arg1, arg2, dbname, source):
    if action in (sqlite3.SQLITE_SELECT, sqlite3.SQLITE_READ):
        return sqlite3.SQLITE_OK
    if action == sqlite3.SQLITE_FUNCTION and (arg2 or '').lower() in ALLOWED_FUNCTIONS:
        return sqlite3.SQLITE_OK
    return sqlite3.SQLITE_DENY


def query_database(sql_query: str, database: Path = DATABASE) -> str:
    """Return JSON rows for a single bounded SELECT statement against the sample SQLite DB."""
    try:
        validate_query(sql_query)
        uri = f'file:{quote(str(Path(database).resolve()), safe="/")}?mode=ro'
        con = sqlite3.connect(uri, uri=True, timeout=2)
        try:
            con.execute('PRAGMA query_only = ON')
            con.set_authorizer(_authorizer)
            steps = 0
            def progress():
                nonlocal steps
                steps += 1
                return 1 if steps > 100 else 0
            con.set_progress_handler(progress, 1000)
            cursor = con.execute(sql_query)
            columns = [column[0] for column in cursor.description]
            rows = [dict(zip(columns, row)) for row in cursor.fetchmany(51)]
            if len(rows) > 50:
                return json.dumps({'error': 'Query returned more than 50 rows. Add a filter or LIMIT.'})
            return json.dumps({'columns': columns, 'rows': rows, 'row_count': len(rows)})
        finally:
            con.close()
    except (ValueError, sqlite3.Error, OSError) as exc:
        return json.dumps({'error': 'SQL query rejected or could not be executed safely.'})
