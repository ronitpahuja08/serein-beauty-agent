import sys
from pathlib import Path
from streamlit.testing.v1 import AppTest
p=Path(__file__).resolve().parents[1]/'app.py';sys.path.insert(0,str(p.parent))
a=AppTest.from_file(str(p),default_timeout=60).run();next(x for x in a.radio if x.label=='Explore').set_value('Ingredient check').run();assert not a.exception
btn=next(x for x in a.button if x.label=='Analyse label');assert btn.disabled, 'analysis must wait for confirmation'
a.text_area[0].set_value('Ingredients: Aqua, Glycerin, Salicylic Acid, Parfum, Zyloquinol Extract');a.checkbox[0].check().run()
next(x for x in a.button if x.label=='Analyse label').click().run();assert not a.exception
md=' '.join(str(x.value) for x in a.markdown);warn=' '.join(x.value for x in a.warning)
assert '5 ingredients read' in md, md[:400]; assert 'Zyloquinol' in warn and 'no information' in warn, warn
print('PASS label analysis UI')
