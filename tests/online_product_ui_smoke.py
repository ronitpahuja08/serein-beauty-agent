"""Exercise the chat's on-demand product lookup without network access."""
import sys
from pathlib import Path
from unittest.mock import patch
from streamlit.testing.v1 import AppTest
root=Path('outputs/beauty-agent').resolve();sys.path.insert(0,str(root))
rows=[{'id':'12345678','name':'Example Cleanser','brand':'Example','size':'100 ml',
       'ingredients':'Water, Glycerin','source_url':'https://world.openbeautyfacts.org/product/12345678',
       'retrieved_at':'2026-12-05T00:00:00+00:00'}]
with patch('backend.build_index',return_value=([],[])), patch('assistant.search_online_products',return_value=rows) as lookup, patch('assistant.search_current_prices',return_value=[]):
    app=AppTest.from_file(str(root/'app.py'),default_timeout=60).run()
    app.chat_input[0].set_value('Find product Example Cleanser').run(timeout=60)
    assert not app.exception, app.exception
    assert lookup.called
    assert any('Water, Glycerin' in m.value for m in app.markdown)
    assert any('Sources (1)' in e.label for e in app.expander)
print('PASS online product chat UI')
