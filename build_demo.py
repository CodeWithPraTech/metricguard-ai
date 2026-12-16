"""Bundle the demo as a portable, network-independent HTML page."""
import json
from pathlib import Path
from audit import FIELDS, FORMULAS

root=Path(__file__).resolve().parent
page=(root/'index.html').read_text(encoding='utf-8')
engine=(root/'browser.js').read_text(encoding='utf-8')
weights=(root/'weights.json').read_text(encoding='utf-8')
prefix=page[:page.index('async function query(')]
suffix=page[page.index('function reset()'):]
bundle=prefix+'const model='+weights+';\nconst fieldsByLabel='+json.dumps(FIELDS)+';\nconst formulas='+json.dumps(FORMULAS)+';\n'+engine+'\n'+suffix
(root/'docs').mkdir(exist_ok=True)
(root/'docs'/'index.html').write_text(bundle,encoding='utf-8',newline='\n')
