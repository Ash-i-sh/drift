"""Write app/prices.json, the price table that ships with Drift, from the public LiteLLM list.

    toolchain/py/python.exe build/prices.py             downloads the list
    toolchain/py/python.exe build/prices.py list.json   uses a copy already on disk"""
import sys,json,time
sys.path.insert(0,'app')
import prices,updates
from pathlib import Path
data=Path(sys.argv[1]).read_bytes() if sys.argv[1:] else updates.fetch(prices.SOURCE,prices.LIMIT)
models=prices.extract(json.loads(data))
assert len(models)>=20 and 'claude-opus-5-5' in models,'The list looks wrong'
prices.SHIPPED.write_text(json.dumps({'source':prices.SOURCE,'fetched':time.strftime('%Y-%m-%d'),'models':dict(sorted(models.items()))},indent=0)+'\n',encoding='utf-8',newline='\n')
print('Wrote',len(models),'model prices to',prices.SHIPPED,f'({prices.SHIPPED.stat().st_size//1024} KB)')
