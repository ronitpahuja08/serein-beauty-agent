"""Streamlit flow test for manual variant confirmation and ranking."""
import sys
from datetime import datetime, timezone
from decimal import Decimal
from pathlib import Path
from unittest.mock import patch
from streamlit.testing.v1 import AppTest

project = Path('outputs/beauty-agent').resolve()
sys.path.insert(0, str(project))
app = AppTest.from_file(str(project / 'app.py'), default_timeout=40).run()
next(x for x in app.radio if x.label == 'Explore').set_value('Compare offers').run()
next(x for x in app.radio if x.label == 'Offer source').set_value('Recent retailer search').run()
next(x for x in app.text_input if x.label == 'Search products and retailers').set_value('cleanser 125ml')
stamp = datetime.now(timezone.utc).isoformat()
items = [{'title':'Cleanser 125ml', 'store':name, 'price':Decimal(price), 'currency':'INR',
          'observed_at':stamp, 'age_hours':0, 'in_stock':True, 'url':None, 'source_url':None}
         for name,price in [('A','300'),('B','250')]]
with patch('current_prices.search_current_prices', return_value=items):
    next(x for x in app.button if x.label == 'Search recent prices').click().run()
assert not app.exception
assert len(app.dataframe) == 0
for box in [x for x in app.checkbox if x.label == 'Select this listing to compare']:
    box.check()
app.run()
assert len(app.dataframe) == 0
next(x for x in app.checkbox if x.label.startswith('I checked')).check().run()
assert not app.exception
assert len(app.dataframe) == 1
assert list(app.dataframe[0].value['Store']) == ['B','A']
print('PASS current-price comparison flow')
