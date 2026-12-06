"""Export the application's current schema without connecting to a database."""
import json
from pathlib import Path
import sys

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root))
from backend.main import app

if __name__ == '__main__':
    schema = app.openapi()
    (root / 'docs/openapi.json').write_text(json.dumps(schema, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(sum(method in ('get','post','patch','put','delete') for item in schema['paths'].values() for method in item), 'documented operations')
