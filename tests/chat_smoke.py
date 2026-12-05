import sys
from pathlib import Path
from streamlit.testing.v1 import AppTest
p=Path('outputs/beauty-agent/app.py').resolve();sys.path.insert(0,str(p.parent));a=AppTest.from_file(str(p),default_timeout=60).run();a.button[0].click().run(timeout=60);print('errors',len(a.exception));assert not a.exception
texts=[x.value for x in a.markdown];print('chat messages',texts[-5:]); assert any('salicylic acid' in t.lower() and 'clogged' in t.lower() for t in texts)
a.chat_input[0].set_value('Who won the football world cup?').run(timeout=60);assert not a.exception;texts=[x.value for x in a.markdown];print('refusal',texts[-3:]);assert any('could not find enough' in t.lower() for t in texts)
print('PASS end-to-end chat')
