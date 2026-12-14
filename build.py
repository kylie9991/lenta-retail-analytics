"""Rebuild the dashboard from the published quarterly snapshot."""
from pathlib import Path
import csv, json, sqlite3
root = Path(__file__).resolve().parent
db = sqlite3.connect(':memory:')
db.row_factory = sqlite3.Row
db.execute("""CREATE TABLE source(period INT,segment TEXT,retail_bn REAL CHECK(retail_bn>0),
stores INT CHECK(stores>0),lfl REAL,traffic REAL,ticket REAL,PRIMARY KEY(period,segment))""")
with (root/'source.csv').open(encoding='utf-8-sig') as file:
    rows = csv.reader(file)
    assert next(rows)==[r[1] for r in db.execute('pragma table_info(source)')]
    db.executemany('INSERT INTO source VALUES (?,?,?,?,?,?,?)',rows)
db.executescript((root/'analysis.sql').read_text(encoding='utf-8-sig'))
metrics, parts = [[dict(r) for r in db.execute('SELECT * FROM '+v+' ORDER BY period,segment')]
                  for v in ['metrics','contribution']]
assert len(metrics)==35 and len(parts)==15
assert max(abs(r['rounding_pp']) for r in metrics)<0.2
for t in range(20261,20264):
    group = next(r for r in metrics if r['period']==t and r['segment']=='Группа')
    subset = [p for p in parts if p['period']==t]
    assert len(subset)==5 and abs(sum(p['change_bn'] for p in subset)-group['delta'])<1e-6
    assert abs(sum(p['share_pct'] for p in subset)-100)<0.04
assert round(group['growth'],1)==34.5 and group['lfl']==8.1
payload = json.dumps([metrics,parts],ensure_ascii=False,separators=(',',':'))
page = (root/'dashboard.html').read_text(encoding='utf-8-sig')
assert page.count('__DATA__')==1
(root/'index.html').write_text(page.replace('__DATA__',payload),encoding='utf-8')
print('OK',subset)
