from pathlib import Path
from streamlit.testing.v1 import AppTest
at=AppTest.from_file(str(Path(__file__).resolve().parents[1]/'app.py'),default_timeout=60).run()
assert not at.exception,at.exception
print('Performance KPIs:',[(m.label,m.value) for m in at.metric])
at.multiselect[1].set_value(['Night']).run()
assert not at.exception and at.metric[0].value=='29,343'
assert at.metric[3].value=='−₹21.52'
for page in ['Unit economics','Experiment','Data quality & SQL','Forecast & day spillover','Ask the data']:
    at.radio[0].set_value(page).run(timeout=60)
    assert not at.exception,at.exception
    print('PASS:',page)
    if page=='Ask the data':
        at.button[0].click().run()
        assert not at.exception
print('PASS: all dashboard pages and filtered KPIs')
