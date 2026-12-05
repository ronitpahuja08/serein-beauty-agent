import sys
from pathlib import Path
from unittest.mock import patch
from streamlit.testing.v1 import AppTest
p=Path('outputs/beauty-agent/app.py').resolve();sys.path.insert(0,str(p.parent));a=AppTest.from_file(str(p),default_timeout=40).run();next(x for x in a.radio if x.label=='Explore').set_value('Compare offers').run();next(x for x in a.radio if x.label=='Offer source').set_value('Real dated observations').run();assert not a.exception
sample=[{'title':'Example cleanser 100 ml','retailer':'nykaa','price_minor':12300,'currency':'INR','in_stock':None,'pack':'100 ml','pincode':'national','observed_at':'2026-01-01T00:00:00Z','stale':True,'url':None}]
with patch('price_sources.sample_listings',return_value=sample):
 next(x for x in a.button if x.label=='Load free samples').click().run()
assert not a.exception;assert any('Example cleanser' in e.label for e in a.expander);print('PASS real-price sample interface')
