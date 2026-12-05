import sys
from pathlib import Path
from streamlit.testing.v1 import AppTest
app=Path('outputs/beauty-agent/app.py').resolve();sys.path.insert(0,str(app.parent))
a=AppTest.from_file(str(app),default_timeout=90).run();print('initial exceptions',len(a.exception)); assert not a.exception
assert len(a.button)>=3
print('initial buttons',[x.label for x in a.button])
a.radio[0].set_value('Ingredient check').run();print('ingredient exceptions',len(a.exception));assert not a.exception
assert len(a.text_area)==1 and len(a.text_input)==1
a.text_area[0].set_value('Aqua, glycerin');a.text_input[0].set_value('glycerin');a.button[0].click().run();print('ingredient result',[x.value for x in a.info]);assert any('appears' in x.value for x in a.info)
a.radio[0].set_value('Compare offers').run();print('compare exceptions',len(a.exception));assert not a.exception;assert any('DEMO ONLY' in x.value for x in a.warning)
next(x for x in a.radio if x.label=='Explore').set_value('Product library').run();print('library exceptions',len(a.exception));assert not a.exception
print('PASS UI smoke test')

